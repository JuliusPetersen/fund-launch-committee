"""Draw the 1200 x 630 preview image public/og.png from the page's own data."""
import json, math, pathlib, subprocess, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
L = json.loads((ROOT / "public" / "data" / "launches.json").read_text())["launches"]
X0, X1, Y0, Y1 = 0, 1200, 610, 250
x = lambda m: X0 + (X1 - X0) * m / 60
y = lambda v: Y0 - (Y0 - Y1) * (math.log10(max(v, 0.1)) + 1) / (math.log10(3600) + 1)


def line(a, lo, hi, color, width, alpha):
    pts = " ".join(f"{x(m):.0f},{y(a[m] / 100):.0f}" for m in range(lo, min(hi, len(a) - 1) + 1))
    return f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}" opacity="{alpha}"/>'


idle, hits, late = [], [], []
for f in L:
    a = f["a"][:61]
    hit = max(a) >= 10000
    stopped = len(a) > 12 and a[12] < 500 and max(a[:13]) < 10000
    if hit and stopped: late.append(line(a, 0, 60, "#d1491b", 5, 1))
    elif hit: hits.append(line(a, 0, 60, "#1f6fb2", 1.3, 0.45))
    else: idle.append(line(a, 0, 12 if stopped else 60, "#b9c6c0", 1.2, 0.6))
g = x(12)
svg = f'<svg width="1200" height="630">{"".join(idle + hits + late)}<rect x="{g - 7}" y="{y(5)}" width="14" height="{Y0 - y(5)}" fill="#f4c13d"/><circle cx="{g}" cy="{y(5)}" r="17" fill="#f4c13d" stroke="#14302a" stroke-width="3"/></svg>'
page = f'''<!doctype html><meta charset="utf-8"><style>@font-face{{font-family:B;src:url("{(ROOT / "public/fonts/BarlowCondensed-SemiBold.woff2").as_uri()}")}}
body{{margin:0;width:1200px;height:630px;background:#edf2ef;overflow:hidden;color:#14302a}}svg{{position:absolute;inset:0}}h1{{position:absolute;left:60px;top:44px;margin:0;font:84px/1 B}}p{{position:absolute;left:62px;top:146px;margin:0;font:38px/1.2 B}}</style>
{svg}<h1>When is it fair to judge a new fund?</h1><p>Keep or stop? {len(L)} real fund launches, one review rule.</p>'''
with tempfile.TemporaryDirectory() as d:
    p = pathlib.Path(d) / "og.html"; p.write_text(page)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", f"--user-data-dir={d}/p", "--window-size=1200,630",
                    f"--screenshot={ROOT / 'public' / 'og.png'}", p.as_uri()], check=True, capture_output=True, timeout=90)
