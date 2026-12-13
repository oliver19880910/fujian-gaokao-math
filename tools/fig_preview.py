"""把若干题 YAML 里的所有图（每张图的每个阶段）拼成一张检查用的大图。
用法：fig_preview.py out.png q1.yaml [q2.yaml ...]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import matplotlib
matplotlib.rcParams["font.family"] = ["Heiti SC"]; matplotlib.rcParams["mathtext.fontset"] = "cm"
import yaml
from PIL import Image, ImageDraw
import figures

out, files = sys.argv[1], sys.argv[2:]
tiles = []
for f in files:
    q = yaml.safe_load(open(f))
    defs = dict(q.get("figures") or {})
    if q.get("figure"):
        defs["_top"] = q["figure"]
    for k, d in defs.items():
        stages = sorted({e.get("at", 0) for e in d.get("elements", [])}) or [0]
        for st in ([max(stages)] if len(stages) < 2 else [stages[-1]] + [s for s in stages[:-1] if any(e.get("until") == s for e in d.get("elements", []))]):
            spec = {**d, "stage": st} if "name" in d else {"name": "geo", "defs": d, "stage": st}
            im = figures.render(spec, (680, 640))
            ImageDraw.Draw(im).text((5, 5), f"{Path(f).parent.name[:4]} {Path(f).stem} {k} s{st}", fill="black")
            tiles.append(im)
cols = 3
sheet = Image.new("RGB", (680 * cols, 640 * ((len(tiles) + cols - 1) // cols)), "white")
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols) * 680, (i // cols) * 640), im)
sheet.thumbnail((2040, 99999))
sheet.save(out)
print(len(tiles), "tiles")
