"""Download the monthly fund files of the Spanish regulator CNMV (2012 to today).

One request at a time with a pause. Files already in the cache are skipped.
"""
import re, sys, time, html, pathlib, urllib.request

BASE = "https://www.cnmv.es/portal/publicaciones/descarga-informacion-individual.aspx?ejercicio={}"
MONTHS = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
          "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
CACHE = pathlib.Path(__file__).resolve().parent.parent / ".cache" / "zips"
UA = {"User-Agent": "Mozilla/5.0 (compatible; research download)"}


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except Exception as e:
            print("retry", attempt, e, flush=True)
            time.sleep(5 * (attempt + 1))
    raise SystemExit("failed: " + url)


def month_links(year):
    page = get(BASE.format(year)).decode("utf-8", "ignore")
    links = {}
    for tag in re.findall(r"<a [^>]*verdocumento/ver[^>]*>", page):
        href = html.unescape(re.search(r'href="([^"]+)"', tag).group(1))
        title = re.search(r'title="([^"]*)"', tag)
        if title and title.group(1).strip() in MONTHS:
            links[MONTHS.index(title.group(1).strip()) + 1] = href
    return links


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    for year in range(int(sys.argv[1]), int(sys.argv[2]) + 1):
        links = month_links(year)
        print(year, sorted(links), flush=True)
        for m, url in sorted(links.items()):
            out = CACHE / f"{year}{m:02d}.zip"
            if out.exists() and out.stat().st_size > 10000:
                continue
            out.write_bytes(get(url))
            print(out.name, out.stat().st_size, flush=True)
            time.sleep(1.0)
