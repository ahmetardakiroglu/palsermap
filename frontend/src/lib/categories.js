// Renk ve etiketlerin tek kaynağı: filtreler, harita, liste ve nabız şeridi buradan okur.
export const CATEGORIES = [
  { key: "conflict", tr: "Asayiş ve çatışma", en: "Crime & conflict", color: "#ef5d60" },
  { key: "disaster", tr: "Afet", en: "Disaster", color: "#f2933a" },
  { key: "politics", tr: "Siyaset", en: "Politics", color: "#5b9cf5" },
  { key: "economy", tr: "Ekonomi", en: "Economy", color: "#35b887" },
  { key: "tech", tr: "Teknoloji ve yaşam", en: "Tech & life", color: "#b07df0" },
  { key: "general", tr: "Gündem", en: "General", color: "#93abb3" },
];

const byKey = new Map(CATEGORIES.map((c) => [c.key, c]));
const fallback = byKey.get("general");

export const category = (key) => byKey.get(key) || fallback;
