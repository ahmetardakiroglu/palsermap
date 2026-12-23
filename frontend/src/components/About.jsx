import React, { useEffect, useRef } from "react";

const CONTACT = import.meta.env.VITE_CONTACT_EMAIL;
const Ext = ({ href, children }) => <a href={href} target="_blank" rel="noreferrer">{children}</a>;

export default function About({ open, onClose, lang, t }) {
  const ref = useRef(null);
  useEffect(() => {
    if (open) ref.current.showModal();
    else ref.current.close();
  }, [open]);

  return (
    <dialog ref={ref} className="about" onClose={onClose} onClick={(e) => e.target === ref.current && onClose()}>
      <div className="about-body">
        <h2>PalserMap</h2>
        {lang === "tr" ? (
          <>
            <p>PalserMap haberleri olayın geçtiği yerde gösterir. Haber metinlerini yayımlamaz: başlığı, kısa bir alıntıyı ve kaynağın bağlantısını sunar. Haberlerin tüm hakları yayıncılarına aittir. PalserMap bu yayıncılarla bağlantılı değildir.</p>
            <h3>Veri kaynakları</h3>
            <ul>
              <li>Haber dizini: <Ext href="https://www.gdeltproject.org/">The GDELT Project</Ext> ve yayıncıların kendi RSS akışları</li>
              <li>Depremler: <Ext href="https://earthquake.usgs.gov/">USGS</Ext></li>
              <li>Doğa olayları: <Ext href="https://eonet.gsfc.nasa.gov/">NASA EONET</Ext></li>
              <li>Harita: <Ext href="https://www.naturalearthdata.com/">Natural Earth</Ext> (kamu malı)</li>
            </ul>
            <p>Konumlar başlıktan otomatik çıkarılır, yanılabilir. Sınırlar yalnızca yön bulmak içindir, siyasi görüş bildirmez.</p>
            {CONTACT && <><h3>Kaldırma talebi</h3><p>Yayıncıysanız ve içeriğinizin gösterilmesini istemiyorsanız <a href={`mailto:${CONTACT}`}>{CONTACT}</a> adresine yazın.</p></>}
          </>
        ) : (
          <>
            <p>PalserMap shows news where it happens. It does not republish articles: it offers the headline, a short quote and a link to the source. All rights to the stories belong to their publishers. PalserMap is not affiliated with them.</p>
            <h3>Data sources</h3>
            <ul>
              <li>News index: <Ext href="https://www.gdeltproject.org/">The GDELT Project</Ext> and publishers' own RSS feeds</li>
              <li>Earthquakes: <Ext href="https://earthquake.usgs.gov/">USGS</Ext></li>
              <li>Natural events: <Ext href="https://eonet.gsfc.nasa.gov/">NASA EONET</Ext></li>
              <li>Map: <Ext href="https://www.naturalearthdata.com/">Natural Earth</Ext> (public domain)</li>
            </ul>
            <p>Locations are extracted from headlines automatically and can be wrong. Borders are for orientation only and express no political view.</p>
            {CONTACT && <><h3>Removal requests</h3><p>If you are a publisher and don't want your content shown, write to <a href={`mailto:${CONTACT}`}>{CONTACT}</a>.</p></>}
          </>
        )}
        <button type="button" className="secondary" onClick={onClose}>{t.close}</button>
      </div>
    </dialog>
  );
}
