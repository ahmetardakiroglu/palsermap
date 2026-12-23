import React, { useEffect, useRef, useState } from "react";
import { category } from "../lib/categories.js";
import { fullDate } from "../lib/time.js";
import { getSummary } from "../lib/api.js";

export default function NewsDetail({ item, lang, t }) {
  const [ai, setAi] = useState({ state: "idle" });
  const current = useRef("");
  const key = `${item.id}:${lang}`;
  current.current = key;
  useEffect(() => setAi({ state: "idle" }), [key]);

  // İstek yalnızca düğmeye basınca gider; geç gelen yanıt başka habere yazılmaz.
  async function summarize() {
    setAi({ state: "loading" });
    try {
      const { summary } = await getSummary(item.id, lang);
      if (current.current === key) setAi({ state: "done", text: summary });
    } catch (err) {
      if (current.current === key) setAi({ state: "error", text: t.aiErrors[err.message] || t.aiErrors.other });
    }
  }

  const cat = category(item.category);
  return (
    <article className="detail">
      <p className="detail-cat"><span className="dot" style={{ background: cat.color }} />{cat[lang]} · {item.location_name}</p>
      <h2>{item.title}</h2>
      <p className="detail-src"><b>{item.source}</b> · {fullDate(item.published_at, lang)}</p>
      {item.snippet && (
        <blockquote>
          {item.snippet}
          {!item.sample && <footer>{t.quote}</footer>}
        </blockquote>
      )}
      {item.translated && <p className="note">{t.translated}</p>}
      {item.link && (
        <a className="primary" href={item.link} target="_blank" rel="noopener noreferrer">{t.readAt(item.source)}</a>
      )}
      {!item.sample && ai.state !== "done" && (
        <button type="button" className="secondary" onClick={summarize} disabled={ai.state === "loading"}>
          {ai.state === "loading" ? t.aiLoading : t.aiButton}
        </button>
      )}
      <div aria-live="polite">
        {ai.state === "error" && <p className="error">{ai.text}</p>}
        {ai.state === "done" && <div className="ai"><p>{ai.text}</p><small>{t.aiNote}</small></div>}
      </div>
    </article>
  );
}
