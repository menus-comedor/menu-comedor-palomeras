"""Pruebas de la descarga (sin conexión)."""

import importlib.util
from datetime import date
from pathlib import Path

from comedor.descarga import _resumen_pagina

_ruta = Path(__file__).parent.parent / "herramientas" / "subir_pdfs.py"
_spec = importlib.util.spec_from_file_location("subir_pdfs", _ruta)
subir_pdfs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(subir_pdfs)


def test_resumen_de_la_pagina_de_verificacion():
    html = (b"<!DOCTYPE html>\n<html><head><title>One moment, please...</title>"
            b"<style>.x{}</style><script>var a=1;</script></head>"
            b"<body><p>Please wait while your request is being verified...</p></body></html>")
    resumen = _resumen_pagina(html)
    assert "título «One moment, please...»" in resumen
    assert "being verified" in resumen
    assert "var a" not in resumen


def test_dias_en_que_se_descarga():
    assert subir_pdfs.toca_hoy(date(2026, 11, 27))  # viernes, cambio de mes
    assert subir_pdfs.toca_hoy(date(2026, 12, 7))
    assert subir_pdfs.toca_hoy(date(2026, 12, 14))  # lunes
    assert not subir_pdfs.toca_hoy(date(2026, 12, 15))  # martes a mitad de mes
