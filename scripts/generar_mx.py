# -*- coding: utf-8 -*-
"""Generador estático de GasolinasHoy México (https://mx.gasolinashoy.com).
Fuente oficial gratuita: Comisión Reguladora de Energía (CRE) — XML público de permisos y precios.
"""
import html
import json
import math
import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

BASE_URL = "https://mx.gasolinashoy.com"
ADSENSE_CLIENT = "ca-pub-5933333162299846"
CONTACT_EMAIL = "v3digitales.oficial@gmail.com"
ASSET_VER = "20261206v1"

CRE_PLACES_URL = "https://publicacionexterna.azurewebsites.net/publicaciones/places"
CRE_PRICES_URL = "https://publicacionexterna.azurewebsites.net/publicaciones/prices"

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Principales estados y zonas metropolitanas de México (sin generar miles de páginas vacías)
ZONAS_PRINCIPALES = [
    ("cdmx", "Ciudad de México (CDMX)", 19.4326, -99.1332),
    ("estado-de-mexico", "Estado de México (Toluca / Valle de México)", 19.2826, -99.6557),
    ("jalisco", "Guadalajara / Jalisco", 20.6597, -103.3496),
    ("nuevo-leon", "Monterrey / Nuevo León", 25.6866, -100.3161),
    ("puebla", "Puebla", 19.0414, -98.2063),
    ("baja-california", "Tijuana / Baja California", 32.5149, -117.0382),
    ("guanajuato", "León / Guanajuato", 21.1250, -101.6860),
    ("chihuahua", "Ciudad Juárez / Chihuahua", 31.6904, -106.4245),
    ("queretaro", "Querétaro", 20.5888, -100.3899),
    ("yucatan", "Mérida / Yucatán", 20.9674, -89.5926),
    ("quintana-roo", "Cancún / Quintana Roo", 21.1619, -86.8515),
    ("san-luis-potosi", "San Luis Potosí", 22.1565, -100.9855),
    ("aguascalientes", "Aguascalientes", 21.8853, -102.2916),
    ("coahuila", "Saltillo / Coahuila", 25.4232, -101.0053),
    ("sonora", "Hermosillo / Sonora", 29.0729, -110.9559),
    ("sinaloa", "Culiacán / Sinaloa", 24.8091, -107.3940),
    ("veracruz", "Veracruz", 19.1738, -96.1342),
    ("michoacan", "Morelia / Michoacán", 19.7060, -101.1950),
    ("tamaulipas", "Reynosa / Tamaulipas", 26.0508, -98.2979),
    ("oaxaca", "Oaxaca de Juárez / Oaxaca", 17.0732, -96.7266),
]


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _asignar_zona(lat: float, lon: float) -> tuple[str, str]:
    mejor = ZONAS_PRINCIPALES[0]
    mejor_d = 1e9
    for slug, nombre, zlat, zlon in ZONAS_PRINCIPALES:
        d = _haversine_km(lat, lon, zlat, zlon)
        if d < mejor_d:
            mejor_d = d
            mejor = (slug, nombre, zlat, zlon)
    return mejor[0], mejor[1]


