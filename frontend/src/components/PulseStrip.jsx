import React, { useMemo } from "react";
import { HOUR, clock } from "../lib/time.js";
import { category } from "../lib/categories.js";

/** Nabız şeridi: son 24/48 saatin saatlik haber sayısı. Bir saate dokununca harita o saate iner. */
export default function PulseStrip({ items, now, range, setRange, hour, setHour, cat, t }) {
  const counts = useMemo(() => {
    const out = new Array(range).fill(0);
    for (const i of items) {
      const h = Math.floor((now - Date.parse(i.published_at)) / HOUR);
      if (h >= 0 && h < range) out[range - 1 - h] += 1;
    }
    return out;
  }, [items, range, now]);
  const max = Math.max(1, ...counts);
  const color = cat === "all" ? undefined : category(cat).color;
  const span = (i) => `${clock(now - (range - i) * HOUR)}–${clock(now - (range - 1 - i) * HOUR)}`;
  const picked = hour === null ? null : range - 1 - hour;

  return (
    <section className="pulse" aria-label={t.pulse}>
      <div className="pulse-head">
        <span>{picked === null ? t.pulse : `${span(picked)} · ${counts[picked]} ${t.news}`}</span>
        {picked === null
          ? <span className="pulse-hint">{t.pulseHint}</span>
          : <button type="button" className="link" onClick={() => setHour(null)}>{t.clearHour}</button>}
        <div className="switch">
          {[24, 48].map((n) => (
            <button key={n} type="button" aria-pressed={range === n} onClick={() => setRange(n)}>{t.hours(n)}</button>
          ))}
        </div>
      </div>
      <div className="pulse-bars" style={{ "--bar": color }}>
        {counts.map((n, i) => (
          <button
            key={i} type="button" title={`${span(i)} · ${n} ${t.news}`} aria-label={`${span(i)}, ${n} ${t.news}`}
            aria-pressed={picked === i} className={picked !== null && picked !== i ? "dim" : ""}
            onClick={() => setHour(picked === i ? null : range - 1 - i)}
          >
            <i style={{ height: n ? `${Math.max(6, (n / max) * 100)}%` : "2px" }} />
          </button>
        ))}
      </div>
      <div className="pulse-axis">
        <span>{t.ago(range)}</span><span>{t.ago(range / 2)}</span><span>{t.now}</span>
      </div>
    </section>
  );
}
