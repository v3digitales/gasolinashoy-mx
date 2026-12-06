# -*- coding: utf-8 -*-
"""Generador estático de GasolinasHoy México (https://mx.gasolinashoy.com).
Fuente oficial gratuita: Comisión Reguladora de Energía (CRE) — XML público de permisos y precios.
Granularidad: Nacional -> Estado -> Municipio / Alcaldía (>= 3 estaciones).
"""
import html
import json
import math
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

BASE_URL = "https://mx.gasolinashoy.com"
ADSENSE_CLIENT = "ca-pub-5933333162299846"
CONTACT_EMAIL = "v3digitales.oficial@gmail.com"
ASSET_VER = "20261206v3"

CRE_PLACES_URL = "https://publicacionexterna.azurewebsites.net/publicaciones/places"
CRE_PRICES_URL = "https://publicacionexterna.azurewebsites.net/publicaciones/prices"

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ZONAS_PRINCIPALES = [
    ("cdmx", "Ciudad de México (CDMX)", 19.4326, -99.1332),
    ("estado-de-mexico", "Estado de México", 19.2826, -99.6557),
    ("jalisco", "Jalisco", 20.6597, -103.3496),
    ("nuevo-leon", "Nuevo León", 25.6866, -100.3161),
    ("puebla", "Puebla", 19.0414, -98.2063),
    ("baja-california", "Baja California", 32.5149, -117.0382),
    ("guanajuato", "Guanajuato", 21.1250, -101.6860),
    ("chihuahua", "Chihuahua", 31.6904, -106.4245),
    ("queretaro", "Querétaro", 20.5888, -100.3899),
    ("yucatan", "Yucatán", 20.9674, -89.5926),
    ("quintana-roo", "Quintana Roo", 21.1619, -86.8515),
    ("san-luis-potosi", "San Luis Potosí", 22.1565, -100.9855),
    ("aguascalientes", "Aguascalientes", 21.8853, -102.2916),
    ("coahuila", "Coahuila", 25.4232, -101.0053),
    ("sonora", "Sonora", 29.0729, -110.9559),
    ("sinaloa", "Sinaloa", 24.8091, -107.3940),
    ("veracruz", "Veracruz", 19.1738, -96.1342),
    ("michoacan", "Michoacán", 19.7060, -101.1950),
    ("tamaulipas", "Tamaulipas", 26.0508, -98.2979),
    ("oaxaca", "Oaxaca", 17.0732, -96.7266),
]

