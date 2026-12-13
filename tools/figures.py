"""讲解用的配图。每个函数接收 YAML 里 figure: 的参数，返回 matplotlib 图。

新增一种图：写一个函数，加到 FIGURES 里，YAML 中用 figure: {name: 函数名, ...} 调用。
"""
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

GREEN, RED, GRAY, BLUE, PURPLE, ORANGE = "#2e7d32", "#c62828", "#9e9e9e", "#1565c0", "#6a1b9a", "#ef6c00"


def cube_check(ax, upto=0, **_):
    """2024 I卷 T1：数轴上标出 B 的 5 个点，并显示 A 对应的区间。"""
    r = 5 ** (1 / 3)
    ax.set_xlim(-3.8, 3.8); ax.set_ylim(-2.2, 2.4)
    ax.axis("off")
    ax.annotate("", xy=(3.75, 0), xytext=(-3.75, 0),
                arrowprops=dict(arrowstyle="->", lw=2.5, color="#37474f"))
    ax.add_patch(plt.Rectangle((-r, -0.25), 2 * r, 0.5, color=BLUE, alpha=0.15))
    for s in (-1, 1):
        ax.plot([s * r] * 2, [-0.35, 0.35], color=BLUE, lw=2, ls="--")
    ax.text(0, 1.75, r"集合 $A$：$-\sqrt[3]{5}<x<\sqrt[3]{5}$", ha="center", fontsize=22, color=BLUE)
    ax.text(0, 1.2, r"$\sqrt[3]{5}\approx 1.71$", ha="center", fontsize=20, color=BLUE)
    for i, x in enumerate([-3, -1, 0, 2, 3]):
        if i < upto:
            ok = abs(x ** 3) < 5
            c = GREEN if ok else RED
            ax.plot(x, 0, "o", ms=18, color=c)
            ax.text(x, -0.75, f"${x}$", ha="center", fontsize=22, color=c)
            ax.text(x, -1.35, f"$x^3={x**3}$", ha="center", fontsize=16, color=c)
            ax.text(x, 0.55, r"$\checkmark$" if ok else r"$\times$", ha="center", fontsize=24, color=c)
        else:
            ax.plot(x, 0, "o", ms=14, mfc="white", mec=GRAY, mew=2)
            ax.text(x, -0.75, f"${x}$", ha="center", fontsize=22, color=GRAY)
    ax.text(0, -2.05, "绿色留下，红色排除", ha="center", fontsize=18, color="#455a64")


def _arrow(ax, x0, y0, x1, y1, c, label, off=(0.1, 0.1)):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", lw=3.5, color=c, mutation_scale=28))
    ax.text(x1 + off[0], y1 + off[1], label, fontsize=22, color=c)


def vectors(ax, stage=1, **_):
    """2024 I卷 T3：a=(0,1)，b=(2,x)，b ⊥ (b-4a)。"""
    ax.set_xlim(-1.5, 4.2); ax.set_ylim(-3, 4.8); ax.set_aspect("equal")
    ax.grid(True, color="#e0e0e0", lw=1)
    ax.axhline(0, color="#455a64", lw=1.5); ax.axvline(0, color="#455a64", lw=1.5)
    ax.set_xticks(range(-1, 5)); ax.set_yticks(range(-3, 5)); ax.tick_params(labelsize=14)
    for s in ax.spines.values():
        s.set_visible(False)
    _arrow(ax, 0, 0, 0, 1, BLUE, r"$\vec a=(0,1)$", (-1.4, 0.15))
    if stage == 1:
        ax.axvline(2, color=PURPLE, ls="--", lw=2)
        ax.text(2.1, 4.1, r"$\vec b$ 的终点在 $x=2$ 这条线上", fontsize=16, color=PURPLE)
        ax.text(2.1, 3.5, "高度未知", fontsize=16, color=PURPLE)
    else:
        _arrow(ax, 0, 0, 0, 4, "#90caf9", r"$4\vec a$", (-0.9, 0))
        _arrow(ax, 0, 0, 2, 2, PURPLE, r"$\vec b=(2,2)$", (0.1, 0.15))
        _arrow(ax, 0, 0, 2, -2, ORANGE, r"$\vec b-4\vec a=(2,-2)$", (-0.6, -0.55))
    if stage >= 3:
        s = 0.35
        ax.plot([s, 2 * s, s], [s, 0, -s], color=RED, lw=2.5)
        ax.text(0.75, -0.15, r"$90^\circ$", fontsize=20, color=RED)


