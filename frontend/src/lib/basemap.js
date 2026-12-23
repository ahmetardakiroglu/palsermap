// PalserMap'in kendi taban haritası. Dışarıdan harita karesi çekilmez: Natural Earth
// (kamu malı) verisi tarayıcıda, PalserMap'in renkleriyle canvas üzerine çizilir.
import L from "leaflet";
import geojsonvt from "geojson-vt";
import { feature } from "topojson-client";

const THEMES = {
  night: {
    sea: "#0f2a33", land: "#1d434e", coast: "#2f6472", border: "#5b93a0", province: "#2b5663",
    country: "#a9ccd3", city: "#d5e6e9", halo: "#143640",
  },
  day: {
    sea: "#cfe2e6", land: "#f3f6f4", coast: "#a3c0c6", border: "#7d9ba2", province: "#d3dfe0",
    country: "#5a7a83", city: "#26444d", halo: "#f3f6f4",
  },
};

let dataPromise;
function loadData() {
  dataPromise ??= Promise.all(
    ["world", "labels"].map((n) =>
      fetch(`${import.meta.env.BASE_URL}basemap/${n}.json`).then((r) => {
        if (!r.ok) throw new Error(`basemap ${n}: ${r.status}`);
        return r.json();
      })
    )
  ).then(([topo, labels]) => {
    const index = (name, options) =>
      geojsonvt(feature(topo, topo.objects[name]), { maxZoom: 9, indexMaxZoom: 4, tolerance: 4, buffer: 16, ...options });
    const points = labels.map(([kind, x, y, z, tr, en]) => ({
      type: "Feature", properties: { kind, z, tr, en }, geometry: { type: "Point", coordinates: [x, y] },
    }));
    return {
      land: index("land"), lakes: index("lakes"), borders: index("borders"), provinces: index("provinces"),
      // Geniş pay: karenin kenarındaki etiket iki karede de çizilir, yarım kalmaz.
      labels: geojsonvt({ type: "FeatureCollection", features: points }, { maxZoom: 9, indexMaxZoom: 4, buffer: 1800 }),
    };
  });
  dataPromise.catch(() => { dataPromise = undefined; });
  return dataPromise;
}

const S = 256 / 4096;

function trace(ctx, index, { z, x, y }, close, filter) {
  const tile = index.getTile(z, x, y);
  if (!tile) return false;
  ctx.beginPath();
  for (const f of tile.features) {
    if (filter && !filter(f.tags)) continue;
    for (const ring of f.geometry) {
      ring.forEach(([px, py], i) => (i ? ctx.lineTo(px * S, py * S) : ctx.moveTo(px * S, py * S)));
      if (close) ctx.closePath();
    }
  }
  return true;
}

function draw(ctx, data, coords, theme, lang) {
  const c = THEMES[theme];
  const { z } = coords;
  ctx.fillStyle = c.sea;
  ctx.fillRect(0, 0, 256, 256);
  ctx.lineJoin = "round";

  if (trace(ctx, data.land, coords, true)) {
    ctx.fillStyle = c.land;
    ctx.fill("evenodd");
  }
  if (z >= 5 && trace(ctx, data.provinces, coords)) {
    ctx.strokeStyle = c.province;
    ctx.lineWidth = z >= 7 ? 1.2 : 0.8;
    ctx.stroke();
  }
  if (z >= 4 && trace(ctx, data.lakes, coords, true)) {
    ctx.fillStyle = c.sea;
    ctx.fill("evenodd");
  }
  ctx.strokeStyle = c.border;
  ctx.lineWidth = z >= 5 ? 1.1 : 0.6;
  if (trace(ctx, data.borders, coords, false, (t) => !t.d)) ctx.stroke();
  ctx.setLineDash([4, 3]); // kesinleşmemiş ya da ihtilaflı hatlar
  if (trace(ctx, data.borders, coords, false, (t) => t.d)) ctx.stroke();
  ctx.setLineDash([]);

  const tile = data.labels.getTile(z, coords.x, coords.y);
  if (!tile) return;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.lineWidth = 3;
  ctx.strokeStyle = c.halo;
  for (const f of tile.features) {
    const { kind, z: from, tr, en } = f.tags;
    if (from > z) continue;
    const x = f.geometry[0][0] * S;
    let y = f.geometry[0][1] * S;
    const isCountry = kind === 0;
    if (!isCountry) {
      ctx.beginPath();
      ctx.arc(x, y, kind === 1 ? 2.4 : 1.6, 0, 7);
      ctx.fillStyle = c.city;
      ctx.fill();
      y += 9;
    }
    ctx.font = isCountry ? "600 12px 'Archivo Variable', sans-serif" : "500 11px 'Archivo Variable', sans-serif";
    ctx.fillStyle = isCountry ? c.country : c.city;
    const text = lang === "tr" ? tr : en;
    ctx.strokeText(text, x, y);
    ctx.fillText(text, x, y);
  }
}

export const PalserBasemap = L.GridLayer.extend({
  options: {
    theme: "night", lang: "tr", minZoom: 2, maxZoom: 9, keepBuffer: 3,
    attribution: 'Harita: <a href="https://www.naturalearthdata.com" target="_blank" rel="noreferrer">Natural Earth</a>',
  },
  createTile(coords, done) {
    const tile = document.createElement("canvas");
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    tile.width = tile.height = 256 * dpr;
    const ctx = tile.getContext("2d");
    ctx.scale(dpr, dpr);
    Promise.all([loadData(), document.fonts.load("600 12px 'Archivo Variable'")])
      .then(([data]) => {
        draw(ctx, data, coords, this.options.theme, this.options.lang);
        done(null, tile);
      })
      .catch((err) => done(err, tile));
    return tile;
  },
  restyle(theme, lang) {
    if (theme === this.options.theme && lang === this.options.lang) return;
    this.options.theme = theme;
    this.options.lang = lang;
    this.redraw();
  },
});
