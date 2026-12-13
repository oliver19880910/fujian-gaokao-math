"""生成学生用的网页版知识库：site/index.html（单页，左侧按年份选题，右侧看题、看视频、看讲义）。

用法：.venv/bin/python tools/build_html.py
打开：直接双击 site/index.html（视频从 ../output/videos/ 读取；公式用 KaTeX，需要联网加载）。
"""
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
KIND = {"读题": "读题", "课本": "课本原理", "分步": "分步求解", "易错点": "易错点", "总结": "一句话总结"}


def items(lst):
    return [{"k": KIND.get(i.get("kind"), ""), "show": i["show"], "say": i["say"],
             "note": i.get("note", ""), "ans": i.get("color") == "answer"} for i in lst or []]


def main():
    qs = []
    for y in sorted((ROOT / "kb" / "papers").rglob("q*.yaml")):
        q = yaml.safe_load(y.read_text(encoding="utf-8"))
        steps = {str(k): v for k, v in (q.get("steps") or {}).items()}
        qs.append({
            "id": q["id"], "year": q["year"], "paper": q["paper"], "no": q["number"], "score": q["score"],
            "diff": q["difficulty"], "kp": q["knowledge"], "book": q["textbook"], "q": q["question"].strip(),
            "parts": [{"label": p["label"], "ask": p["ask"], "res": p.get("result", ""),
                       "steps": items(steps.get(p["label"]))} for p in q.get("parts", [])],
            "read": items(q.get("read")), "wrap": items(q.get("wrap")),
            "video": (ROOT / "output" / "videos" / f"{q['id']}.mp4").exists(),
        })
    qs.sort(key=lambda x: (-x["year"], x["no"]))
    html = TEMPLATE.replace("__DATA__", json.dumps(qs, ensure_ascii=False))
    (ROOT / "site").mkdir(exist_ok=True)
    (ROOT / "site" / "index.html").write_text(html, encoding="utf-8")
    print(f"site/index.html：{len(qs)} 道题，{sum(q['video'] for q in qs)} 个视频")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>福建高考数学真题 · 大题逐题讲解</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"></script>
