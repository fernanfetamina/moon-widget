#!/usr/bin/env python3
"""
moon_widget.py — Widget de fases lunares para terminal / Conky (Fedora Linux)

Calcula, sin necesidad de internet ni librerías externas:
  - Fase lunar actual
  - Porcentaje de iluminación
  - Signo zodiacal en el que se encuentra la Luna
  - Fecha estimada de la próxima Luna llena

Usa fórmulas astronómicas de baja precisión (Meeus, "Astronomical
Algorithms" - versión abreviada). Precisión típica: iluminación ±5%,
signo zodiacal correcto salvo cuando la Luna está muy cerca de un
cambio de signo (±1 día), fecha de luna llena ±1 día.

Uso:
    python3 moon_widget.py            # imprime la caja
    python3 moon_widget.py --plain    # solo texto, sin bordes (para Conky)
"""
import math
import sys
from datetime import datetime, timezone, timedelta

SIGNOS = ["Aries", "Tauro", "Géminis", "Cáncer", "Leo", "Virgo",
          "Libra", "Escorpio", "Sagitario", "Capricornio", "Acuario", "Piscis"]
SIMBOLOS_SIGNO = ["♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓"]

SYNODIC_MONTH = 29.53058867  # días


def _julian_day(d):
    y, m = d.year, d.month
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    day = d.day + (d.hour + d.minute / 60 + d.second / 3600) / 24
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + day + b - 1524.5


def _norm(deg):
    return deg % 360


def _moon_lon(dt):
    """Longitud eclíptica aproximada de la Luna en la fecha dada."""
    jd = _julian_day(dt)
    d = jd - 2451545.0
    l_moon = _norm(218.316 + 13.176396 * d)
    m_moon = _norm(134.963 + 13.064993 * d)
    return _norm(l_moon + 6.289 * math.sin(math.radians(m_moon)))


def _signo_de(lon):
    idx = int(lon // 30) % 12
    return SIGNOS[idx], SIMBOLOS_SIGNO[idx]


def calcular(dt=None):
    if dt is None:
        dt = datetime.now(timezone.utc)

    jd = _julian_day(dt)
    d = jd - 2451545.0  # días desde J2000.0

    # Posición aproximada de la Luna
    moon_lon = _moon_lon(dt)

    # Posición aproximada del Sol
    m_sun = _norm(357.529 + 0.98560028 * d)
    sun_lon = _norm(280.459 + 0.98564736 * d
                     + 1.915 * math.sin(math.radians(m_sun))
                     + 0.020 * math.sin(math.radians(2 * m_sun)))

    elong = _norm(moon_lon - sun_lon)
    iluminacion = (1 - math.cos(math.radians(elong))) / 2 * 100

    if elong < 1 or elong > 359:
        fase = "Luna nueva"
    elif elong < 89:
        fase = "Luna creciente"
    elif elong < 91:
        fase = "Cuarto creciente"
    elif elong < 179:
        fase = "Gibosa creciente"
    elif elong < 181:
        fase = "Luna llena"
    elif elong < 269:
        fase = "Gibosa menguante"
    elif elong < 271:
        fase = "Cuarto menguante"
    else:
        fase = "Luna menguante"

    signo, simbolo_signo = _signo_de(moon_lon)
    grado_signo = moon_lon % 30

    dias_a_llena = ((180 - elong) % 360) * SYNODIC_MONTH / 360
    proxima_llena = dt + timedelta(days=dias_a_llena)
    moon_lon_llena = _moon_lon(proxima_llena)
    signo_llena, simbolo_signo_llena = _signo_de(moon_lon_llena)
    grado_llena = moon_lon_llena % 30

    return {
        "fase": fase,
        "iluminacion": iluminacion,
        "signo": signo,
        "simbolo_signo": simbolo_signo,
        "grado_signo": grado_signo,
        "proxima_llena": proxima_llena,
        "signo_llena": signo_llena,
        "simbolo_signo_llena": simbolo_signo_llena,
        "grado_llena": grado_llena,
    }


def simbolo_fase(fase):
    # Símbolos monocromos (bloque "Geometric Shapes") en vez de emoji a color:
    # se ven bien en Conky/Xft, que no siempre renderiza emoji correctamente.
    return {
        "Luna nueva": "○",
        "Luna creciente": "◔",
        "Cuarto creciente": "◑",
        "Gibosa creciente": "◕",
        "Luna llena": "●",
        "Gibosa menguante": "◕",
        "Cuarto menguante": "◑",
        "Luna menguante": "◔",
    }.get(fase, "☾")


def _elong_actual(dt=None):
    """Recalcula la elongación (0-360°) para poder renderizar el ícono."""
    if dt is None:
        dt = datetime.now(timezone.utc)
    jd = _julian_day(dt)
    d = jd - 2451545.0
    moon_lon = _moon_lon(dt)
    m_sun = _norm(357.529 + 0.98560028 * d)
    sun_lon = _norm(280.459 + 0.98564736 * d
                     + 1.915 * math.sin(math.radians(m_sun))
                     + 0.020 * math.sin(math.radians(2 * m_sun)))
    return _norm(moon_lon - sun_lon)


def generar_icono(path, size=140):
    """
    Genera un PNG circular mostrando la forma real de luz/sombra de la
    Luna en este momento (no un símbolo genérico). Usa un modelo simple
    de iluminación: para cada punto visible de la esfera lunar (x,y,z
    con z = "hacia el observador"), compara su normal contra la
    dirección del Sol (definida por la elongación) para decidir si esa
    porción está iluminada. Es el mismo enfoque que usan los íconos de
    fase de macOS / apps de clima.
    """
    import numpy as np
    from PIL import Image, ImageDraw

    elong = _elong_actual()
    SS = 4  # supersampling para bordes antialiased
    S = size * SS
    R = S // 2 - 2 * SS
    cx = cy = S / 2

    yy, xx = np.mgrid[0:S, 0:S].astype(float)
    nx = (xx - cx) / R
    ny = (yy - cy) / R
    r2 = nx ** 2 + ny ** 2
    disc = r2 <= 1.0
    nz = np.sqrt(np.clip(1 - r2, 0, None))

    i_rad = math.radians(elong)
    sun_x, sun_z = math.sin(i_rad), -math.cos(i_rad)
    lit = (nx * sun_x + nz * sun_z) > 0

    dark = np.array([30, 32, 44])        # cara oscura (azulado apagado)
    light = np.array([223, 219, 199])    # cara iluminada (cálido, tipo luna real)

    rgba = np.zeros((S, S, 4), dtype=np.uint8)
    rgba[..., :3] = dark
    rgba[lit & disc, :3] = light
    rgba[..., 3] = np.where(disc, 255, 0)

    im = Image.fromarray(rgba, "RGBA").convert("RGBA")

    # Textura sutil (algunas manchas tenues, tipo "mares" lunares) para
    # que no se vea un círculo perfectamente plano.
    draw = ImageDraw.Draw(im)
    manchas = [
        (0.32, 0.30, 0.11), (0.55, 0.25, 0.07), (0.40, 0.55, 0.14),
        (0.62, 0.60, 0.09), (0.25, 0.62, 0.08), (0.50, 0.42, 0.06),
    ]
    for mx, my, mr in manchas:
        px, py, pr = cx + (mx - 0.5) * 2 * R, cy + (my - 0.5) * 2 * R, mr * R
        overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        odraw.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(0, 0, 0, 22))
        im = Image.alpha_composite(im, overlay)

    im = im.resize((size, size), Image.LANCZOS)
    im.save(path)


MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
          "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def formatear_fecha(dt):
    return f"{dt.day} de {MESES[dt.month - 1]}"


def render_caja(info):
    simbolo = simbolo_fase(info["fase"])
    lineas = [
        f"{simbolo}",
        f"Estado de la luna: {info['fase']}",
        "",
        f"Iluminación: {info['iluminacion']:.0f}%",
        "",
        f"Signo actual: {info['simbolo_signo']} {info['signo']} {info['grado_signo']:.0f}°",
        "",
        f"Próxima llena: {formatear_fecha(info['proxima_llena'])}",
        f"en {info['simbolo_signo_llena']} {info['signo_llena']} {info['grado_llena']:.0f}°",
    ]
    ancho = max(len(l) for l in lineas) + 2
    top = "╭" + "─" * ancho + "╮"
    bottom = "╰" + "─" * ancho + "╯"
    cuerpo = []
    for l in lineas:
        relleno = ancho - len(l)
        izq = relleno // 2
        der = relleno - izq
        cuerpo.append("│" + " " * izq + l + " " * der + "│")
    return "\n".join([top] + cuerpo + [bottom])


def render_plano(info):
    simbolo = simbolo_fase(info["fase"])
    return (
        f"{simbolo} {info['fase']} | "
        f"{info['iluminacion']:.0f}% | "
        f"{info['simbolo_signo']} {info['signo']} | "
        f"Llena: {formatear_fecha(info['proxima_llena'])}"
    )


def render_conky(info):
    # Sin bordes ni centrado manual: alineado a la izquierda y sin el
    # símbolo astrológico del signo (♈ etc.), porque muchas fuentes
    # monoespaciadas no lo incluyen y Conky no hace fallback de fuente
    # como sí hace una terminal. El "cuadro" lo dibuja Conky con su
    # propio fondo (own_window_colour / border_inner_margin), no texto.
    simbolo = simbolo_fase(info["fase"])
    lineas = [
        f"{simbolo}  {info['fase']}",
        "",
        f"Iluminación:  {info['iluminacion']:.0f}%",
        "",
        f"Signo actual: {info['signo']} {info['grado_signo']:.0f}°",
        "",
        f"Próxima llena: {formatear_fecha(info['proxima_llena'])} en {info['signo_llena']} {info['grado_llena']:.0f}°",
    ]
    return "\n".join(lineas)


if __name__ == "__main__":
    if "--icono" in sys.argv:
        idx = sys.argv.index("--icono")
        ruta = sys.argv[idx + 1]
        tam = int(sys.argv[idx + 2]) if len(sys.argv) > idx + 2 and sys.argv[idx + 2].isdigit() else 140
        generar_icono(ruta, tam)
        sys.exit(0)

    info = calcular()
    if "--field" in sys.argv:
        idx = sys.argv.index("--field")
        campo = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else ""
        valores = {
            "fase": info["fase"],
            "iluminacion": f"{info['iluminacion']:.0f}%",
            "signo": info["signo"],
            "simbolo_signo": info["simbolo_signo"],
            "grado_signo": f"{info['grado_signo']:.0f}°",
            "simbolo_fase": simbolo_fase(info["fase"]),
            "proxima_llena": formatear_fecha(info["proxima_llena"]),
            "signo_llena": info["signo_llena"],
            "simbolo_signo_llena": info["simbolo_signo_llena"],
            "grado_llena": f"{info['grado_llena']:.0f}°",
        }
        print(valores.get(campo, ""))
    elif "--plain" in sys.argv:
        print(render_plano(info))
    elif "--conky" in sys.argv:
        print(render_conky(info))
    else:
        print(render_caja(info))
