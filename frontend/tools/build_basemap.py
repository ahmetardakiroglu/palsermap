"""
PalserMap taban haritasını üretir (yalnızca haritayı yenilemek isterseniz gerekir).

Veri: Natural Earth 1:10m (kamu malı) - https://www.naturalearthdata.com
Gerekli: Node.js (npx mapshaper) ve ham geojson dosyaları:
  ne_10m_land, ne_10m_lakes, ne_10m_admin_0_boundary_lines_land,
  ne_10m_admin_1_states_provinces_lines, ne_10m_populated_places,
  ne_10m_admin_0_countries   (uzantı: .json)

Kullanım: python build_basemap.py <ham-veri-klasoru> <cikti-klasoru>
"""
import json, math, os, subprocess, sys

raw, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
tmp = os.path.join(raw, "_tmp"); os.makedirs(tmp, exist_ok=True)
src = lambda n: os.path.join(raw, n + ".json")

def ms(*args):
    subprocess.run(["npx", "--yes", "mapshaper", *args], check=True)

ms(src("ne_10m_land"), "-simplify", "interval=600", "keep-shapes", "-filter-islands", "min-area=2km2",
   "-filter-fields", "-rename-layers", "land", "-o", f"{tmp}/land.json", "format=geojson")
ms(src("ne_10m_lakes"), "-filter", "scalerank <= 5", "-simplify", "interval=350", "-filter-fields",
   "-o", f"{tmp}/lakes.json", "format=geojson")
ms(src("ne_10m_admin_0_boundary_lines_land"), "-each",
   "d = /verify/.test(FEATURECLA) || FEATURECLA === 'International boundary' ? 0 : 1",
   "-filter-fields", "d", "-simplify", "interval=350", "-o", f"{tmp}/borders.json", "format=geojson")
ms(src("ne_10m_admin_1_states_provinces_lines"), "-filter", "MIN_ZOOM <= 7.1 || ADM0_A3 === 'TUR'",
   "-filter-fields", "-simplify", "interval=900", "-o", f"{tmp}/provinces.json", "format=geojson")
ms("-i", *[f"{tmp}/{n}.json" for n in ("land", "lakes", "borders", "provinces")], "combine-files",
   "-o", f"{out}/world.json", "format=topojson", "quantization=100000")

# --- Etiketler: her yakınlık düzeyi için çakışmasız yerleşim önceden hesaplanır ---
cands = []
for f in json.load(open(src("ne_10m_admin_0_countries")))["features"]:
    p = f["properties"]
    if p.get("LABEL_X") is None or p["TYPE"] == "Lease": continue
    cands.append(dict(k=0, x=p["LABEL_X"], y=p["LABEL_Y"], tr=p["NAME_TR"] or p["NAME"],
                      en=p["NAME_EN"] or p["NAME"], z=max(2, round(p["MIN_LABEL"])), r=p["LABELRANK"], w=-p["POP_EST"]))
for f in json.load(open(src("ne_10m_populated_places")))["features"]:
    p = f["properties"]; x, y = f["geometry"]["coordinates"]
    cap = p["ADM0CAP"] == 1
    tur = p["ADM0_A3"] == "TUR"
    z = 4 if cap else min(9, max(4, math.ceil(p["MIN_ZOOM"]) + 1 - (1 if tur else 0)))
    cands.append(dict(k=1 if cap else 2, x=x, y=y, tr=p.get("NAME_TR") or p["NAME"],
                      en=p.get("NAME_EN") or p["NAME"], z=z, r=10 + p["SCALERANK"], w=-p["POP_MAX"]))
cands.sort(key=lambda c: (c["z"], c["r"], c["w"]))

def box(c, z):
    s = 256 * 2 ** z
    px = (c["x"] + 180) / 360 * s
    la = math.radians(max(-85, min(85, c["y"])))
    py = (1 - math.asinh(math.tan(la)) / math.pi) / 2 * s
    w = max(len(c["tr"]), len(c["en"])) * (7.4 if c["k"] == 0 else 6.2) / 2 + 5
    return px - w, py - 9, px + w, py + (9 if c["k"] == 0 else 13)

shown = []
for z in range(2, 10):
    grid, keep = {}, []
    def put(c):
        a = box(c, z)
        cells = [(i, j) for i in range(int(a[0] // 200), int(a[2] // 200) + 1)
                 for j in range(int(a[1] // 200), int(a[3] // 200) + 1)]
        for cell in cells:
            for b in grid.get(cell, ()):
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]: return False
        for cell in cells: grid.setdefault(cell, []).append(a)
        return True
    for c in shown: put(c)                    # görünen etiket yaklaşınca kaybolmaz
    for c in cands:
        if c["z"] <= z and "s" not in c and put(c):
            c["s"] = z; shown.append(c)
json.dump([[c["k"], round(c["x"], 3), round(c["y"], 3), c["s"], c["tr"], c["en"]] for c in shown],
          open(f"{out}/labels.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("etiket:", len(shown), "/", len(cands))