# Catálogo oficial de municipios y alcaldías principales: (slug, nombre, estado_slug, lat, lon, radio_km)
MUNICIPIOS_PRINCIPALES = [
    # CDMX (16 alcaldías)
    ("iztapalapa", "Iztapalapa", "cdmx", 19.3574, -99.0671, 8.5),
    ("gustavo-a-madero", "Gustavo A. Madero", "cdmx", 19.4869, -99.1133, 8.0),
    ("alvaro-obregon", "Álvaro Obregón", "cdmx", 19.3596, -99.2015, 7.5),
    ("benito-juarez-cdmx", "Benito Juárez", "cdmx", 19.3718, -99.1578, 5.5),
    ("coyoacan", "Coyoacán", "cdmx", 19.3275, -99.1560, 6.5),
    ("cuauhtemoc-cdmx", "Cuauhtémoc", "cdmx", 19.4357, -99.1460, 5.5),
    ("miguel-hidalgo", "Miguel Hidalgo", "cdmx", 19.4310, -99.2050, 6.5),
    ("tlalpan", "Tlalpan", "cdmx", 19.2570, -99.1710, 10.0),
    ("venustiano-carranza", "Venustiano Carranza", "cdmx", 19.4230, -99.1040, 5.5),
    ("azcapotzalco", "Azcapotzalco", "cdmx", 19.4869, -99.1856, 5.5),
    ("iztacalco", "Iztacalco", "cdmx", 19.3955, -99.0977, 5.0),
    ("tlahuac", "Tláhuac", "cdmx", 19.2869, -99.0052, 8.0),
    ("xochimilco", "Xochimilco", "cdmx", 19.2572, -99.1040, 8.5),
    ("cuajimalpa", "Cuajimalpa de Morelos", "cdmx", 19.3578, -99.2997, 8.0),
    ("magdalena-contreras", "La Magdalena Contreras", "cdmx", 19.3050, -99.2410, 7.0),
    ("milpa-alta", "Milpa Alta", "cdmx", 19.1922, -99.0230, 10.0),
    # Estado de México
    ("ecatepec-de-morelos", "Ecatepec de Morelos", "estado-de-mexico", 19.6018, -99.0507, 11.0),
    ("nezahualcoyotl", "Nezahualcóyotl", "estado-de-mexico", 19.4006, -99.0148, 7.5),
    ("naucalpan-de-juarez", "Naucalpan de Juárez", "estado-de-mexico", 19.4785, -99.2396, 9.0),
    ("tlalnepantla-de-baz", "Tlalnepantla de Baz", "estado-de-mexico", 19.5389, -99.1948, 8.5),
    ("toluca", "Toluca", "estado-de-mexico", 19.2826, -99.6557, 16.0),
    ("metepec", "Metepec", "estado-de-mexico", 19.2517, -99.6050, 9.0),
    ("atizapan-de-zaragoza", "Atizapán de Zaragoza", "estado-de-mexico", 19.5562, -99.2673, 9.0),
    ("cuautitlan-izcalli", "Cuautitlán Izcalli", "estado-de-mexico", 19.6468, -99.2140, 10.0),
    ("chimalhuacan", "Chimalhuacán", "estado-de-mexico", 19.4192, -98.9486, 8.0),
    ("texcoco", "Texcoco", "estado-de-mexico", 19.5119, -98.8829, 14.0),
    ("tecamac", "Tecámac", "estado-de-mexico", 19.7128, -98.9690, 12.0),
    ("chalco", "Chalco", "estado-de-mexico", 19.2611, -98.8975, 12.0),
    # Jalisco
    ("guadalajara", "Guadalajara", "jalisco", 20.6736, -103.3440, 9.5),
    ("zapopan", "Zapopan", "jalisco", 20.7214, -103.3918, 13.0),
    ("tlaquepaque", "San Pedro Tlaquepaque", "jalisco", 20.6409, -103.3119, 9.0),
    ("tonala", "Tonalá", "jalisco", 20.6244, -103.2342, 9.5),
    ("tlajomulco-de-zuniga", "Tlajomulco de Zúñiga", "jalisco", 20.4737, -103.4437, 15.0),
    ("puerto-vallarta", "Puerto Vallarta", "jalisco", 20.6534, -105.2253, 18.0),
    # Nuevo León
    ("monterrey", "Monterrey", "nuevo-leon", 25.6866, -100.3161, 11.0),
    ("guadalupe-nl", "Guadalupe", "nuevo-leon", 25.6768, -100.2565, 9.0),
    ("apodaca", "Apodaca", "nuevo-leon", 25.7817, -100.1886, 12.0),
    ("san-nicolas-de-los-garza", "San Nicolás de los Garza", "nuevo-leon", 25.7417, -100.2833, 8.0),
    ("san-pedro-garza-garcia", "San Pedro Garza García", "nuevo-leon", 25.6572, -100.4027, 8.0),
    ("santa-catarina", "Santa Catarina", "nuevo-leon", 25.6733, -100.4581, 11.0),
    ("escobedo", "General Escobedo", "nuevo-leon", 25.8089, -100.3267, 10.0),
    # Puebla
    ("puebla", "Puebla", "puebla", 19.0414, -98.2063, 15.0),
    ("san-andres-cholula", "San Andrés Cholula", "puebla", 19.0510, -98.2990, 8.5),
    ("tehuacan", "Tehuacán", "puebla", 18.4631, -97.3928, 18.0),
    # Baja California
    ("tijuana", "Tijuana", "baja-california", 32.5149, -117.0382, 18.0),
    ("mexicali", "Mexicali", "baja-california", 32.6245, -115.4523, 25.0),
    ("ensenada", "Ensenada", "baja-california", 31.8667, -116.5964, 22.0),
    # Guanajuato
    ("leon", "León", "guanajuato", 21.1250, -101.6860, 18.0),
    ("irapuato", "Irapuato", "guanajuato", 20.6767, -101.3563, 16.0),
    ("celaya", "Celaya", "guanajuato", 20.5289, -100.8157, 16.0),
    ("salamanca", "Salamanca", "guanajuato", 20.5739, -101.1957, 14.0),
    # Chihuahua
    ("ciudad-juarez", "Ciudad Juárez", "chihuahua", 31.6904, -106.4245, 22.0),
    ("chihuahua", "Chihuahua", "chihuahua", 28.6330, -106.0691, 22.0),
    # Querétaro
    ("queretaro", "Querétaro", "queretaro", 20.5888, -100.3899, 16.0),
    ("san-juan-del-rio", "San Juan del Río", "queretaro", 20.3889, -99.9961, 16.0),
    ("el-marques", "El Marqués", "queretaro", 20.6300, -100.2800, 14.0),
    # Yucatán & Quintana Roo
    ("merida", "Mérida", "yucatan", 20.9674, -89.5926, 20.0),
    ("cancun", "Cancún (Benito Juárez)", "quintana-roo", 21.1619, -86.8515, 20.0),
    ("playa-del-carmen", "Playa del Carmen (Solidaridad)", "quintana-roo", 20.6296, -87.0739, 18.0),
    ("chetumal", "Chetumal (Othón P. Blanco)", "quintana-roo", 18.5001, -88.2961, 20.0),
    # Otros estados principales
    ("san-luis-potosi", "San Luis Potosí", "san-luis-potosi", 22.1565, -100.9855, 20.0),
    ("aguascalientes", "Aguascalientes", "aguascalientes", 21.8853, -102.2916, 20.0),
    ("saltillo", "Saltillo", "coahuila", 25.4232, -101.0053, 20.0),
    ("torreon", "Torreón", "coahuila", 25.5428, -103.4068, 20.0),
    ("hermosillo", "Hermosillo", "sonora", 29.0729, -110.9559, 22.0),
    ("ciudad-obregon", "Ciudad Obregón (Cajeme)", "sonora", 27.4828, -109.9304, 20.0),
    ("culiacan", "Culiacán", "sinaloa", 24.8091, -107.3940, 22.0),
    ("mazatlan", "Mazatlán", "sinaloa", 23.2494, -106.4111, 20.0),
    ("los-mochis", "Los Mochis (Ahome)", "sinaloa", 25.7905, -108.9859, 20.0),
    ("veracruz", "Veracruz", "veracruz", 19.1738, -96.1342, 16.0),
    ("xalapa", "Xalapa", "veracruz", 19.5438, -96.9102, 16.0),
    ("coatzacoalcos", "Coatzacoalcos", "veracruz", 18.1345, -94.4589, 18.0),
    ("morelia", "Morelia", "michoacan", 19.7060, -101.1950, 20.0),
    ("uruapan", "Uruapan", "michoacan", 19.4111, -102.0564, 18.0),
    ("reynosa", "Reynosa", "tamaulipas", 26.0508, -98.2979, 20.0),
    ("matamoros", "Matamoros", "tamaulipas", 25.8690, -97.5027, 20.0),
    ("tampico", "Tampico", "tamaulipas", 22.2331, -97.8611, 16.0),
    ("oaxaca-de-juarez", "Oaxaca de Juárez", "oaxaca", 17.0732, -96.7266, 20.0),
]

