"""Descarga de los PDF del colegio. Solo usa la biblioteca estándar de Python,
para que pueda ejecutarse con el Python que trae el Mac (herramientas/subir_pdfs.py).
"""

from __future__ import annotations

import re
import time
import urllib.error
import urllib.request
from pathlib import Path


def _resumen_pagina(contenido: bytes, limite: int = 300) -> str:
    """Título y comienzo del texto de una página web, para saber qué ha devuelto el colegio."""
    html = contenido[:20000].decode("utf-8", errors="replace")
    titulo = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    texto = re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.I | re.S)
    texto = " ".join(re.sub(r"<[^>]+>", " ", texto).split())
    partes = []
    if titulo:
        partes.append(f"título «{' '.join(titulo.group(1).split())}»")
    if texto:
        partes.append(f"texto «{texto[:limite]}{'…' if len(texto) > limite else ''}»")
    return "; ".join(partes) or f"empieza por {contenido[:80]!r}"


def descargar(url: str, destino: Path, intentos: int = 3, espera: int = 30) -> None:
    """Descarga un PDF. Si la web del colegio falla o no devuelve un PDF, reintenta.

    Si al final no lo consigue, el error incluye qué ha devuelto la web (código HTTP,
    dirección final, título y comienzo de la página), para poder saber qué pasaba.
    """
    peticion = urllib.request.Request(url, headers={"User-Agent": "menu-comedor (GitHub Actions)"})
    for intento in range(1, intentos + 1):
        detalle = ""
        try:
            with urllib.request.urlopen(peticion, timeout=60) as r:
                contenido = r.read()
                codigo, tipo, final = r.status, r.headers.get("Content-Type", "?"), r.geturl()
            if contenido.startswith(b"%PDF"):
                destino.write_bytes(contenido)
                return
            problema = f"no ha devuelto un PDF (HTTP {codigo}, {tipo})"
            if final != url:
                problema += f", redirige a {final}"
            detalle = _resumen_pagina(contenido)
        except urllib.error.HTTPError as e:
            problema = f"ha respondido con un error HTTP {e.code} ({e.reason})"
            try:
                detalle = _resumen_pagina(e.read())
            except OSError:
                pass
        except OSError as e:
            problema = f"error de conexión: {e}"
        if intento < intentos:
            print(f"    intento {intento}: la web del colegio {problema}; reintento en {espera} s")
            time.sleep(espera)
    mensaje = f"la web del colegio {problema} tras {intentos} intentos (¿está caída?)"
    if detalle:
        mensaje += f"\n      Lo que ha devuelto: {detalle}"
    raise RuntimeError(mensaje)