def _angle_arc(ax, P, a1, a2, r, c, label, lr=None):
    from matplotlib.patches import Arc
    ax.add_patch(Arc(P, 2 * r, 2 * r, theta1=a1, theta2=a2, color=c, lw=3))
    m = np.radians((a1 + a2) / 2); lr = lr or r * 1.55
    ax.text(P[0] + lr * np.cos(m), P[1] + lr * np.sin(m), label, fontsize=22, color=c, ha="center", va="center")


def tri_2024_15(ax, stage=0, **_):
    """2024 I卷 T15：B=60°，C=45°，A=75° 的三角形。"""
    B, C = np.array([0, 0]), np.array([4, 0])
    t = 4 * (np.sqrt(3) - 1)
    A = np.array([t / 2, t * np.sqrt(3) / 2])
    ax.set_xlim(-0.6, 4.6); ax.set_ylim(-0.9, 3.4); ax.set_aspect("equal"); ax.axis("off")
    if stage >= 4:
        ax.fill(*zip(A, B, C), color="#fff3e0")
        ax.text(1.7, 0.75, r"$S=3+\sqrt{3}$", fontsize=20, color=ORANGE, ha="center")
    ax.plot(*zip(A, B, C, A), color="#37474f", lw=3)
    for P, n, off in ((A, "A", (0, 0.22)), (B, "B", (-0.3, -0.15)), (C, "C", (0.3, -0.15))):
        ax.text(P[0] + off[0], P[1] + off[1], f"${n}$", fontsize=26, ha="center", va="center")
    ax.text(2, -0.45, "$a$", fontsize=24, color=BLUE, ha="center")
    m = (A + C) / 2; ax.text(m[0] + 0.3, m[1] + 0.15, "$b$", fontsize=24, color=BLUE)
    m = (A + B) / 2
    ax.text(m[0] - 0.55, m[1] + 0.05, r"$c=2\sqrt{2}$" if stage >= 4 else "$c$", fontsize=24,
            color=RED if stage >= 4 else BLUE, ha="right")
    if stage >= 1:
        _angle_arc(ax, C, 135, 180, 0.55, GREEN, r"$45^\circ$", 0.95)
    if stage >= 2:
        _angle_arc(ax, B, 0, 60, 0.5, PURPLE, r"$60^\circ$", 0.9)
    if stage >= 3:
        _angle_arc(ax, A, 240, 315, 0.4, ORANGE, r"$75^\circ$", 0.75)


FIGURES = {"cube_check": cube_check, "vectors": vectors, "tri_2024_15": tri_2024_15}


def render(spec, size):
    spec = dict(spec)
    fn = FIGURES[spec.pop("name")]
    w, h = size
    fig = plt.figure(figsize=(w / 100, h / 100), dpi=100)
    ax = fig.add_axes([0.04, 0.04, 0.92, 0.92])
    fn(ax, **spec)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", transparent=True)
    plt.close(fig)
    return Image.open(io.BytesIO(buf.getvalue())).convert("RGBA")


# ---------------- 通用图：在 YAML 里直接描述图形 ----------------
# 题目 YAML 顶层写 figure: {view: ..., elements: [...]}，讲解条目里写 figure: {stage: k}
# 每个元素可写 at: k，表示从第 k 步开始出现（默认 0 一直显示）。
# 平面：axes / func / param / ellipse / point / seg / line / poly / text / angle
# 立体（斜二测投影）：pts3 定义顶点 {名字: [x,y,z]}，edges 列 "PA"、"PA:dashed"，poly3 填充面

