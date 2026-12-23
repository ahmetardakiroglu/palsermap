import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import NewsMap from "./components/NewsMap.jsx";
import NewsList from "./components/NewsList.jsx";
import NewsDetail from "./components/NewsDetail.jsx";
import PulseStrip from "./components/PulseStrip.jsx";
import About from "./components/About.jsx";
import { CATEGORIES } from "./lib/categories.js";
import { TEXT } from "./lib/i18n.js";
import { getNews, getStatus, scanNow } from "./lib/api.js";
import { HOUR, clock } from "./lib/time.js";

const POLL_MS = 60000;

function useStored(key, initial) {
  const [value, setValue] = useState(() => {
    try { return localStorage.getItem(key) || initial; } catch { return initial; }
  });
  useEffect(() => {
    try { localStorage.setItem(key, value); } catch { /* gizli pencere */ }
  }, [key, value]);
  return [value, setValue];
}

const Icon = ({ d }) => (
  <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>
);

const Logo = () => (
  <svg className="logo" viewBox="4 2 24 28" aria-hidden="true">
    <path d="M10.5 27V12.5a7.5 7.5 0 1 1 7.5 7.5h-2.2" fill="none" stroke="currentColor" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
    <circle cx="18" cy="12.5" r="2.6" fill="currentColor" />
  </svg>
);

// Aramadan sonra harita, sonuçların en çok toplandığı yere gider.
function busiestPlace(items) {
  const tally = new Map();
  let best = null;
  for (const i of items) {
    const k = `${i.lat},${i.lng}`;
    const n = (tally.get(k)?.n || 0) + 1;
    tally.set(k, { n });
    if (!best || n > best.n) best = { n, lat: i.lat, lng: i.lng, zoom: 5 };
  }
  return best;
}

