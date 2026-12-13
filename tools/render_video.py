"""把一道大题的讲解 YAML 渲染成单屏讲解视频（中文配音 + 字幕）。

版面（1920x1080，一屏到底，没有转场）：
  ┌ 顶栏：试卷 · 题号 · 分值 ───────────────── 当前环节标签 ┐
  │ 题目区：题干 + 各小问，始终固定；正在讲的小问高亮       │
  │ 板书区（左）：当前小问的推导，旧的行自动缩小变淡         │
  │ 右栏：配图 + "已完成"卡片（讲完的小问结论收到这里）      │
  └ 字幕 ─────────────────────────────────────────────┘
每讲完一小问，板书区清空，结论进入右下角"已完成"卡片，题目始终在顶部。

用法：
    .venv/bin/python tools/render_video.py kb/papers/2024-新高考I卷/q15.yaml [--tts say]
"""
import argparse, asyncio, hashlib, io, logging, os, re, subprocess, sys, wave
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import yaml
from PIL import Image, ImageDraw
import imageio_ffmpeg

sys.path.insert(0, str(Path(__file__).parent))
import figures  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "output" / "cache"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

W, H, FPS = 1920, 1080, 30
FADE = 0.35
GAP = 0.45
VOICE = "zh-CN-XiaoxiaoNeural"
RATE = "-8%"

BG = (252, 250, 244)
INK = "#1f2430"
OLD = "#6b7280"
COLORS = {"accent": "#1565c0", "answer": "#c62828"}
KIND = {"读题": ("① 读题", "#1565c0"), "课本": ("② 课本原理", "#2e7d32"), "分步": ("③ 分步求解", "#6a1b9a"),
        "易错点": ("④ 易错点", "#c62828"), "总结": ("⑤ 一句话总结", "#ef6c00")}

plt.rcParams["font.family"] = ["Heiti SC", "STHeiti", "Arial Unicode MS", "DejaVu Sans"]
plt.rcParams["mathtext.fontset"] = "cm"
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

FIX = [("✓", r"$\checkmark$"), ("✗", r"$\times$"), ("⟹", r"$\Rightarrow$"),
       ("⟺", r"$\Leftrightarrow$"), (r"\iff", r"\Leftrightarrow")]


def mpl_safe(s):
    for a, b in FIX:
        s = s.replace(a, b)
    return s


# ---------- 文字排版：中文与公式混排 + 自动折行 ----------
_fig = plt.figure(figsize=(4, 4), dpi=100)
_renderer = _fig.canvas.get_renderer()
_wcache, _icache = {}, {}


def tok_width(tok, size):
    k = (tok, size)
    if k not in _wcache:
        t = _fig.text(0, 0, tok, fontsize=size)
        _wcache[k] = t.get_window_extent(_renderer).width
        t.remove()
    return _wcache[k]


def tokens(s):
    out = []
    for part in re.split(r"(\$[^$]+\$)", mpl_safe(s)):
        if not part:
            continue
        if part.startswith("$"):
            out.append(part)
        else:
            out += re.findall(r"[A-Za-z0-9.]+|\s+|.", part)
    return out


def wrap(s, size, max_w):
    lines, cur, w = [], "", 0.0
    for t in tokens(s):
        tw = tok_width(t, size)
        if cur and w + tw > max_w * 0.97 and not t.isspace() and tw < max_w * 0.97:
            lines.append(cur); cur, w = "", 0.0
            if t in "，。；：、）":   # 标点不放行首
                lines[-1] += t; continue
        cur += t; w += tw
    if cur.strip():
        lines.append(cur)
    return lines


def text_img(s, size, color=INK, max_w=None, line_gap=0.35):
    key = (s, size, color, max_w)
    if key in _icache:
        return _icache[key]
    lines = wrap(s, size, max_w) if max_w else [mpl_safe(s)]
    imgs = []
    for ln in lines:
        fig = plt.figure(figsize=(1, 1), dpi=100)
        fig.text(0, 0, ln, fontsize=size, color=color)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", transparent=True, bbox_inches="tight", pad_inches=0.04)
        plt.close(fig)
        im = Image.open(io.BytesIO(buf.getvalue())).convert("RGBA")
        if max_w and im.width > max_w:   # 单个长公式放不下：整行等比缩小
            r = max_w / im.width
            im = im.resize((max_w, max(1, int(im.height * r))), Image.LANCZOS)
        imgs.append(im)
    gap = int(size * line_gap)
    out = Image.new("RGBA", (max(i.width for i in imgs), sum(i.height for i in imgs) + gap * (len(imgs) - 1)))
    y = 0
    for i in imgs:
        out.alpha_composite(i, (0, y)); y += i.height + gap
    _icache[key] = out
    return out