def _descargar_xml(url: str) -> ET.Element:
    req = urllib.request.Request(url, headers={"User-Agent": "GasolinasHoyMX/1.0"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
    return ET.fromstring(raw)


def cargar_estaciones_cre() -> list[dict]:
    places_root = _descargar_xml(CRE_PLACES_URL)
    prices_root = _descargar_xml(CRE_PRICES_URL)

    precios_map: dict[str, dict[str, float]] = {}
    for p_el in prices_root.findall("place"):
        pid = (p_el.attrib.get("place_id") or "").strip()
        if not pid:
            continue
        p_dict: dict[str, float] = {}
        for gp in p_el.findall("gas_price"):
            tipo = (gp.attrib.get("type") or "").strip().lower()
            try:
                val = float((gp.text or "").strip())
            except ValueError:
                continue
            if 10.0 <= val <= 45.0 and tipo in ("regular", "premium", "diesel"):
                p_dict[tipo] = round(val, 2)
        if p_dict:
            precios_map[pid] = p_dict

    estaciones: list[dict] = []
    for st_el in places_root.findall("place"):
        pid = (st_el.attrib.get("place_id") or "").strip()
        if pid not in precios_map:
            continue
        name = (st_el.findtext("name") or "Estación de Servicio").strip()
        cre_id = (st_el.findtext("cre_id") or "").strip()
        loc = st_el.find("location")
        if loc is None:
            continue
        try:
            lon = float((loc.findtext("x") or "0").strip())
            lat = float((loc.findtext("y") or "0").strip())
        except ValueError:
            continue
        if not (14.0 <= lat <= 33.5 and -119.0 <= lon <= -86.0):
            continue
        zslug, znombre = _asignar_zona(lat, lon)
        pr = precios_map[pid]
        estaciones.append({
            "id": pid,
            "cre_id": cre_id,
            "nombre": name,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "zona_slug": zslug,
            "zona_nombre": znombre,
            "regular": pr.get("regular", 0.0),
            "premium": pr.get("premium", 0.0),
            "diesel": pr.get("diesel", 0.0),
        })
    return estaciones


def _head_html(title: str, desc: str, canonical: str, prefix: str = "", extra_head: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="es-MX">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(desc)}">
  <link rel="canonical" href="{html.escape(canonical)}">
  <meta property="og:locale" content="es_MX">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(desc)}">
  <meta property="og:url" content="{html.escape(canonical)}">
  <meta property="og:site_name" content="GasolinasHoy México">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Inter+Tight:wght@700;800&family=JetBrains+Mono:wght@500;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{prefix}assets/style.css?v={ASSET_VER}">
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>
  {extra_head}
</head>"""


def _nav_html(prefix: str = "") -> str:
    return f"""<div class="gr-nav-shell" style="padding:14px 18px 0;">
  <header class="gr-nav-pill">
    <a class="gr-logo" href="{prefix}index.html">
      <span class="gr-logo-badge">G</span>
      <span>GasolinasHoy MX</span>
    </a>
    <nav class="gr-nav-links" aria-label="Navegación principal">
      <a class="active" href="{prefix}index.html#buscador"><span class="gr-nav-dot"></span> Buscador</a>
      <a href="{prefix}index.html#ranking">Ranking nacional</a>
      <a href="{prefix}index.html#estados">Estados</a>
    </nav>
    <a class="gr-nav-btn" href="{prefix}index.html#buscador">Comparar ahora <span class="gr-arrow">→</span></a>
  </header>
</div>"""


def _footer_html(fecha_str: str, prefix: str = "") -> str:
    return f"""<footer><div class="wrap">GasolinasHoy México · Fuente oficial: Comisión Reguladora de Energía (CRE, {html.escape(fecha_str)}).<div class="gh-footer-links"><a href="{prefix}sobre-nosotros.html">Sobre nosotros</a><a href="{prefix}contacto.html">Contacto</a><a href="{prefix}aviso-legal.html">Aviso Legal</a><a href="{prefix}privacidad.html">Privacidad</a><a href="{prefix}cookies.html">Cookies</a></div></div></footer>
<div id="ghCookieBanner" class="gh-cookie-banner" hidden><span>Usamos almacenamiento local técnico y cookies publicitarias de terceros (Google AdSense) si las aceptas. <a href="{prefix}cookies.html">Política de Cookies</a></span><div style="display:flex;gap:8px;"><button type="button" class="fuel-btn active" onclick="setGhCookie('accepted')">Aceptar</button><button type="button" class="fuel-btn" onclick="setGhCookie('rejected')">Rechazar</button></div></div>
<script src="{prefix}assets/app.js?v={ASSET_VER}"></script>"""


def _render_card(st: dict, media_reg: float) -> str:
    p = st["regular"] or st["premium"] or st["diesel"]
    diff = p - media_reg if media_reg > 0 and st["regular"] > 0 else 0.0
    save = -diff * 45.0
    badge_cls = "badge-cheap" if diff <= -0.05 else ("badge-high" if diff >= 0.25 else "badge-mid")
    badge_txt = f"{diff:.2f} MXN/L · Ahorras ${save:.2f} MXN" if diff <= -0.05 else f"{diff:+.2f} MXN/L vs media"
    reg_s = f"${st['regular']:.2f}" if st["regular"] > 0 else "—"
    prem_s = f"${st['premium']:.2f}" if st["premium"] > 0 else "—"
    dies_s = f"${st['diesel']:.2f}" if st["diesel"] > 0 else "—"
    gmaps = f"https://www.google.com/maps/dir/?api=1&destination={st['lat']},{st['lon']}"
    amaps = f"https://maps.apple.com/?daddr={st['lat']},{st['lon']}&dirflg=d"
    return f"""<article class="station-card" data-regular="{st['regular']:.2f}" data-premium="{st['premium']:.2f}" data-diesel="{st['diesel']:.2f}">
  <div>
    <div class="station-brand">{html.escape(st['nombre'])}</div>
    <div class="station-addr">{html.escape(st['zona_nombre'])} · Permiso CRE: {html.escape(st['cre_id'] or 'N/D')}</div>
    <div class="station-meta">
      <span>Regular: <strong class="mono">{reg_s}</strong></span>
      <span>Premium: <strong class="mono">{prem_s}</strong></span>
      <span>Diésel: <strong class="mono">{dies_s}</strong></span>
    </div>
  </div>
  <div class="price-box">
    <div class="price-val mono">${p:.2f} MXN/L</div>
    <div><span class="badge {badge_cls} diff-badge">{badge_txt}</span></div>
    <a class="btn-maps" href="{gmaps}" data-apple-href="{amaps}" target="_blank" rel="noopener noreferrer">Cómo llegar (Maps)</a>
  </div>
</article>"""


def _calcular_medias(lista: list[dict]) -> dict[str, float]:
    out = {}
    for k in ("regular", "premium", "diesel"):
        vals = [x[k] for x in lista if x[k] > 0]
        out[k] = round(sum(vals) / len(vals), 2) if vals else 0.0
    return out


def generar_sitio() -> None:
    print("[MX] Descargando datos oficiales públicos de la CRE México...")
    estaciones = cargar_estaciones_cre()
    fecha_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    medias = _calcular_medias(estaciones)
    print(f"[MX] Estaciones válidas: {len(estaciones)} | Media Regular: ${medias['regular']:.2f} MXN/L")

    por_zona: dict[str, list[dict]] = {slug: [] for slug, _, _, _ in ZONAS_PRINCIPALES}
    for st in estaciones:
        por_zona[st["zona_slug"]].append(st)

    index_js_data = [
        {"n": nombre, "u": f"estado/{slug}/index.html", "c": len(por_zona[slug])}
        for slug, nombre, _, _ in ZONAS_PRINCIPALES
        if por_zona[slug]
    ]

    top_nac = sorted(
        [s for s in estaciones if s["regular"] > 0],
        key=lambda x: x["regular"],
    )[:15]
    cards_html = "\n".join(_render_card(s, medias["regular"]) for s in top_nac)
    zonas_links = "\n".join(
        f'<a class="fuel-btn" href="estado/{slug}/index.html">{html.escape(nombre)} ({len(por_zona[slug])})</a>'
        for slug, nombre, _, _ in ZONAS_PRINCIPALES
        if por_zona[slug]
    )

    schema_ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": "GasolinasHoy México",
        "url": f"{BASE_URL}/",
        "applicationCategory": "UtilitiesApplication",
        "operatingSystem": "Web",
        "inLanguage": "es-MX",
    }, ensure_ascii=False)

    index_html = f"""{_head_html(
        "Gasolineras más baratas en México hoy · Precios CRE en tiempo real",
        "Compara precios oficiales de gasolina Regular (Magna), Premium y Diésel en México con datos abiertos de la CRE.",
        f"{BASE_URL}/",
        extra_head=f'<script type="application/ld+json">{schema_ld}</script>',
    )}
<body>
<section class="gr-hero-wrap" aria-label="Comparador interactivo de gasolineras en México">
  <div id="grMapBg" class="gr-map-bg">
    <svg class="gr-map-svg" viewBox="0 0 1200 700" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <rect width="1200" height="700" fill="#F4F0E8" />
      <g fill="#EFE8DC">
        <rect x="40" y="30" width="170" height="105" rx="10" />
        <rect x="260" y="30" width="210" height="105" rx="10" />
        <rect x="520" y="30" width="220" height="105" rx="10" />
        <rect x="790" y="30" width="260" height="105" rx="10" />
        <rect x="40" y="190" width="170" height="140" rx="10" />
        <rect x="450" y="190" width="290" height="105" rx="10" />
        <rect x="40" y="385" width="210" height="145" rx="10" />
        <rect x="300" y="385" width="220" height="145" rx="10" />
        <rect x="570" y="385" width="210" height="145" rx="10" />
      </g>
      <g stroke="#FFFFFF" stroke-linecap="round">
        <line x1="0" y1="160" x2="1200" y2="160" stroke-width="22" />
        <line x1="0" y1="355" x2="1200" y2="355" stroke-width="24" />
        <line x1="235" y1="0" x2="235" y2="700" stroke-width="20" />
        <line x1="765" y1="0" x2="765" y2="700" stroke-width="22" />
      </g>
      <g fill="#9CA3AF" font-family="Inter,sans-serif" font-size="11" font-weight="700" letter-spacing="1.4">
        <text x="110" y="164">PASEO DE LA REFORMA</text>
        <text x="530" y="359">AV. INSURGENTES SUR</text>
        <text x="239" y="480" transform="rotate(-90 239 480)">PERIFÉRICO</text>
      </g>
    </svg>
  </div>
  {_nav_html()}
  <div class="gr-grid">
    <div>
      <div class="gr-live-pill">
        <span class="gr-pulse-dot"></span>
        <span class="gr-live-tag">EN VIVO</span>
        <span><strong>{len(estaciones)}</strong> estaciones CRE activas</span>
      </div>
      <h1 class="gr-h1">Ahorra en cada carga, <span class="gr-h1-accent">en tu ruta.</span></h1>
      <p class="gr-sub">Precios públicos oficiales de la Comisión Reguladora de Energía (CRE México) actualizados ({html.escape(fecha_str)}). Compara Regular, Premium y Diésel en MXN/L.</p>
      <div class="gr-actions">
        <a class="gr-btn-primary" href="#buscador">Buscar gasolinera barata <span>→</span></a>
        <a class="gr-btn-secondary" href="#estados">Ver estados principales</a>
      </div>
    </div>
    <div class="gr-iphone" aria-label="Vista previa móvil del comparador">
      <div class="gr-iphone-screen">
        <div class="gr-status-bar"><span>9:41</span><div class="gr-island"></div><span>5G</span></div>
        <div class="gr-lens-window">
          <div id="grLensPin" class="gr-lens-pin">Regular · ${medias['regular']:.2f} MXN/L</div>
          <button type="button" class="gr-lens-chip active" data-brand="Regular" data-price="{medias['regular']:.2f}" style="left:14%;top:22%;">Regular · ${medias['regular']:.2f}</button>
          <button type="button" class="gr-lens-chip" data-brand="Premium" data-price="{medias['premium']:.2f}" style="right:10%;top:24%;">Premium · ${medias['premium']:.2f}</button>
          <button type="button" class="gr-lens-chip" data-brand="Diésel" data-price="{medias['diesel']:.2f}" style="left:12%;bottom:18%;">Diésel · ${medias['diesel']:.2f}</button>
        </div>
        <div class="gr-sheet">
          <div class="gr-fuel-cards">
            <div class="gr-fuel-card active"><div class="fn">Regular</div><div class="fp mono">${medias['regular']:.2f}</div></div>
            <div class="gr-fuel-card"><div class="fn">Premium</div><div class="fp mono">${medias['premium']:.2f}</div></div>
            <div class="gr-fuel-card"><div class="fn">Diésel</div><div class="fp mono">${medias['diesel']:.2f}</div></div>
          </div>
        </div>
      </div>
    </div>
  </div>
</section>

<main class="wrap">
  <section class="hero" id="buscador">
    <h2>Buscador por estado y calculadora de tanque</h2>
    <p class="lead">Media nacional Gasolina Regular: <strong class="mono">${medias['regular']:.2f} MXN/L</strong> · Elige combustible y tamaño de tanque.</p>
    <div id="media-ref" data-regular="{medias['regular']:.2f}" data-premium="{medias['premium']:.2f}" data-diesel="{medias['diesel']:.2f}"></div>
    <div class="fuel-tabs" role="tablist" aria-label="Seleccionar combustible">
      <button type="button" class="fuel-btn active" data-fuel="regular">Gasolina Regular (Magna)</button>
      <button type="button" class="fuel-btn" data-fuel="premium">Gasolina Premium</button>
      <button type="button" class="fuel-btn" data-fuel="diesel">Diésel</button>
    </div>
    <div class="controls-panel" style="grid-template-columns: 2fr 1fr;">
      <div class="ctrl">
        <label for="search-muni">Buscar estado o ciudad principal</label>
        <input id="search-muni" type="search" placeholder="Ej: CDMX, Guadalajara, Monterrey, Puebla, Tijuana...">
      </div>
      <div class="ctrl">
        <label for="calc-litros">Tamaño de tanque (litros)</label>
        <input id="calc-litros" type="number" min="10" max="150" value="45">
      </div>
    </div>
    <div id="search-results-box" class="search-results"></div>
    <div class="kpi-strip">
      <div class="kpi"><div class="lbl">Media nacional Regular</div><div class="val mono" id="kpi-media-val">${medias['regular']:.2f} MXN/L</div></div>
      <div class="kpi"><div class="lbl">Media Premium</div><div class="val mono">${medias['premium']:.2f} MXN/L</div></div>
      <div class="kpi"><div class="lbl">Media Diésel</div><div class="val mono">${medias['diesel']:.2f} MXN/L</div></div>
      <div class="kpi"><div class="lbl">Estaciones CRE</div><div class="val mono">{len(estaciones)}</div></div>
    </div>
  </section>

  <section id="ranking" style="margin-top:24px;">
    <h2>Ranking nacional · Estaciones más baratas (Regular / Magna)</h2>
    <div class="stations-list">{cards_html}</div>
  </section>

  <section id="estados" style="margin-top:34px;">
    <h2>Estados y zonas metropolitanas principales</h2>
    <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:14px;">{zonas_links}</div>
  </section>
</main>
<script>window.GH_INDEX = {json.dumps(index_js_data, ensure_ascii=False)};</script>
{_footer_html(fecha_str)}
</body></html>"""

    with open(os.path.join(ROOT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html)

    sitemap_urls = [
        f"{BASE_URL}/",
        f"{BASE_URL}/sobre-nosotros.html",
        f"{BASE_URL}/contacto.html",
        f"{BASE_URL}/aviso-legal.html",
        f"{BASE_URL}/privacidad.html",
        f"{BASE_URL}/cookies.html",
    ]

    for slug, nombre, _, _ in ZONAS_PRINCIPALES:
        ests = por_zona[slug]
        if not ests:
            continue
        zdir = os.path.join(ROOT_DIR, "estado", slug)
        os.makedirs(zdir, exist_ok=True)
        m_z = _calcular_medias(ests)
        top_z = sorted([s for s in ests if s["regular"] > 0], key=lambda x: x["regular"])[:25]
        z_cards = "\n".join(_render_card(s, m_z["regular"] or medias["regular"]) for s in top_z)
        z_url = f"{BASE_URL}/estado/{slug}/"
        sitemap_urls.append(z_url)
        z_html = f"""{_head_html(
            f"Gasolineras baratas en {nombre} hoy · Precios CRE",
            f"Consulta las estaciones de servicio más económicas en {nombre}. Regular ${m_z['regular']:.2f} MXN/L.",
            z_url,
            prefix="../../",
        )}
<body>
{_nav_html(prefix="../../")}
<main class="wrap" style="padding-top:24px;">
  <h1>Gasolineras en {html.escape(nombre)}</h1>
  <p class="lead">Estaciones analizadas: <strong>{len(ests)}</strong> · Media Regular: <strong class="mono">${m_z['regular']:.2f} MXN/L</strong> · Premium: <strong class="mono">${m_z['premium']:.2f} MXN/L</strong> · Diésel: <strong class="mono">${m_z['diesel']:.2f} MXN/L</strong></p>
  <div id="media-ref" data-regular="{m_z['regular']:.2f}" data-premium="{m_z['premium']:.2f}" data-diesel="{m_z['diesel']:.2f}"></div>
  <div class="fuel-tabs">
    <button type="button" class="fuel-btn active" data-fuel="regular">Gasolina Regular</button>
    <button type="button" class="fuel-btn" data-fuel="premium">Gasolina Premium</button>
    <button type="button" class="fuel-btn" data-fuel="diesel">Diésel</button>
  </div>
  <div class="stations-list">{z_cards}</div>
  <p style="margin-top:24px;"><a href="../../index.html">← Volver al buscador nacional de México</a></p>
</main>
{_footer_html(fecha_str, prefix="../../")}
</body></html>"""
        with open(os.path.join(zdir, "index.html"), "w", encoding="utf-8") as f:
            f.write(z_html)

    legal_pages = {
        "aviso-legal.html": (
            "Aviso Legal — GasolinasHoy México",
            f"""<h1>Aviso Legal</h1>
<p><strong>GasolinasHoy México</strong> (<a href="{BASE_URL}/">{BASE_URL}</a>) es un portal informativo gratuito de consulta de precios de combustibles en la República Mexicana.</p>
<h2>Fuente oficial de datos (CRE)</h2>
<p>Los precios, permisos y ubicaciones mostrados proceden exclusivamente de los datos abiertos públicos de la <strong>Comisión Reguladora de Energía (CRE)</strong> de México (endpoints públicos <code>places</code> y <code>prices</code>). Los importes mostrados tienen carácter informativo; el precio vinculante es siempre el exhibido en la estación de servicio.</p>
<h2>Contacto</h2>
<p>Correo de contacto: <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p>""",
        ),
        "privacidad.html": (
            "Política de Privacidad — GasolinasHoy México",
            f"""<h1>Política de Privacidad</h1>
<p>GasolinasHoy México no solicita registro ni recopila datos personales identificativos para consultar precios de gasolineras. Para consultas escriba a <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p>""",
        ),
        "cookies.html": (
            "Política de Cookies — GasolinasHoy México",
            """<h1>Política de Cookies</h1>
<p>Utilizamos almacenamiento local técnico (<code>gh_cookie_consent</code>) para recordar tu preferencia y, si lo aceptas, cookies publicitarias de Google AdSense.</p>
<p id="cookie-consent-status"></p>
<button type="button" class="fuel-btn active" onclick="openGhCookieBanner()">Cambiar preferencia de cookies</button>""",
        ),
        "sobre-nosotros.html": (
            "Sobre Nosotros — GasolinasHoy México",
            """<h1>Sobre GasolinasHoy México</h1>
<p>Comparador independiente y gratuito de precios de gasolina Regular (Magna), Premium y Diésel en México basado en los datos públicos abiertos de la Comisión Reguladora de Energía (CRE).</p>""",
        ),
        "contacto.html": (
            "Contacto — GasolinasHoy México",
            f"""<h1>Contacto</h1>
<p>Para sugerencias o incidencias técnicas escribe a <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p>""",
        ),
    }

    for fname, (title, body) in legal_pages.items():
        l_html = f"""{_head_html(title, title, f"{BASE_URL}/{fname}")}
<body>
{_nav_html()}
<main class="wrap" style="padding:26px 18px;">
  <article class="legal-card">{body}<p style="margin-top:24px;"><a href="index.html">← Volver al buscador nacional</a></p></article>
</main>
{_footer_html(fecha_str)}
</body></html>"""
        with open(os.path.join(ROOT_DIR, fname), "w", encoding="utf-8") as f:
            f.write(l_html)

    sm_items = "\n".join(f"  <url><loc>{html.escape(u)}</loc></url>" for u in sitemap_urls)
    sitemap_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{sm_items}
</urlset>
"""
    with open(os.path.join(ROOT_DIR, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap_xml)

    print(f"[MX] Generado correctamente: {len(sitemap_urls)} URLs en sitemap.xml")


if __name__ == "__main__":
    generar_sitio()