export default function App() {
  const [lang, setLang] = useStored("palsermap-lang", "tr");
  const [theme, setTheme] = useStored("palsermap-theme", "night");
  const t = TEXT[lang];

  const [news, setNews] = useState([]);
  const [load, setLoad] = useState("loading"); // loading | ready | offline
  const [status, setStatus] = useState({ last_update: null, scanning: false });
  const [now, setNow] = useState(Date.now());
  const [refreshing, setRefreshing] = useState(false);

  const [input, setInput] = useState("");
  const [query, setQuery] = useState("");
  const [cat, setCat] = useState("all");
  const [range, setRange] = useState(48);
  const [hour, setHour] = useState(null); // kaç saat önce; null = hepsi

  const [clusterIds, setClusterIds] = useState(null);
  const [activeId, setActiveId] = useState(null);
  const [focus, setFocus] = useState(null);
  const [about, setAbout] = useState(false);
  const panel = useRef(null);
  const flyForQuery = useRef(false);

  useEffect(() => { document.documentElement.dataset.theme = theme; }, [theme]);
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);

  useEffect(() => {
    const id = setTimeout(() => {
      const next = input.trim();
      flyForQuery.current = Boolean(next);
      setQuery(next);
    }, 350);
    return () => clearTimeout(id);
  }, [input]);

  // Yeni istek eskisini iptal eder: yavaş gelen eski yanıt yeni sonucun üstüne yazamaz.
  const pending = useRef(null);
  const refresh = useCallback(async () => {
    pending.current?.abort();
    const ctrl = (pending.current = new AbortController());
    try {
      const [data, st] = await Promise.all([getNews(lang, range, query, ctrl.signal), getStatus()]);
      if (ctrl.signal.aborted) return;
      setNews(data.items);
      setStatus(st);
      setNow(Date.now());
      setLoad("ready");
      if (flyForQuery.current && data.items.length) setFocus(busiestPlace(data.items));
      flyForQuery.current = false;
    } catch (err) {
      if (err.name !== "AbortError") setLoad("offline");
    }
  }, [lang, range, query]);

  // İlk taramada ve bağlantı koptuğunda daha sık denenir.
  const pollMs = load === "offline" || status.scanning ? 10000 : POLL_MS;
  useEffect(() => { refresh(); }, [refresh]);
  useEffect(() => {
    const id = setInterval(refresh, pollMs);
    return () => clearInterval(id);
  }, [refresh, pollMs]);

  const inRange = useMemo(
    () => news.filter((i) => now - Date.parse(i.published_at) < range * HOUR),
    [news, now, range]
  );
  const inHour = useMemo(
    () => hour === null ? inRange : inRange.filter((i) => Math.floor(Math.max(0, now - Date.parse(i.published_at)) / HOUR) === hour),
    [inRange, hour, now]
  );
  const counts = useMemo(() => {
    const c = { all: inHour.length };
    for (const i of inHour) c[i.category] = (c[i.category] || 0) + 1;
    return c;
  }, [inHour]);
  const byCat = useCallback((list) => (cat === "all" ? list : list.filter((i) => i.category === cat)), [cat]);
  const visible = useMemo(() => byCat(inHour), [byCat, inHour]);
  const pulseItems = useMemo(() => byCat(inRange), [byCat, inRange]);

  const active = useMemo(() => activeId && news.find((i) => i.id === activeId), [news, activeId]);
  const cluster = useMemo(() => clusterIds && visible.filter((i) => clusterIds.has(i.id)), [visible, clusterIds]);
  const list = cluster || visible;

  // Filtre değişince eski seçim kapanır.
  useEffect(() => { setClusterIds(null); setActiveId(null); }, [cat, hour, range, query]);
  useEffect(() => { panel.current?.scrollTo(0, 0); }, [activeId, clusterIds, cat, hour, range, query]);

  const openFromList = (item) => {
    setActiveId(item.id);
    setFocus({ lat: item.lat, lng: item.lng, zoom: 6 });
  };
  const zoomToCluster = () =>
    setFocus({ bounds: list.map((i) => [i.lat, i.lng]) });
  const back = () => (activeId ? setActiveId(null) : setClusterIds(null));
  const closeAll = useCallback(() => { setActiveId(null); setClusterIds(null); }, []);
  const openCluster = useCallback((items) => { setActiveId(null); setClusterIds(new Set(items.map((i) => i.id))); }, []);
  const resetFilters = () => { setInput(""); setCat("all"); setHour(null); };

  async function manualRefresh() {
    setRefreshing(true);
    try { await scanNow(); } catch { /* bağlantı hatasını refresh() gösterir */ }
    await refresh();
    setRefreshing(false);
  }

  const filtered = query || cat !== "all" || hour !== null;
  return (
    <div className="app">
      <aside className="panel">
        <header className="brand">
          <Logo />
          <div><h1>PalserMap</h1><p>{t.tagline}</p></div>
          <div className="switch">
            {["tr", "en"].map((l) => (
              <button key={l} type="button" aria-pressed={lang === l} onClick={() => setLang(l)}>{l.toUpperCase()}</button>
            ))}
          </div>
        </header>

        <div className="search">
          <Icon d="M20 20l-4.2-4.2M11 18a7 7 0 1 1 0-14 7 7 0 0 1 0 14z" />
          <input value={input} onChange={(e) => setInput(e.target.value)} placeholder={t.search} aria-label={t.search} spellCheck={false} />
          {input && <button type="button" onClick={() => setInput("")} aria-label={t.clear}><Icon d="M6 6l12 12M18 6L6 18" /></button>}
        </div>

        <nav className="cats">
          <button type="button" aria-pressed={cat === "all"} onClick={() => setCat("all")}>{t.all}<b>{counts.all}</b></button>
          {CATEGORIES.map((c) => (
            <button key={c.key} type="button" aria-pressed={cat === c.key} onClick={() => setCat(cat === c.key ? "all" : c.key)}>
              <span className="dot" style={{ background: c.color }} />{c[lang]}<b>{counts[c.key] || 0}</b>
            </button>
          ))}
        </nav>

        <div className="feed-head">
          {active || cluster ? (
            <button type="button" className="link" onClick={back}><Icon d="M15 5l-7 7 7 7" />{t.back}</button>
          ) : (
            <h2>{query ? t.results(query) : t.latest}</h2>
          )}
          {!active && cluster && <span>{t.here(list.length)}</span>}
          {!active && cluster && <button type="button" className="link" onClick={zoomToCluster}>{t.zoomHere}</button>}
        </div>

        <div className="feed" ref={panel}>
          {load === "offline" && <p className="error">{t.offline}</p>}
          {active ? (
            <NewsDetail item={active} lang={lang} t={t} />
          ) : list.length ? (
            <NewsList items={list} resetKey={clusterIds || `${cat}${hour}${range}${query}`} lang={lang} t={t} onItem={openFromList} />
          ) : load !== "offline" && (
            <div className="empty">
              <p>{load === "loading" ? t.loading : filtered ? t.empty : t.firstScan}</p>
              {filtered && load === "ready" && <button type="button" className="secondary" onClick={resetFilters}>{t.resetFilters}</button>}
            </div>
          )}
        </div>

        <footer className="foot">
          <button type="button" onClick={manualRefresh} disabled={refreshing}>
            <Icon d="M20 11a8 8 0 1 0-2.3 6.3M20 5v6h-6" />{refreshing ? t.refreshing : t.refresh}
          </button>
          <span>{status.last_update && `${t.updated} ${clock(status.last_update)}`}</span>
          <button type="button" onClick={() => setTheme(theme === "night" ? "day" : "night")} title={t.theme} aria-label={t.theme}>
            <Icon d={theme === "night" ? "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.4 1.4M17.6 17.6L19 19M19 5l-1.4 1.4M6.4 17.6L5 19" : "M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z"} />
          </button>
          <button type="button" onClick={() => setAbout(true)}>{t.about}</button>
        </footer>
      </aside>

      <main className="stage">
        <NewsMap
          items={visible} focus={focus} activeItem={active} theme={theme} lang={lang} t={t}
          onItem={(i) => { setClusterIds(null); setActiveId(i.id); }} onCluster={openCluster} onBackground={closeAll}
        />
        <PulseStrip
          items={pulseItems} now={now} range={range} setRange={(n) => { setHour(null); setRange(n); }}
          hour={hour} setHour={setHour} cat={cat} t={t}
        />
      </main>
      <About open={about} onClose={() => setAbout(false)} lang={lang} t={t} />
    </div>
  );
}