def _clen(ch):
    return 0.55 if ch.isascii() else 1.0


def plain_lines(s, n):
    """字幕折行：每行约 n 个汉字宽，优先在标点后断行。"""
    lines, cur, w, last_p = [], "", 0.0, -1
    for ch in s:
        cur += ch; w += _clen(ch)
        if ch in "，。；：、！？":
            last_p = len(cur)
        if w > n:
            cut = last_p if last_p > len(cur) * 0.5 else len(cur) - 1
            lines.append(cur[:cut]); cur = cur[cut:]
            w = sum(_clen(c) for c in cur); last_p = -1
    if cur:
        lines.append(cur)
    return lines


SUB_CHARS = 25   # 字幕每行汉字数（左栏宽度下 26 号字）


def rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ---------- 配音 ----------
def tts(text, engine):
    CACHE.mkdir(parents=True, exist_ok=True)
    h = hashlib.md5(f"{engine}|{VOICE}|{RATE}|{text}".encode()).hexdigest()[:16]
    wav = CACHE / f"{h}.wav"
    if wav.exists():
        return wav
    raw = CACHE / f"{h}.tmp"
    if engine == "edge":
        import edge_tts
        src = str(raw) + ".mp3"
        for attempt in range(4):
            try:
                asyncio.run(edge_tts.Communicate(text, VOICE, rate=RATE).save(src)); break
            except Exception:
                if attempt == 3:
                    raise
    else:
        src = str(raw) + ".aiff"
        subprocess.run(["say", "-v", "Tingting", "-r", "170", "-o", src, text], check=True)
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", src, "-ar", "24000", "-ac", "1", str(wav)], check=True)
    os.remove(src)
    return wav


def wav_data(path):
    with wave.open(str(path)) as w:
        return w.readframes(w.getnframes()), w.getnframes() / w.getframerate()


