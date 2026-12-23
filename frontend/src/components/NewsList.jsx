import React, { useEffect, useState } from "react";
import { category } from "../lib/categories.js";
import { timeAgo } from "../lib/time.js";

const PAGE = 60;

export default function NewsList({ items, resetKey, lang, t, onItem }) {
  const [shown, setShown] = useState(PAGE);
  useEffect(() => setShown(PAGE), [resetKey]);

  return (
    <>
      <ol className="list">
        {items.slice(0, shown).map((i) => (
          <li key={i.id}>
            <button type="button" className="row" onClick={() => onItem(i)}>
              <span className="dot" style={{ background: category(i.category).color }} title={category(i.category)[lang]} />
              <span className="row-title">{i.title}</span>
              <span className="row-meta">{i.location_name} · {timeAgo(i.published_at, lang)} · {i.source}</span>
            </button>
          </li>
        ))}
      </ol>
      {items.length > shown && (
        <button type="button" className="more" onClick={() => setShown((n) => n + PAGE)}>{t.more}</button>
      )}
    </>
  );
}