ESTADO_NOMBRE_MAP = {slug: nombre for slug, nombre, _, _ in ZONAS_PRINCIPALES}


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _asignar_ubicacion(lat: float, lon: float) -> tuple[str, str, str, str]:
    mejor_mun = None
    mejor_d = 1e9
    for mslug, mnombre, eslug, mlat, mlon, radio in MUNICIPIOS_PRINCIPALES:
        d = _haversine_km(lat, lon, mlat, mlon)
        if d <= radio and d < mejor_d:
            mejor_d = d
            mejor_mun = (mslug, mnombre, eslug)

    if mejor_mun:
        mslug, mnombre, eslug = mejor_mun
        return eslug, ESTADO_NOMBRE_MAP[eslug], mslug, mnombre

    mejor_est = ZONAS_PRINCIPALES[0]
    mejor_ed = 1e9
    for slug, nombre, zlat, zlon in ZONAS_PRINCIPALES:
        d = _haversine_km(lat, lon, zlat, zlon)
        if d < mejor_ed:
            mejor_ed = d
            mejor_est = (slug, nombre, zlat, zlon)
    return mejor_est[0], mejor_est[1], "", "Otros municipios"


def _limpiar_nombre_estacion(raw: str) -> str:
    s = " ".join((raw or "").split())
    s = re.sub(
        r"\b(S\.?\s*A\.?\s*P\.?\s*I\.?\s*DE\s*C\.?\s*V\.?|S\.?\s*DE\s*R\.?\s*L\.?\s*DE\s*C\.?\s*V\.?|"
        r"S\.?\s*A\.?\s*DE\s*C\.?\s*V\.?|S\.?\s*A\.?\s*B\.?\s*DE\s*C\.?\s*V\.?|"
        r"S\.?\s*A\.?|S\.?\s*C\.?|DE\s*C\.?\s*V\.?)\b\.?",
        "",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(r"[\s,\-]+$", "", s).strip()
    s = " ".join(s.split())
    return s.title() if s else "Estación de Servicio"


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
        raw_name = (st_el.findtext("name") or "").strip()
        name = _limpiar_nombre_estacion(raw_name)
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
        zslug, znombre, mslug, mnombre = _asignar_ubicacion(lat, lon)
        pr = precios_map[pid]
        estaciones.append({
            "id": pid,
            "cre_id": cre_id,
            "nombre": name,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "zona_slug": zslug,
            "zona_nombre": znombre,
            "mun_slug": mslug,
            "mun_nombre": mnombre,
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
      <a href="{prefix}index.html#municipios">Municipios</a>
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
    ubic_txt = f"{st['mun_nombre']}, {st['zona_nombre']}" if st["mun_slug"] else st["zona_nombre"]
    return f"""<article class="station-card" data-municipio="{html.escape(st['mun_slug'])}" data-regular="{st['regular']:.2f}" data-premium="{st['premium']:.2f}" data-diesel="{st['diesel']:.2f}">
  <div>
    <div class="station-brand">{html.escape(st['nombre'])}</div>
    <div class="station-addr">{html.escape(ubic_txt)} · Permiso CRE: {html.escape(st['cre_id'] or 'N/D')}</div>
    <div class="station-meta">
      <span>Regular: <strong class="mono">{reg_s}</strong></span>
      <span>Premium: <strong class="mono">{prem_s}</strong></span>
      <span>Diésel: <strong class="mono">{dies_s}</strong></span>
    </div>
  </div>
  <div class="price-box">
    <div class="price-val mono">${p:.2f} MXN/L</div>
    <div class="price-fuel-lbl" style="font-size:0.75rem;color:#6B6F77;margin-bottom:4px;">Gasolina Regular</div>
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
    por_mun: dict[str, dict] = {}
    for st in estaciones:
        por_zona[st["zona_slug"]].append(st)
        if st["mun_slug"]:
            if st["mun_slug"] not in por_mun:
                por_mun[st["mun_slug"]] = {
                    "slug": st["mun_slug"],
                    "nombre": st["mun_nombre"],
                    "estado_slug": st["zona_slug"],
                    "estado_nombre": st["zona_nombre"],
                    "estaciones": [],
                }
            por_mun[st["mun_slug"]]["estaciones"].append(st)

    municipios_validos = sorted(
        [v for v in por_mun.values() if len(v["estaciones"]) >= 3],
        key=lambda x: len(x["estaciones"]),
        reverse=True,
    )
    muns_por_estado: dict[str, list[dict]] = {}
    for m in municipios_validos:
        muns_por_estado.setdefault(m["estado_slug"], []).append(m)

    index_js_data = [
        {"n": f"{nombre} (Estado)", "u": f"estado/{slug}/index.html", "c": len(por_zona[slug])}
        for slug, nombre, _, _ in ZONAS_PRINCIPALES
        if por_zona[slug]
    ] + [
        {
            "n": (
                f"{m['nombre']} — Alcaldía (CDMX)"
                if m["estado_slug"] == "cdmx"
                else f"{m['nombre']} — Municipio ({m['estado_nombre']})"
            ),
            "u": f"municipio/{m['slug']}.html",
            "c": len(m["estaciones"]),
        }
        for m in municipios_validos
    ]

    top_nac = sorted([s for s in estaciones if s["regular"] > 0], key=lambda x: x["regular"])[:30]
    cards_html = "\n".join(_render_card(s, medias["regular"]) for s in top_nac)
    zonas_links = "\n".join(
        f'<a class="fuel-btn" href="estado/{slug}/index.html">{html.escape(nombre)} ({len(por_zona[slug])})</a>'
        for slug, nombre, _, _ in ZONAS_PRINCIPALES
        if por_zona[slug]
    )
    mun_links = "\n".join(
        f'<a class="fuel-btn" href="municipio/{m["slug"]}.html">{html.escape(m["nombre"])} · {html.escape(m["estado_nombre"])} ({len(m["estaciones"])})</a>'
        for m in municipios_validos[:45]
    )

    m_cdmx = _calcular_medias(por_zona.get("cdmx", []))
    m_jal = _calcular_medias(por_zona.get("jalisco", []))
    m_nl = _calcular_medias(por_zona.get("nuevo-leon", []))
    m_pue = _calcular_medias(por_zona.get("puebla", []))

    def _p_str(m_dict, key):
        return f"{(m_dict[key] or medias[key]):.2f}"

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
        "Compara precios oficiales de gasolina Regular (Magna), Premium y Diésel en México por estado, municipio y alcaldía con datos abiertos de la CRE.",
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
        <span><strong>{len(estaciones)}</strong> estaciones CRE · <strong>{len(municipios_validos)}</strong> municipios</span>
      </div>
      <h1 class="gr-h1">Ahorra en cada carga, <span class="gr-h1-accent">en tu ruta.</span></h1>
      <p class="gr-sub">Precios públicos oficiales de la Comisión Reguladora de Energía (CRE México) actualizados ({html.escape(fecha_str)}). Compara por estado, alcaldía o municipio.</p>
      <div class="gr-actions">
        <a class="gr-btn-primary" href="#buscador">Buscar gasolinera barata <span>→</span></a>
        <a class="gr-btn-secondary" href="#municipios">Ver municipios y alcaldías</a>
      </div>
    </div>
    <div class="gr-iphone" aria-label="Vista previa móvil del comparador">
      <div class="gr-iphone-screen">
        <div class="gr-status-bar"><span>CRE México</span><span>En vivo</span></div>
        <div class="gr-lens-window">
          <svg class="gr-lens-svg" viewBox="0 0 400 260" aria-hidden="true">
            <rect width="400" height="260" fill="#ECE6DA" />
            <rect x="20" y="20" width="95" height="65" rx="8" fill="#E1D9C8" />
            <rect x="140" y="20" width="110" height="65" rx="8" fill="#D7E4C4" />
            <rect x="275" y="20" width="105" height="65" rx="8" fill="#E1D9C8" />
            <line x1="0" y1="105" x2="400" y2="105" stroke="#FFFFFF" stroke-width="14" />
            <line x1="125" y1="0" x2="125" y2="260" stroke="#FFFFFF" stroke-width="14" />
            <line x1="262" y1="0" x2="262" y2="260" stroke="#FFFFFF" stroke-width="14" />
            <line x1="125" y1="105" x2="262" y2="105" stroke="#F6B51E" stroke-width="4" stroke-dasharray="6 4" />
          </svg>
          <div id="grLensPin" class="gr-lens-pin" data-brand="CDMX" data-regular="{_p_str(m_cdmx, 'regular')}" data-premium="{_p_str(m_cdmx, 'premium')}" data-diesel="{_p_str(m_cdmx, 'diesel')}">CDMX · ${_p_str(m_cdmx, 'regular')} MXN/L</div>
          <button type="button" class="gr-lens-chip active" data-brand="Guadalajara" data-regular="{_p_str(m_jal, 'regular')}" data-premium="{_p_str(m_jal, 'premium')}" data-diesel="{_p_str(m_jal, 'diesel')}" style="left:12%;top:20%;">Guadalajara · ${_p_str(m_jal, 'regular')}</button>
          <button type="button" class="gr-lens-chip" data-brand="Monterrey" data-regular="{_p_str(m_nl, 'regular')}" data-premium="{_p_str(m_nl, 'premium')}" data-diesel="{_p_str(m_nl, 'diesel')}" style="right:10%;top:22%;">Monterrey · ${_p_str(m_nl, 'regular')}</button>
          <button type="button" class="gr-lens-chip" data-brand="Puebla" data-regular="{_p_str(m_pue, 'regular')}" data-premium="{_p_str(m_pue, 'premium')}" data-diesel="{_p_str(m_pue, 'diesel')}" style="left:14%;bottom:18%;">Puebla · ${_p_str(m_pue, 'regular')}</button>
        </div>
        <div class="gr-sheet">
          <div class="gr-fuel-cards">
            <button type="button" class="gr-fuel-card active" data-fuel="regular" style="cursor:pointer;"><div class="fn">Regular</div><div class="fp mono">${medias['regular']:.2f}</div></button>
            <button type="button" class="gr-fuel-card" data-fuel="premium" style="cursor:pointer;"><div class="fn">Premium</div><div class="fp mono">${medias['premium']:.2f}</div></button>
            <button type="button" class="gr-fuel-card" data-fuel="diesel" style="cursor:pointer;"><div class="fn">Diésel</div><div class="fp mono">${medias['diesel']:.2f}</div></button>
          </div>
        </div>
      </div>
    </div>
  </div>
</section>

<main class="wrap">
  <section class="hero" id="buscador">
    <h2>Buscador por estado, municipio o alcaldía</h2>
    <p class="lead">Media nacional Gasolina Regular: <strong class="mono">${medias['regular']:.2f} MXN/L</strong> · Busca Iztapalapa, Zapopan, Monterrey, Ecatepec, Tijuana…</p>
    <div id="media-ref" data-regular="{medias['regular']:.2f}" data-premium="{medias['premium']:.2f}" data-diesel="{medias['diesel']:.2f}"></div>
    <div class="fuel-tabs" role="tablist" aria-label="Seleccionar combustible">
      <button type="button" class="fuel-btn active" data-fuel="regular">Gasolina Regular (Magna)</button>
      <button type="button" class="fuel-btn" data-fuel="premium">Gasolina Premium</button>
      <button type="button" class="fuel-btn" data-fuel="diesel">Diésel</button>
    </div>
    <div class="controls-panel" style="grid-template-columns: 2fr 1fr;">
      <div class="ctrl">
        <label for="search-muni">Buscar estado, municipio o alcaldía</label>
        <div class="search-row">
          <input id="search-muni" type="search" placeholder="Ej: Iztapalapa, Benito Juárez, Zapopan, Monterrey, León, Tijuana...">
          <button type="button" id="btn-near-me" class="btn-near-me" title="Detectar gasolineras más cercanas">📍 Cerca de mí</button>
        </div>
        <div id="near-me-status" class="near-me-status" aria-live="polite" hidden></div>
      </div>
      <div class="ctrl">
        <label for="calc-litros">Tamaño de tanque (litros)</label>
        <input id="calc-litros" type="number" min="10" max="150" value="45">
      </div>
    </div>
    <div id="near-me-results" style="margin-top:14px;"></div>
    <div id="search-results-box" class="search-results"></div>
    <div class="kpi-strip">
      <div class="kpi"><div class="lbl">Media <span id="kpi-fuel-name">Gasolina Regular</span></div><div class="val mono" id="kpi-media-val">${medias['regular']:.2f} MXN/L</div></div>
      <div class="kpi"><div class="lbl">Media Premium</div><div class="val mono">${medias['premium']:.2f} MXN/L</div></div>
      <div class="kpi"><div class="lbl">Municipios y alcaldías</div><div class="val mono">{len(municipios_validos)}</div></div>
      <div class="kpi"><div class="lbl">Estaciones CRE</div><div class="val mono">{len(estaciones)}</div></div>
    </div>
  </section>

  <section id="ranking" style="margin-top:24px;">
    <h2>Ranking nacional · Estaciones más baratas (<span id="ranking-fuel-title">Gasolina Regular</span>)</h2>
    <div class="stations-list">{cards_html}</div>
  </section>

  <section id="estados" style="margin-top:34px;">
    <h2>Estados principales</h2>
    <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:14px;">{zonas_links}</div>
  </section>

  <section id="municipios" style="margin-top:34px;">
    <h2>Municipios y alcaldías principales</h2>
    <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:14px;">{mun_links}</div>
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

    # Páginas por Estado con selector rápido por Municipio/Alcaldía
    for slug, nombre, _, _ in ZONAS_PRINCIPALES:
        ests = por_zona[slug]
        if not ests:
            continue
        zdir = os.path.join(ROOT_DIR, "estado", slug)
        os.makedirs(zdir, exist_ok=True)
        m_z = _calcular_medias(ests)
        top_z = sorted([s for s in ests if s["regular"] > 0], key=lambda x: x["regular"])[:40]
        z_cards = "\n".join(_render_card(s, m_z["regular"] or medias["regular"]) for s in top_z)
        muns_est = sorted(muns_por_estado.get(slug, []), key=lambda x: x["nombre"])
        mun_options = "\n".join(
            f'<option value="{html.escape(m["slug"])}">{html.escape(m["nombre"])} ({len(m["estaciones"])})</option>'
            for m in muns_est
        )
        mun_pages_links = "\n".join(
            f'<a class="fuel-btn" href="../../municipio/{m["slug"]}.html">{html.escape(m["nombre"])} ({len(m["estaciones"])})</a>'
            for m in muns_est
        )
        z_url = f"{BASE_URL}/estado/{slug}/"
        sitemap_urls.append(z_url)
        z_html = f"""{_head_html(
            f"Gasolineras baratas en {nombre} hoy · Precios CRE",
            f"Consulta las estaciones de servicio más económicas en {nombre} y filtra por municipio o alcaldía. Regular ${m_z['regular']:.2f} MXN/L.",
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
  <div class="controls-panel" style="grid-template-columns: 1fr 1fr; margin-bottom: 16px;">
    <div class="ctrl">
      <label for="filter-municipio">Filtrar por Municipio / Alcaldía</label>
      <select id="filter-municipio">
        <option value="">Todos ({len(muns_est)} municipios/alcaldías)</option>
        {mun_options}
      </select>
    </div>
    <div class="ctrl">
      <label for="calc-litros">Tamaño de tanque (litros)</label>
      <input id="calc-litros" type="number" min="10" max="150" value="45">
    </div>
  </div>
  <div class="stations-list">{z_cards}</div>
  {f'<section style="margin-top:28px;"><h2>Municipios y alcaldías en {html.escape(nombre)}</h2><div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:10px;">{mun_pages_links}</div></section>' if mun_pages_links else ''}
  <p style="margin-top:24px;"><a href="../../index.html">← Volver al buscador nacional de México</a></p>
</main>
{_footer_html(fecha_str, prefix="../../")}
</body></html>"""
        with open(os.path.join(zdir, "index.html"), "w", encoding="utf-8") as f:
            f.write(z_html)

    # Páginas estáticas por Municipio / Alcaldía (>= 3 estaciones)
    mun_dir = os.path.join(ROOT_DIR, "municipio")
    os.makedirs(mun_dir, exist_ok=True)
    for m in municipios_validos:
        ests = m["estaciones"]
        m_mun = _calcular_medias(ests)
        top_m = sorted([s for s in ests if s["regular"] > 0], key=lambda x: x["regular"])[:30]
        if not top_m:
            top_m = ests[:30]
        m_cards = "\n".join(_render_card(s, m_mun["regular"] or medias["regular"]) for s in top_m)
        m_url = f"{BASE_URL}/municipio/{m['slug']}.html"
        sitemap_urls.append(m_url)
        m_html = f"""{_head_html(
            f"Gasolineras baratas en {m['nombre']} ({m['estado_nombre']}) · Precios CRE",
            f"Precios vigentes de gasolina Regular, Premium y Diésel en {m['nombre']}, {m['estado_nombre']}. Regular ${m_mun['regular']:.2f} MXN/L.",
            m_url,
            prefix="../",
        )}
<body>
{_nav_html(prefix="../")}
<main class="wrap" style="padding-top:24px;">
  <p><a href="../estado/{m['estado_slug']}/index.html">← {html.escape(m['estado_nombre'])}</a></p>
  <h1>Gasolineras en {html.escape(m['nombre'])} ({html.escape(m['estado_nombre'])})</h1>
  <p class="lead">Estaciones en el municipio/alcaldía: <strong>{len(ests)}</strong> · Media Regular: <strong class="mono">${m_mun['regular']:.2f} MXN/L</strong> · Premium: <strong class="mono">${m_mun['premium']:.2f} MXN/L</strong> · Diésel: <strong class="mono">${m_mun['diesel']:.2f} MXN/L</strong></p>
  <div id="media-ref" data-regular="{m_mun['regular']:.2f}" data-premium="{m_mun['premium']:.2f}" data-diesel="{m_mun['diesel']:.2f}"></div>
  <div class="fuel-tabs">
    <button type="button" class="fuel-btn active" data-fuel="regular">Gasolina Regular</button>
    <button type="button" class="fuel-btn" data-fuel="premium">Gasolina Premium</button>
    <button type="button" class="fuel-btn" data-fuel="diesel">Diésel</button>
  </div>
  <div class="stations-list">{m_cards}</div>
  <p style="margin-top:24px;"><a href="../index.html">← Volver al buscador nacional de México</a></p>
</main>
{_footer_html(fecha_str, prefix="../")}
</body></html>"""
        with open(os.path.join(mun_dir, f"{m['slug']}.html"), "w", encoding="utf-8") as f:
            f.write(m_html)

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

    geo_data = [
        {
            "n": s["nombre"],
            "d": f"{s['mun_nombre']}, {s['zona_nombre']}" if s["mun_slug"] else s["zona_nombre"],
            "cre": s["cre_id"],
            "lat": s["lat"],
            "lng": s["lon"],
            "r": s["regular"],
            "pr": s["premium"],
            "di": s["diesel"],
        }
        for s in estaciones
    ]
    with open(os.path.join(ROOT_DIR, "estaciones_geo.json"), "w", encoding="utf-8") as f:
        json.dump(geo_data, f, ensure_ascii=False, separators=(",", ":"))

    print(
        f"[MX] Generado: {len(ZONAS_PRINCIPALES)} estados, {len(municipios_validos)} municipios/alcaldías, "
        f"{len(sitemap_urls)} URLs en sitemap.xml, {len(geo_data)} en estaciones_geo.json"
    )


if __name__ == "__main__":
    generar_sitio()