# ---------- 画面 ----------
class Screen:
    TOP = 78

    def __init__(self, q):
        self.q = q
        self.has_fig = any("figure" in it for it in self._all_items())
        # 题目区高度按内容自动计算
        self.q_w = W - 120
        self.q_size = 27
        allres = {p["label"]: p["result"] for p in q.get("parts", []) if "result" in p}
        self.panel_h = self._panel(None, allres).height   # 按"全部小问都已完成"的最大高度固定版面
        while self.panel_h > 520 and self.q_size > 23:    # 题干太长：题目字号逐级缩小，给板书留够地方
            self.q_size -= 1
            del self.panel_h
            self.panel_h = self._panel(None, allres).height

    def _all_items(self):
        yield from self.q.get("read", [])
        for v in self.q.get("steps", {}).values():
            yield from v
        yield from self.q.get("wrap", [])

    def _panel(self, cur_part, done):
        q, GREEN = self.q, "#2e7d32"
        rows = [[text_img(q["question"], self.q_size, INK, self.q_w - 40), None, None]]
        for p in q.get("parts", []):
            on = cur_part == p["label"]
            ask = text_img(f"{p['label']} {p['ask']}", self.q_size, COLORS["accent"] if on else INK, self.q_w - 80)
            res = text_img("✓ " + done[p["label"]], self.q_size, GREEN) if p["label"] in done else None
            rows.append([ask, on, res])
        h, layout = 14, []
        for ask, on, res in rows:
            same = res is not None and ask.width + res.width + 120 < self.q_w
            rh = ask.height if res is None else (max(ask.height, res.height) if same else ask.height + res.height + 6)
            layout.append((ask, on, res, same, h, rh)); h += rh + 10
        h = max(h + 4, getattr(self, "panel_h", 0))
        img = Image.new("RGBA", (self.q_w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((0, 0, self.q_w - 1, h - 1), 14, fill=(236, 240, 247))
        for ask, on, res, same, y, rh in layout:
            if on:
                d.rounded_rectangle((10, y - 4, self.q_w - 10, y + rh + 4), 8, fill=(214, 228, 250))
            img.alpha_composite(ask, (20 if on is None else 34, y + (rh - ask.height) // 2 if same else y))
            if res is not None:   # 讲完的小问：结论直接写在题目这一问的后面（绿色）
                if same:
                    img.alpha_composite(res, (self.q_w - 30 - res.width, y + (rh - res.height) // 2))
                else:
                    img.alpha_composite(res, (self.q_w - 30 - res.width, y + ask.height + 6))
        return img

    def header(self, img, kind):
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, self.TOP - 10), fill=(36, 42, 56))
        q = self.q
        t = text_img(f"{q['paper']}　第 {q['number']} 题　（{q['score']} 分）", 24, "white")
        img.alpha_composite(t, (40, (self.TOP - 10 - t.height) // 2))
        if kind in KIND:
            label, col = KIND[kind]
            t = text_img(label, 24, "white")
            x0 = W - t.width - 70
            d.rounded_rectangle((x0 - 22, 14, W - 40, self.TOP - 24), 22, fill=rgb(col))
            img.alpha_composite(t, (x0, (self.TOP - 10 - t.height) // 2))

    def frame(self, part, entries, kind, fig_spec, done, say):
        img = Image.new("RGBA", (W, H), BG + (255,))
        self.header(img, kind)
        panel = self._panel(part, dict(done))
        img.alpha_composite(panel, (60, self.TOP + 6))
        top = self.TOP + 6 + panel.height + 18
        right_w = 680 if self.has_fig else 0
        board_w = W - 120 - (right_w + 30 if right_w else 0)
        d = ImageDraw.Draw(img)

        # 右栏：配图，占满题目下方到底部
        if self.has_fig and fig_spec:
            fh = H - 24 - top
            f = figures.render(fig_spec, (right_w, fh))
            img.alpha_composite(f, (W - 50 - right_w, top))

        # 字幕：放在板书区下方（左栏），不挡配图
        bottom = H - 170   # 固定给字幕留 2 行，板书不随字幕长短跳动
        if say:
            lines = plain_lines(say, SUB_CHARS)[:3]
            imgs = [text_img(l, 26, "white") for l in lines]
            hh = sum(i.height for i in imgs) + 8 * (len(imgs) - 1)
            y0 = H - 34 - hh
            d.rounded_rectangle((60, y0 - 14, 60 + board_w, H - 20), 12, fill=(20, 24, 32))
            for i in imgs:
                img.alpha_composite(i, (60 + (board_w - i.width) // 2, y0)); y0 += i.height + 8

        # 板书：当前这一行大字，之前的行小一号、变灰；放不下就从上往下隐去最早的
        rendered = []
        n = len(entries)
        for i, e in enumerate(entries):
            cur = i == n - 1
            if e["type"] == "chip":
                label, col = KIND[e["kind"]]
                rendered.append(("chip", text_img(label, 22, "white"), col))
                continue
            it = e["item"]
            col = COLORS.get(it.get("color"), INK) if cur else (
                COLORS["answer"] if it.get("color") == "answer" else OLD)
            size = 32 if cur else 26
            t = text_img(it["show"], size, col, board_w - 50)
            while cur and size > 24 and t.height > bottom - top - 30:   # 板书区很矮时当前行也缩小
                size -= 2
                t = text_img(it["show"], size, col, board_w - 50)
            note = text_img("课本出处：" + it["note"], 19, "#2e7d32") if it.get("note") else None
            rendered.append(("item", t, note, cur, it.get("color")))

        def height(r):
            if r[0] == "chip":
                return r[1].height + 16 + 12
            return r[1].height + (r[2].height + 4 if r[2] else 0) + 20

        while len(rendered) > 1 and sum(height(r) for r in rendered) > bottom - top:
            rendered.pop(0)
        y = top
        for r in rendered:
            if r[0] == "chip":
                _, t, col = r
                d.rounded_rectangle((60, y, 60 + t.width + 28, y + t.height + 12), 14, fill=rgb(col))
                img.alpha_composite(t, (74, y + 6)); y += t.height + 16 + 12
                continue
            _, t, note, cur, c = r
            if cur:
                d.rounded_rectangle((60, y + 2, 67, y + t.height - 2), 3, fill=rgb(COLORS.get(c, "#6a1b9a")))
            img.alpha_composite(t, (82, y)); y += t.height + 4
            if note:
                img.alpha_composite(note, (86, y)); y += note.height + 4
            y += 16

        return img


# ---------- 时间线 ----------
def split_say(s, n=int(1.7 * SUB_CHARS)):
    """切成每段不超过两行字幕的小句：先按句号，太长再按逗号。"""
    out = []
    for sent in [p for p in re.split(r"(?<=[。！？；])", s) if p.strip()]:
        if sum(_clen(c) for c in sent) <= n:
            out.append(sent); continue
        cur = ""
        for piece in [p for p in re.split(r"(?<=[，：、])", sent) if p]:
            if cur and sum(_clen(c) for c in cur + piece) > n:
                out.append(cur); cur = ""
            cur += piece
        if cur:
            out.append(cur)
    merged = []
    for p in out:   # 太短的碎片并到前一句
        if merged and len(p) < 8 and sum(_clen(c) for c in merged[-1] + p) <= n:
            merged[-1] += p
        else:
            merged.append(p)
    return merged or [s]


def timeline(q, engine):
    sc = Screen(q)
    tl = []  # (画面, wav, 字幕)
    done, fig = [], None

    def run(part, items, first_say=None):
        nonlocal fig
        entries, kind = [], None
        for it in items:
            if it.get("kind") and it["kind"] != kind:
                kind = it["kind"]
                entries.append({"type": "chip", "kind": kind})
            if it.get("figure"):
                fig = dict(it["figure"])
                if "use" in fig:               # 多张通用图：figures: {名字: 定义}
                    d = q["figures"][fig.pop("use")]
                    fig = {**d, **fig} if "name" in d else {"name": "geo", "defs": d, **fig}   # 表格等专用图直接用
                elif "name" not in fig:        # 通用图：用题目 YAML 顶层的 figure 定义
                    d = q["figure"]
                    fig = {**d, **fig} if "name" in d else {"name": "geo", "defs": d, **fig}
            entries.append({"type": "item", "item": it})
            chunks = split_say(it["say"])   # 一句一屏字幕，字幕不超过两行
            for ci, ch in enumerate(chunks):
                img = sc.frame(part, entries, kind, fig, list(done), ch)
                tl.append({"img": img, "wav": tts(ch, engine), "say": ch,
                           "first": ci == 0, "last": ci == len(chunks) - 1})

    # 开场直接在同一屏上：题目在顶部，先读题
    intro = f"我们来看{q['paper']}第{q['number']}题，满分{q['score']}分。"
    read = q.get("read", [])
    if read:
        read = [dict(read[0], kind=read[0].get("kind", "读题"), say=intro + read[0]["say"])] + read[1:]
    run(None, read)
    for p in q.get("parts", []):
        if p["label"] not in q["steps"]:   # 只有题干的小问（下面分①②），不单独讲
            continue
        run(p["label"], q["steps"][p["label"]])
        done.append((p["label"], p["result"]))
    run(None, q.get("wrap", []))
    return tl


def srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def render(yaml_path, engine):
    q = yaml.safe_load(Path(yaml_path).read_text(encoding="utf-8"))
    q["steps"] = {str(k): v for k, v in q.get("steps", {}).items()}
    out_dir = ROOT / "output" / "videos"; out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[{q['id']}] 生成配音与画面 …", flush=True)
    tl = timeline(q, engine)

    sr, pcm, durs, subs, t = 24000, [], [], [], 0.0
    for e in tl:
        data, d = wav_data(e["wav"])
        lead = FADE if e["first"] else 0.08
        gap = GAP if e["last"] else 0.18
        pcm.append(b"\0" * (int(lead * sr) * 2) + data + b"\0" * (int(gap * sr) * 2))
        subs.append((t + lead, t + lead + d, e["say"]))
        durs.append(len(pcm[-1]) / 2 / sr); t += durs[-1]
    durs[-1] += 1.5
    pcm.append(b"\0" * int(1.5 * sr) * 2)
    audio = CACHE / f"{q['id']}_audio.wav"
    with wave.open(str(audio), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(b"".join(pcm))

    mp4 = out_dir / f"{q['id']}.mp4"
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", str(audio), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(mp4)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    prev, acc, written = None, 0.0, 0
    for e, d in zip(tl, durs):
        cur = np.asarray(e["img"].convert("RGB"), dtype=np.float32)
        acc += d
        n = int(round(acc * FPS)) - written   # 按累计时间取整，避免音画漂移
        nf = int(FADE * FPS)
        cb = cur.astype(np.uint8).tobytes()
        for k in range(n):
            if prev is not None and e["first"] and k < nf:
                a = (k + 1) / nf
                p.stdin.write((prev * (1 - a) + cur * a).astype(np.uint8).tobytes())
            else:
                p.stdin.write(cb)
        written += n
        prev = cur
    p.stdin.close(); p.wait()
    mp4.with_suffix(".srt").write_text(
        "\n".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{s}\n" for i, (a, b, s) in enumerate(subs, 1)),
        encoding="utf-8")
    print(f"[{q['id']}] 完成：{mp4}（{t:.0f} 秒）", flush=True)
    return mp4


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("yaml", nargs="+")
    ap.add_argument("--tts", choices=["edge", "say"], default="edge")
    a = ap.parse_args()
    for y in a.yaml:
        render(y, a.tts)
