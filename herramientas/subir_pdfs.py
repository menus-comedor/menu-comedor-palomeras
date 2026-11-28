"""Descarga los PDF del colegio desde este ordenador y los sube a la carpeta pdf/ del repositorio.

Hace falta porque la web del colegio frena las descargas automáticas que llegan desde los
servidores de GitHub ("One moment, please... your request is being verified"), pero no las
que llegan desde una conexión de casa. Cuando los PDF cambian, el workflow "Actualizar menú"
los lee, publica la web y los calendarios y avisa por Telegram.

Lo lanza el Mac a diario (ver herramientas/instalar-mac.sh), pero solo descarga en los días
en que el colegio suele cambiar el menú: del 27 al 7 de cada mes, y los lunes por si corrigen
algo. Con --siempre descarga cualquier día.

Solo usa la biblioteca estándar: funciona con el python3 que trae macOS.

    python3 herramientas/subir_pdfs.py [--siempre] [--sin-subir]
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from comedor.descarga import descargar  # noqa: E402
from comedor.menus import MENUS, url_pdf  # noqa: E402

CARPETA = RAIZ / "pdf"


def toca_hoy(hoy: date) -> bool:
    return hoy.day >= 27 or hoy.day <= 7 or hoy.weekday() == 0


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(RAIZ), *args], check=True,
                          capture_output=True, text=True).stdout


def avisar_en_el_mac(texto: str) -> None:
    """Notificación de macOS (si no estamos en un Mac, no pasa nada)."""
    guion = f'display notification "{texto}" with title "Menú del comedor"'
    subprocess.run(["osascript", "-e", guion], capture_output=True)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--siempre", action="store_true", help="descargar aunque no sea cambio de mes")
    p.add_argument("--sin-subir", action="store_true", help="descargar, pero no hacer commit ni push")
    args = p.parse_args()

    hoy = date.today()
    if not args.siempre and not toca_hoy(hoy):
        print(f"{hoy}: no es cambio de mes ni lunes, no hago nada.")
        return 0

    if not args.sin_subir:
        git("pull", "--quiet", "--rebase")

    CARPETA.mkdir(exist_ok=True)
    fallos = []
    for _clave, nombre, fichero in MENUS:
        try:
            descargar(url_pdf(fichero), CARPETA / fichero, espera=60)
        except RuntimeError as e:
            print(f"  {nombre}: ERROR {e}")
            fallos.append(nombre)

    git("add", "pdf/")
    cambiados = [Path(f).name for f in git("diff", "--cached", "--name-only", "pdf/").split()]
    if not cambiados:
        print(f"{hoy}: los PDF no han cambiado.")
    elif args.sin_subir:
        print(f"{hoy}: han cambiado {', '.join(cambiados)} (no los subo: --sin-subir).")
    else:
        git("commit", "--quiet", "-m", f"PDF del colegio {hoy}\n\nCambian: {', '.join(cambiados)}")
        git("push", "--quiet")
        print(f"{hoy}: subidos {', '.join(cambiados)}.")
        avisar_en_el_mac(f"Subidos {len(cambiados)} PDF nuevos del colegio.")

    if fallos:
        avisar_en_el_mac(f"No se han podido descargar {len(fallos)} PDF del colegio. Mira el registro.")
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as e:
        print(f"ERROR en git {' '.join(e.cmd[3:])}: {e.stderr.strip()}")
        avisar_en_el_mac("No se han podido subir los PDF del colegio. Mira el registro.")
        sys.exit(1)