COL = {"blue": BLUE, "red": RED, "green": GREEN, "purple": PURPLE, "orange": ORANGE, "gray": GRAY,
       "ink": "#37474f"}


def _c(e, default="ink"):
    c = e.get("color", default)
    return COL.get(c, c)


def _ev(expr, x):
    env = {k: getattr(np, k) for k in ("sin", "cos", "tan", "exp", "log", "sqrt", "pi", "abs", "arctan")}
    env["ln"] = np.log; env["x"] = x; env["t"] = x
    return eval(expr, {"__builtins__": {}}, env)


def _proj(p3):
    x, y, z = p3
    k = 0.5 / np.sqrt(2)   # 斜二测：y 轴画成 45°、长度减半
    return np.array([x + k * y * 1.0, z + k * y * 1.0])


def geo(ax, stage=0, defs=None, **_):
    d = defs or {}
    els = [e for e in d.get("elements", []) if e.get("at", 0) <= stage and e.get("until", 99) >= stage]
    pts3 = {k: np.array(v, float) for k, v in d.get("pts3", {}).items()}
    for e in els:   # 后出现的点（如中点、垂足）
        if e["type"] == "point3":
            pts3[e["name"]] = np.array(e["xyz"], float)
    P = {k: _proj(v) for k, v in pts3.items()}

    def xy(v):
        return P[v] if isinstance(v, str) else np.array(v, float)

    view = d.get("view", {})
    if "xlim" in view:
        ax.set_xlim(*view["xlim"]); ax.set_ylim(*view["ylim"])
    ax.set_aspect(view.get("aspect", "equal"))   # 函数图象用 aspect: auto
    if not any(e["type"] == "axes" for e in els):
        ax.axis("off")
    newest = max([e.get("at", 0) for e in els] + [0])
    for e in els:
        c, lw = _c(e), e.get("lw", 3)
        hl = e.get("at", 0) == newest and newest > 0 and stage == newest
        ls = "--" if e.get("dashed") else "-"
        t = e["type"]
        if t == "axes":
            ax.set_position([0.1, 0.07, 0.87, 0.9])   # 给刻度数字留出左边距
            ax.axhline(0, color="#455a64", lw=1.5); ax.axvline(0, color="#455a64", lw=1.5)
            if e.get("grid", True):
                ax.grid(True, color="#e6e6e6")
            ax.tick_params(labelsize=16)
            for s in ax.spines.values():
                s.set_visible(False)
            ax.text(view["xlim"][1], 0.02 * (view["ylim"][1] - view["ylim"][0]), "$x$", fontsize=18, ha="right")
            ax.text(0.02 * (view["xlim"][1] - view["xlim"][0]), view["ylim"][1], "$y$", fontsize=18, va="top")
        elif t == "func":
            a, b = e.get("range", view.get("xlim"))
            xs = np.linspace(a, b, 600)
            with np.errstate(all="ignore"):
                ys = _ev(e["expr"], xs)
            ax.plot(xs, ys, color=c, lw=lw, ls=ls)
        elif t in ("param", "ellipse"):
            if t == "ellipse":
                ts = np.linspace(0, 2 * np.pi, 400)
                cx, cy = e.get("center", [0, 0])
                xs, ys = cx + e["a"] * np.cos(ts), cy + e["b"] * np.sin(ts)
            else:
                ts = np.linspace(*e["t"], 600)
                xs, ys = _ev(e["x"], ts), _ev(e["y"], ts)
            ax.plot(xs, ys, color=c, lw=lw, ls=ls)
        elif t in ("point", "point3"):
            p = xy(e["name"]) if t == "point3" else xy(e["xy"])
            ax.plot(*p, "o", ms=e.get("ms", 9), color=c)
        elif t == "seg":
            a, b = xy(e["pts"][0]), xy(e["pts"][1])
            ax.plot([a[0], b[0]], [a[1], b[1]], color=c, lw=lw, ls=ls)
        elif t == "line":
            a, b = xy(e["through"][0]), xy(e["through"][1])
            v = (b - a) / np.linalg.norm(b - a)
            L = 100
            ax.plot([a[0] - L * v[0], a[0] + L * v[0]], [a[1] - L * v[1], a[1] + L * v[1]], color=c, lw=lw, ls=ls)
        elif t in ("poly", "poly3"):
            ps = [xy(p) for p in (list(e["pts"]) if isinstance(e["pts"], list) else list(e["pts"]))]
            ax.fill(*zip(*ps), color=c, alpha=e.get("alpha", 0.18), lw=0)
        elif t == "edges":
            for s in e["list"]:
                name, _, style = s.partition(":")
                n1, n2 = name.split("-") if "-" in name else (name[0], name[1])   # "PA" 或 "A_1-B_1"
                a, b = P[n1], P[n2]
                ax.plot([a[0], b[0]], [a[1], b[1]], color=c, lw=lw, ls="--" if style == "dashed" else "-")
        elif t == "angle":
            from matplotlib.patches import Arc
            O, A, B = xy(e["vertex"]), xy(e["from"]), xy(e["to"])
            a1 = np.degrees(np.arctan2(*(A - O)[::-1])); a2 = np.degrees(np.arctan2(*(B - O)[::-1]))
            r = e.get("r", 0.4)
            ax.add_patch(Arc(O, 2 * r, 2 * r, theta1=a1, theta2=a2, color=c, lw=3))
            if e.get("s"):
                m = np.radians((a1 + a2) / 2)
                ax.text(O[0] + 1.7 * r * np.cos(m), O[1] + 1.7 * r * np.sin(m), e["s"], fontsize=20, color=c,
                        ha="center", va="center")
        elif t == "right":
            O, A, B = xy(e["vertex"]), xy(e["a"]), xy(e["b"])
            s = e.get("size", 0.25)
            u = (A - O) / np.linalg.norm(A - O) * s; v = (B - O) / np.linalg.norm(B - O) * s
            ax.plot(*zip(O + u, O + u + v, O + v), color=c, lw=2)
        if e.get("label") or t == "text":
            if t == "point3":
                p = P[e["name"]]
            elif t == "seg":
                p = (xy(e["pts"][0]) + xy(e["pts"][1])) / 2
            elif t == "line":
                p = xy(e["through"][1])
            else:
                p = xy(e.get("xy", [0, 0]))
            off = e.get("off", e.get(False, [0.15, 0.15]))   # YAML 把 off 读成 False
            ax.text(p[0] + off[0], p[1] + off[1], e.get("label", e.get("s")), fontsize=max(e.get("size", 22), 18),   # 字号下限，保证视频里看得清
                   
                    color=c, ha=e.get("ha", "left"), va="center",
                    bbox=dict(fc="#fff59d", ec="none", alpha=0.7, pad=1) if hl and t != "text" else None)
    if d.get("labels", True):   # 立体图顶点名
        lo = d.get("label_off", {})
        names = list(d.get("pts3", {})) + [e["name"] for e in els if e["type"] == "point3"]
        for name in names:
            p, off = P[name], lo.get(name, [0.12, 0.12])
            ax.text(p[0] + off[0], p[1] + off[1], f"${name}$", fontsize=24, ha="center", va="center")


