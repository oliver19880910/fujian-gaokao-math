"""检查 YAML 里所有 $...$ 公式能否被 matplotlib mathtext 解析，并找出公式里的中文。
用法：python tools/check_math.py kb/papers/*/q*.yaml"""
import re, sys, yaml
from matplotlib.mathtext import MathTextParser

P = MathTextParser("path")

def strings(o):
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for k, v in o.items():
            if k not in ("textbook", "source", "knowledge"): yield from strings(v)
    elif isinstance(o, list):
        for v in o: yield from strings(v)

bad = 0
for f in sys.argv[1:]:
    for s in strings(yaml.safe_load(open(f))):
        for m in re.findall(r"\$([^$]+)\$", s):
            err = None
            if re.search(r"[一-鿿]", m): err = "公式里有中文"
            else:
                try: P.parse(f"${m}$", 100)
                except Exception as e: err = str(e).strip().splitlines()[-1]
            if err:
                bad += 1; print(f"{f}: {err}\n    ${m[:80]}$")
print("问题数：", bad)
