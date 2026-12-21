"""Generador puro de subtítulos karaoke (ASS v4.00+, LRC, SRT) y alineación manual (RF-30–RF-35)."""

from __future__ import annotations

import re

from tiluchi.estudio_karaoke.domain.entidades import (
    EstiloKaraoke,
    PalabraSincronizada,
    SegmentoLetra,
)

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")


def hex_a_color_ass(color_hex: str) -> str:
    """Convierte #RRGGBB a formato ASS &H00BBGGRR."""
    m = _HEX_RE.match(color_hex.strip())
    if not m:
        return "&H00FFFFFF"
    hex6 = m.group(1).upper()
    rr, gg, bb = hex6[0:2], hex6[2:4], hex6[4:6]
    return f"&H00{bb}{gg}{rr}"


def _formato_tiempo_ass(segundos: float) -> str:
    total_cs = max(0, int(round(segundos * 100)))
    h = total_cs // 360000
    m = (total_cs % 360000) // 6000
    s = (total_cs % 6000) // 100
    cs = total_cs % 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _formato_tiempo_lrc(segundos: float) -> str:
    total_cs = max(0, int(round(segundos * 100)))
    m = total_cs // 6000
    s = (total_cs % 6000) // 100
    cs = total_cs % 100
    return f"[{m:02d}:{s:02d}.{cs:02d}]"


def _formato_tiempo_srt(segundos: float) -> str:
    total_ms = max(0, int(round(segundos * 1000)))
    h = total_ms // 3600000
    m = (total_ms % 3600000) // 60000
    s = (total_ms % 60000) // 1000
    ms = total_ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _escapar_ass(texto: str) -> str:
    return texto.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", " ")


def _construir_palabras_uniformes(
    texto: str, inicio: float, fin: float
) -> list[PalabraSincronizada]:
    tokens = [t for t in texto.split() if t]
    if not tokens:
        return []
    duracion = max(0.2, fin - inicio)
    pesos = [max(1, len(t)) for t in tokens]
    suma = float(sum(pesos))
    cursor = inicio
    palabras: list[PalabraSincronizada] = []
    for tok, peso in zip(tokens, pesos, strict=True):
        tramo = duracion * (peso / suma)
        palabras.append(PalabraSincronizada(texto=tok, inicio=cursor, fin=cursor + tramo))
        cursor += tramo
    return palabras


def alinear_letra_manual(
    letra_manual: str, segmentos_base: list[SegmentoLetra], duracion_total: float | None = None
) -> list[SegmentoLetra]:
    """RF-30: distribuye líneas pegadas por el usuario sobre los tiempos detectados del audio."""
    lineas = [ln.strip() for ln in letra_manual.splitlines() if ln.strip()]
    if not lineas:
        return segmentos_base

    if segmentos_base:
        inicio_global = min(s.inicio for s in segmentos_base)
        fin_global = max(s.fin for s in segmentos_base)
    else:
        inicio_global = 1.0
        fin_global = max(10.0, duracion_total or (len(lineas) * 3.5))

    if len(lineas) == len(segmentos_base):
        resultado: list[SegmentoLetra] = []
        for linea, seg in zip(lineas, segmentos_base, strict=True):
            resultado.append(
                SegmentoLetra(
                    inicio=seg.inicio,
                    fin=seg.fin,
                    texto=linea,
                    palabras=_construir_palabras_uniformes(linea, seg.inicio, seg.fin),
                    traduccion=seg.traduccion,
                )
            )
        return resultado

    rango = max(1.0, fin_global - inicio_global)
    pesos = [max(1, len(ln)) for ln in lineas]
    total_pesos = float(sum(pesos))
    cursor = inicio_global
    alineados: list[SegmentoLetra] = []
    for linea, peso in zip(lineas, pesos, strict=True):
        tramo = max(0.6, rango * (peso / total_pesos))
        fin_linea = min(fin_global + 1.0, cursor + tramo)
        alineados.append(
            SegmentoLetra(
                inicio=round(cursor, 3),
                fin=round(fin_linea, 3),
                texto=linea,
                palabras=_construir_palabras_uniformes(linea, cursor, fin_linea),
            )
        )
        cursor = fin_linea
    return alineados