FIGURES["geo"] = geo


GROUP_COLORS = [BLUE, ORANGE, GREEN, PURPLE, "#00838f", "#ad1457", "#6d4c41", "#558b2f"]


def groups(ax, n=6, removed=(), groups=(), title=None, per_row=11, **_):
    """把 1..n 画成一排排圆点：删去的打叉变灰，同组同色（数列分组题用）。"""
    rows = (n + per_row - 1) // per_row
    ax.set_xlim(-0.8, per_row - 0.2); ax.set_ylim(-rows * 1.6 - 1.4, 1.6); ax.axis("off"); ax.set_aspect("equal")
    color = {}
    for gi, g in enumerate(groups):
        for v in g:
            color[v] = GROUP_COLORS[gi % len(GROUP_COLORS)]
    for v in range(1, n + 1):
        r, c = divmod(v - 1, per_row)
        x, y = c, -r * 1.6
        if v in removed:
            ax.add_patch(plt.Circle((x, y), 0.38, fc="#eeeeee", ec=GRAY, lw=2))
            ax.plot([x - 0.3, x + 0.3], [y - 0.3, y + 0.3], color=RED, lw=3)
            ax.plot([x - 0.3, x + 0.3], [y + 0.3, y - 0.3], color=RED, lw=3)
        else:
            col = color.get(v)
            ax.add_patch(plt.Circle((x, y), 0.38, fc=col or "white", ec=col or GRAY, lw=2, alpha=0.9))
        ax.text(x, y, str(v), ha="center", va="center", fontsize=15 if v < 100 else 12,
                color="white" if v in color else "#37474f")
    if title:
        ax.text(-0.6, 1.0, title, fontsize=19, color="#37474f", va="center")
    y0 = -rows * 1.6 + 0.2
    for gi, g in enumerate(groups[:6]):
        ax.text(-0.6 + (gi % 3) * (per_row / 3), y0 - 0.75 * (gi // 3) - 0.1,
                "{" + ", ".join(map(str, g)) + "}", fontsize=15, color=GROUP_COLORS[gi % len(GROUP_COLORS)],
                va="center")


FIGURES["groups"] = groups


def table(ax, tables=(), **_):
    """题目里的表格（列联表、临界值表等），画在右栏。tables: [{title, rows, hl: [[r,c],...]}]"""
    ax.axis("off")
    def rh(row):   # 含分数的行加高，免得分数挤出格子
        return 1.6 if any("frac" in str(c) for c in row) else 1.0
    total = sum(sum(rh(r) for r in t["rows"]) + (1.3 if t.get("title") else 0) + 0.6 for t in tables)
    ax.set_xlim(0, 1); ax.set_ylim(-total, 0)
    # 图很矮时（题干长）按每行可用高度压低字号，免得分数挤出格子
    unit_pt = ax.get_window_extent().height / total * 72 / ax.figure.dpi
    cap = 0.65 * unit_pt   # 普通行；含分数的行另算
    y = 0
    for t in tables:
        if t.get("title"):
            ax.text(0, y - 0.6, t["title"], fontsize=min(24, cap), color="#37474f", va="center"); y -= 1.3
        rows = t["rows"]; nc = len(rows[0])
        if "first_w" in t:
            w0 = t["first_w"]
            xs = [0] + [w0 + i * (1 - w0) / (nc - 1) for i in range(nc)]
        else:   # 按每列最长文字自动分配列宽
            def vis(cell):
                import re as _re
                cell = str(cell)
                math = sum(len(m) for m in _re.findall(r"\$[^$]*\$", cell))
                plain = _re.sub(r"\$[^$]*\$", "", cell)
                return sum(2 if ord(ch) > 127 else 1 for ch in plain) + math / 4
            ws = [max(vis(row[c]) for row in rows) + 2 for c in range(nc)]
            xs = [0]
            for w in ws:
                xs.append(xs[-1] + w / sum(ws))
        hl = {tuple(h) for h in t.get("hl", [])}
        for r, row in enumerate(rows):
            h = rh(row)
            if r == 0:
                ax.add_patch(plt.Rectangle((0, y - h), 1, h, color="#e3eaf5", lw=0))
            for c, cell in enumerate(row):
                if (r, c) in hl:
                    ax.add_patch(plt.Rectangle((xs[c], y - h), xs[c + 1] - xs[c], h, color="#fff59d", lw=0))
                ax.text((xs[c] + xs[c + 1]) / 2, y - h / 2, str(cell), ha="center", va="center",
                        fontsize=min(1.25 * t.get("size", 20), cap if h < 1.5 else 0.55 * unit_pt), color=RED if (r, c) in hl else "#263238")
            ax.plot([0, 1], [y, y], color="#90a4ae", lw=1.2)
            y -= h
        ax.plot([0, 1], [y, y], color="#90a4ae", lw=1.2)
        y -= 0.6


FIGURES["table"] = table
