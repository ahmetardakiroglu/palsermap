import dayjs from "dayjs";
import relativeTime from "dayjs/plugin/relativeTime.js";
import "dayjs/locale/tr.js";

dayjs.extend(relativeTime);

export const HOUR = 3600000;
export const timeAgo = (iso, lang) => dayjs(iso).locale(lang).fromNow();
export const fullDate = (iso, lang) =>
  new Date(iso).toLocaleString(lang === "tr" ? "tr-TR" : "en-GB", { dateStyle: "medium", timeStyle: "short" });
export const clock = (ms) =>
  new Date(ms).toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