def combinar_traducciones(
    segmentos: list[SegmentoLetra], segmentos_traducidos: list[SegmentoLetra]
) -> list[SegmentoLetra]:
    """Asocia cada segmento original con su traducción temporalmente más cercana (RF-35)."""
    if not segmentos_traducidos:
        return segmentos
    combinados: list[SegmentoLetra] = []
    for idx, seg in enumerate(segmentos):
        trad = seg.traduccion
        if not trad:
            if idx < len(segmentos_traducidos):
                trad = segmentos_traducidos[idx].texto
            else:
                mejor = min(
                    segmentos_traducidos,
                    key=lambda t: abs(t.inicio - seg.inicio),
                )
                trad = mejor.texto
        combinados.append(
            SegmentoLetra(
                inicio=seg.inicio,
                fin=seg.fin,
                texto=seg.texto,
                palabras=seg.palabras,
                traduccion=trad,
            )
        )
    return combinados


def generar_ass(
    segmentos: list[SegmentoLetra],
    estilo: EstiloKaraoke | None = None,
) -> str:
    """Genera script ASS v4.00+ con resaltado karaoke \\kf, cuenta regresiva y traducción."""
    cfg = estilo or EstiloKaraoke()
    alineacion = {"inferior": 2, "centro": 5, "superior": 8}[cfg.posicion]
    primario = hex_a_color_ass(cfg.color_primario)
    secundario = hex_a_color_ass(cfg.color_secundario)
    contorno = hex_a_color_ass(cfg.color_contorno)

    cabecera = [
        "[Script Info]",
        "Title: TiluchiRecords Karaoke",
        "ScriptType: v4.00+",
        "PlayResX: 1280",
        "PlayResY: 720",
        "WrapStyle: 0",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Karaoke,{cfg.fuente},{cfg.tamano_fuente},{primario},{secundario},{contorno},"
        f"&H80000000,-1,0,0,0,100,100,0,0,1,3,1,{alineacion},60,60,55,1",
        f"Style: Traduccion,{cfg.fuente},{max(18, int(cfg.tamano_fuente * 0.68))},"
        f"&H00E2E8F0,&H00CBD5E1,{contorno},&H80000000,0,-1,0,0,100,100,0,0,1,2,1,"
        f"{alineacion},60,60,18,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    eventos: list[str] = []

    if cfg.cuenta_regresiva and segmentos:
        primer_inicio = segmentos[0].inicio
        if primer_inicio >= 1.5:
            pasos = min(3, int(primer_inicio))
            for n in range(pasos, 0, -1):
                t_ini = max(0.0, primer_inicio - n)
                t_fin = primer_inicio - n + 0.95
                eventos.append(
                    f"Dialogue: 1,{_formato_tiempo_ass(t_ini)},{_formato_tiempo_ass(t_fin)},"
                    f"Karaoke,,0,0,0,,{n}..."
                )

    for seg in segmentos:
        t_ini = _formato_tiempo_ass(seg.inicio)
        t_fin = _formato_tiempo_ass(seg.fin)
        if cfg.resaltado_por_palabra:
            palabras = seg.palabras or _construir_palabras_uniformes(seg.texto, seg.inicio, seg.fin)
            partes = []
            for p in palabras:
                cs = max(5, int(round((p.fin - p.inicio) * 100)))
                partes.append(f"{{\\kf{cs}}}{_escapar_ass(p.texto)}")
            linea = " ".join(partes) if partes else _escapar_ass(seg.texto)
        else:
            linea = _escapar_ass(seg.texto)

        eventos.append(f"Dialogue: 0,{t_ini},{t_fin},Karaoke,,0,0,0,,{linea}")

        if cfg.mostrar_traduccion and seg.traduccion:
            eventos.append(
                f"Dialogue: 0,{t_ini},{t_fin},Traduccion,,0,0,0,,{_escapar_ass(seg.traduccion)}"
            )

    return "\n".join(cabecera + eventos) + "\n"


def generar_lrc(segmentos: list[SegmentoLetra]) -> str:
    """Exporta letra sincronizada en formato estándar .lrc (RF-34)."""
    lineas = ["[ar:TiluchiRecords]", "[by:TiluchiRecords Studio]"]
    for seg in segmentos:
        lineas.append(f"{_formato_tiempo_lrc(seg.inicio)}{seg.texto}")
    return "\n".join(lineas) + "\n"


def generar_srt(segmentos: list[SegmentoLetra], incluir_traduccion: bool = True) -> str:
    """Exporta letra sincronizada en formato estándar .srt (RF-34 + RF-35)."""
    bloques: list[str] = []
    for idx, seg in enumerate(segmentos, start=1):
        cuerpo = seg.texto
        if incluir_traduccion and seg.traduccion:
            cuerpo = f"{seg.texto}\n{seg.traduccion}"
        bloques.append(
            f"{idx}\n{_formato_tiempo_srt(seg.inicio)} --> {_formato_tiempo_srt(seg.fin)}\n{cuerpo}"
        )
    return "\n\n".join(bloques) + ("\n" if bloques else "")