<style>
:root{--ink:#1f2a37;--muted:#5b6675;--line:#e3e7ee;--bg:#f7f8fb;--acc:#2563eb;--ans:#c0392b;--card:#fff}
*{box-sizing:border-box}body{margin:0;font:16px/1.7 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif;color:var(--ink);background:var(--bg)}
header{padding:14px 20px;background:#1f2a37;color:#fff;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
header h1{font-size:18px;margin:0;font-weight:600}header input{flex:1;min-width:180px;max-width:360px;padding:6px 10px;border-radius:6px;border:0;font-size:14px}
.wrap{display:flex;min-height:calc(100vh - 56px)}
nav{width:270px;flex:none;border-right:1px solid var(--line);background:#fff;overflow:auto;max-height:calc(100vh - 56px);position:sticky;top:0}
nav details{border-bottom:1px solid var(--line)}nav summary{padding:9px 16px;cursor:pointer;font-weight:600;font-size:15px}
nav a{display:block;padding:5px 16px 5px 28px;color:var(--ink);text-decoration:none;font-size:14px}
nav a:hover{background:#eef3ff}nav a.on{background:#dbe7ff;color:var(--acc);font-weight:600}nav .kp{color:var(--muted);font-size:12px}
main{flex:1;padding:22px 28px 60px;max-width:980px}
.meta{color:var(--muted);font-size:14px;margin:4px 0 14px}.tag{display:inline-block;background:#eef3ff;color:var(--acc);border-radius:4px;padding:0 7px;margin:2px 4px 2px 0;font-size:13px;cursor:pointer}
.box{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 20px;margin:14px 0}
video{width:100%;border-radius:10px;background:#000;margin:6px 0}
h2{font-size:18px;margin:26px 0 8px}h3{font-size:16px;margin:18px 0 6px}
.it{padding:8px 12px;border-left:3px solid var(--line);margin:8px 0;background:#fff;border-radius:0 6px 6px 0}
.it.ans{border-left-color:var(--ans)}.it.ans .s{color:var(--ans);font-weight:600}
.k{font-size:12px;color:#fff;background:#64748b;border-radius:4px;padding:0 6px;margin-right:6px}
.k.课本原理{background:#15803d}.k.分步求解{background:#7c3aed}.k.读题{background:#2563eb}.k.易错点{background:#dc2626}.k.一句话总结{background:#ea580c}
.say{color:var(--muted);font-size:14px;margin-top:3px}.note{color:#15803d;font-size:13px}
.res{background:#fff5f5;border:1px solid #f3c7c7;border-radius:6px;padding:6px 12px;margin:10px 0;color:var(--ans)}
.hint{color:var(--muted);font-size:14px}footer{color:var(--muted);font-size:12px;margin-top:30px}
@media(max-width:760px){.wrap{display:block}nav{width:auto;max-height:none;position:static}main{padding:16px}}
</style></head><body>
<header><h1>福建高考数学真题 · 大题逐题讲解（2010–2026 理科）</h1><input id="f" placeholder="搜考点，例如：二面角、椭圆、导数"></header>
<div class="wrap"><nav id="nav"></nav><main id="main"></main></div>
<script>
const Q=__DATA__;
const esc=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;");
function nav(filter){
  const by={};Q.forEach(q=>{if(filter&&!q.kp.some(k=>k.includes(filter)))return;(by[q.paper]=by[q.paper]||[]).push(q)});
  const papers=Object.keys(by).sort((a,b)=>by[b][0].year-by[a][0].year);
  document.getElementById('nav').innerHTML=papers.map((p,i)=>`<details ${filter||i<1?'open':''}><summary>${p}</summary>`+
    by[p].map(q=>`<a href="#${q.id}" id="n-${q.id}">第 ${q.no} 题 ${q.video?'🎬':''}<div class="kp">${q.kp.slice(0,3).join('、')}</div></a>`).join('')+`</details>`).join('')||'<p class="hint" style="padding:16px">没有找到这个考点</p>';
}
function its(l){return l.map(i=>`<div class="it ${i.ans?'ans':''}">${i.k?`<span class="k ${i.k}">${i.k}</span>`:''}<span class="s">${esc(i.show)}</span><div class="say">🔊 ${esc(i.say)}</div>${i.note?`<div class="note">📖 课本：${esc(i.note)}</div>`:''}</div>`).join('')}
function show(id){
  const q=Q.find(x=>x.id===id)||Q[0];document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('on',a.id==='n-'+q.id));
  const parts=q.parts.map(p=>`<div>${p.label} ${esc(p.ask)}</div>`).join('');
  let h=`<h1 style="font-size:22px;margin:0">${q.paper} · 第 ${q.no} 题（${q.score} 分）</h1>
  <div class="meta">难度 ${'★'.repeat(q.diff)}${'☆'.repeat(5-q.diff)}　考点：${q.kp.map(k=>`<span class="tag" onclick="pick('${k}')">${k}</span>`).join('')}</div>
  <div class="box"><b>题目</b><div>${esc(q.q)}</div>${parts}</div>`;
  h+=q.video?`<video controls preload="metadata" src="../output/videos/${q.id}.mp4"></video>`:`<p class="hint">（这题的视频还在制作中）</p>`;
  h+=`<div class="hint">📚 课本出处：${q.book.map(esc).join('；')}</div><h2>讲义（和视频内容一致，可以边看边对照）</h2>`+its(q.read);
  q.parts.forEach(p=>{if(!p.steps.length)return;h+=`<h3>第 ${p.label} 问</h3>`+its(p.steps)+(p.res?`<div class="res">✅ 结论：${esc(p.res)}</div>`:'')});
  h+=`<h3>易错点与总结</h3>`+its(q.wrap)+`<footer>题目原文来自 gaokao-math-latex / deekur/gaokaomath（CC BY 4.0），讲解为本项目编写。</footer>`;
  const m=document.getElementById('main');m.innerHTML=h;window.scrollTo(0,0);
  if(window.renderMathInElement)renderMathInElement(m,{delimiters:[{left:'$',right:'$',display:false}],throwOnError:false});
}
function pick(k){document.getElementById('f').value=k;nav(k)}
document.getElementById('f').oninput=e=>nav(e.target.value.trim());
window.addEventListener('hashchange',()=>show(location.hash.slice(1)));
window.addEventListener('load',()=>{nav('');show(location.hash.slice(1)||Q[0].id)});
</script></body></html>"""

if __name__ == "__main__":
    main()
