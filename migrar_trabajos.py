"""
Migra la columna 'Trabajos' de la tabla 'Reserv_Clientes' (SQLite).

Uso:
    python migrar_trabajos.py                     # simulación sobre data.db (no escribe)
    python migrar_trabajos.py --aplicar           # crea un respaldo y aplica los cambios
    python migrar_trabajos.py ruta/data.db --aplicar
"""
import argparse
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

# nombre viejo (en minúsculas, con espacios) -> nombre nuevo
RENOMBRES = {
    "pintura": "TINTURA",
    "afeitado": "BARBA",
    "corte de pelo": "CORTE",
}

# Separación exacta que usa reserv_ui.py entre el nombre y el precio
ESPACIOS = {
    "DEGRADE": " " * 38,
    "TINTURA": " " * 40,
    "BARBA": " " * 43,
    "CORTE": " " * 44,
}

# "NOMBRE   $123" o "NOMBRE___$123"
PATRON = re.compile(r"^\s*(?P<nombre>.*?)[\s_]*\$(?P<precio>\d+)\s*$")


def migrar_trabajos(texto):
    """Devuelve (texto_nuevo, lista_de_avisos)."""
    resultado, avisos, vistos = [], [], set()

    for trabajo in (texto or "").split("|"):
        if not trabajo.strip():
            continue

        m = PATRON.match(trabajo)
        if not m:
            avisos.append(f"sin precio, se conserva: {trabajo!r}")
            resultado.append(trabajo)
            continue

        clave = " ".join(re.split(r"[\s_]+", m["nombre"])).strip().lower()
        precio = int(m["precio"])

        if clave == "nuevo elemento" and precio == 0:
            continue  # se elimina

        if clave in RENOMBRES:
            nombre = RENOMBRES[clave]
            trabajo = f"{nombre}{ESPACIOS[nombre]}${m['precio']}"
        else:
            nombre = clave.upper()
            if nombre not in ESPACIOS:
                avisos.append(f"trabajo desconocido, se conserva: {trabajo!r}")

        if nombre in vistos:
            avisos.append(f"{nombre} quedó repetido, revisar")
        vistos.add(nombre)
        resultado.append(trabajo)

    return "|".join(resultado), avisos


def respaldar(con, ruta):
    marca = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    destino = ruta.with_name(f"{ruta.stem}_respaldo_{marca}{ruta.suffix}")
    copia = sqlite3.connect(destino)
    try:
        con.backup(copia)
    finally:
        copia.close()
    return destino


def main():
    parser = argparse.ArgumentParser(description="Migra Reserv_Clientes.Trabajos")
    parser.add_argument("base", nargs="?", default="data.db")
    parser.add_argument("--aplicar", action="store_true", help="guarda los cambios")
    args = parser.parse_args()

    ruta = Path(args.base)
    if not ruta.is_file():
        sys.exit(f"No existe la base de datos: {ruta.resolve()}")

    con = sqlite3.connect(ruta)
    try:
        cambios = []
        for id_, texto in con.execute("SELECT id, Trabajos FROM Reserv_Clientes ORDER BY id"):
            nuevo, avisos = migrar_trabajos(texto)
            for aviso in avisos:
                print(f"[AVISO] id {id_}: {aviso}")
            if nuevo != texto:
                cambios.append((nuevo, id_))
                print(f"id {id_}:\n  antes:   {texto!r}\n  después: {nuevo!r}")

        print(f"\nRegistros a modificar: {len(cambios)}")
        if not cambios:
            return
        if not args.aplicar:
            print("Simulación: no se escribió nada. Use --aplicar para guardar.")
            return

        print(f"Respaldo creado: {respaldar(con, ruta)}")
        with con:  # transacción: se aplica todo o nada
            con.executemany("UPDATE Reserv_Clientes SET Trabajos = ? WHERE id = ?", cambios)
        print("Migración completada.")
    finally:
        con.close()


if __name__ == "__main__":
    main()
