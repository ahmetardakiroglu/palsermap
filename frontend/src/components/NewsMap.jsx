import React, { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet.markercluster";
import { PalserBasemap } from "../lib/basemap.js";
import { category } from "../lib/categories.js";
import { HOUR } from "../lib/time.js";

const pins = new Map();
function pinIcon(key, fresh) {
  const id = key + fresh;
  if (!pins.has(id)) {
    pins.set(id, L.divIcon({
      className: "pin-wrap",
      html: `<span class="pin${fresh ? " fresh" : ""}" style="--c:${category(key).color}"></span>`,
      iconSize: [28, 28],
    }));
  }
  return pins.get(id);
}

// Küme simgesi: halka, içindeki haberlerin konu dağılımını gösterir.
function clusterIcon(cluster) {
  const tally = new Map();
  const markers = cluster.getAllChildMarkers();
  for (const m of markers) tally.set(m.options.cat, (tally.get(m.options.cat) || 0) + 1);
  const n = markers.length;
  let at = 0;
  const stops = [...tally].sort((a, b) => b[1] - a[1]).map(([key, k]) => {
    const from = at;
    at += (k / n) * 100;
    return `${category(key).color} ${from}% ${at}%`;
  });
  const size = Math.round(Math.min(64, 30 + 8 * Math.log10(n) * 1.5));
  return L.divIcon({
    className: "cluster-wrap",
    html: `<div class="cluster" style="background:conic-gradient(${stops.join(",")})"><b>${n}</b></div>`,
    iconSize: [size, size],
  });
}

export default function NewsMap({ items, focus, activeItem, theme, lang, t, onItem, onCluster, onBackground }) {
  const el = useRef(null);
  const ref = useRef({ markers: new Map() });
  const handlers = useRef({});
  handlers.current = { onItem, onCluster, onBackground };

  useEffect(() => {
    const r = ref.current;
    const map = L.map(el.current, {
      center: [30, 22], zoom: 3, minZoom: 2, maxZoom: 9, zoomControl: false,
      worldCopyJump: true, maxBounds: [[-85, -Infinity], [85, Infinity]], maxBoundsViscosity: 1,
    });
    map.attributionControl.setPrefix('<a href="https://leafletjs.com" target="_blank" rel="noreferrer">Leaflet</a>');
    r.map = map;
    r.base = new PalserBasemap({ theme, lang }).addTo(map);
    r.zoom = L.control.zoom({ position: "topright", zoomInTitle: t.zoomIn, zoomOutTitle: t.zoomOut }).addTo(map);
    // Aynı şehirdeki yüzlerce haber tek noktadadır. Kümeleme her yakınlıkta açık
    // kalır ve kümeye tıklayınca saçılmak yerine liste açılır.
    r.group = L.markerClusterGroup({
      chunkedLoading: true, maxClusterRadius: 58, showCoverageOnHover: false,
      zoomToBoundsOnClick: false, spiderfyOnMaxZoom: false, iconCreateFunction: clusterIcon,
    }).addTo(map);
    r.group.on("clusterclick", (e) =>
      handlers.current.onCluster(e.layer.getAllChildMarkers().map((m) => m.item))
    );
    map.on("click", () => handlers.current.onBackground());
    const observer = new ResizeObserver(() => map.invalidateSize());
    observer.observe(el.current);
    return () => {
      observer.disconnect();
      map.remove();
      r.markers.clear();
    };
  }, []);

  useEffect(() => ref.current.base.restyle(theme, lang), [theme, lang]);

  useEffect(() => {
    const { group, markers } = ref.current;
    const seen = new Set();
    const add = [];
    for (const item of items) {
      seen.add(item.id);
      const old = markers.get(item.id);
      if (old) {
        old.item = item;
        continue;
      }
      const fresh = Date.now() - Date.parse(item.published_at) < HOUR;
      const m = L.marker([item.lat, item.lng], {
        icon: pinIcon(item.category, fresh), cat: item.category, title: item.title, alt: item.title,
      });
      m.item = item;
      m.on("click", () => handlers.current.onItem(m.item));
      markers.set(item.id, m);
      add.push(m);
    }
    const gone = [];
    for (const [id, m] of markers) {
      if (!seen.has(id)) {
        gone.push(m);
        markers.delete(id);
      }
    }
    // Filtre değişiminde çoğu nokta düşer: tek tek silmek yerine baştan kurmak hızlıdır.
    if (gone.length > markers.size) {
      group.clearLayers();
      group.addLayers([...markers.values()]);
    } else {
      if (gone.length) group.removeLayers(gone);
      if (add.length) group.addLayers(add);
    }
  }, [items]);

  // Seçili haberin yeri, küme içinde olsa bile haritada işaretlenir.
  useEffect(() => {
    if (!activeItem) return undefined;
    const ring = L.marker([activeItem.lat, activeItem.lng], {
      icon: L.divIcon({ className: "target-wrap", html: '<span class="target"></span>', iconSize: [84, 84] }),
      interactive: false, keyboard: false, zIndexOffset: 1000,
    }).addTo(ref.current.map);
    return () => ring.remove();
  }, [activeItem?.id]);

  useEffect(() => {
    if (!focus) return;
    const { map } = ref.current;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (focus.bounds) map.flyToBounds(focus.bounds, { padding: [70, 70], maxZoom: 8, duration: 0.9, animate: !still });
    else map.flyTo([focus.lat, focus.lng], Math.max(map.getZoom(), focus.zoom || 6), { duration: 0.9, animate: !still });
  }, [focus]);

  return <div ref={el} className="map" />;
}
