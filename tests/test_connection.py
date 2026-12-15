"""Pruebas de pyDrillDown/connection.py (BD sqlite3 en memoria de ejemplo)."""
import sqlite3

import pytest

from pyDrillDown import connection


@pytest.fixture
def db():
    conn = connection.create_connection()
    yield conn
    conn.close()


def _tablas(db):
    filas = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    return {f[0] for f in filas}


def test_devuelve_conexion_sqlite3(db):
    assert isinstance(db, sqlite3.Connection)


def test_crea_las_tres_tablas(db):
    assert {"person", "items", "images"} <= _tablas(db)


@pytest.mark.parametrize(
    "tabla, esperado", [("person", 10), ("items", 9), ("images", 5)]
)
def test_cantidad_de_filas_precargadas(db, tabla, esperado):
    (n,) = db.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()
    assert n == esperado


def test_item_cero_es_el_default_de_qt(db):
    fila = db.execute("SELECT imagefile, itemtype FROM items WHERE id = 0").fetchone()
    assert fila == (0, "Qt-def")


def test_imagen_cero_es_el_logo_por_defecto(db):
    (archivo,) = db.execute("SELECT fileName FROM images WHERE itemid = 0").fetchone()
    assert archivo == "qt-logo.png"


def test_todo_item_tiene_imagen_asociada(db):
    """El JOIN que usan GView.add_DefaultItems/addGItem no debe perder items."""
    n = db.execute(
        "SELECT COUNT(*) FROM items JOIN images ON images.itemid = items.imagefile"
    ).fetchone()[0]
    assert n == 9


def test_las_imagenes_son_las_que_usa_la_vista(db):
    archivos = {r[0] for r in db.execute("SELECT fileName FROM images")}
    assert archivos == {"qt-logo.png", "qt-quick.png", "qt-creator.png", "qt-project.png"}


def test_cada_llamada_crea_una_bd_independiente():
    a = connection.create_connection()
    b = connection.create_connection()
    try:
        a.execute("DELETE FROM person")
        (n_b,) = b.execute("SELECT COUNT(*) FROM person").fetchone()
        assert n_b == 10
    finally:
        a.close()
        b.close()


def test_error_de_sqlite_muestra_mensaje_y_devuelve_none(monkeypatch, modal_guard):
    def _falla(*a, **k):
        raise sqlite3.Error("disco lleno")

    monkeypatch.setattr(connection.sqlite3, "connect", _falla)

    assert connection.create_connection() is None

    assert [n for n, _ in modal_guard] == ["critical"]
    # QMessageBox.critical(parent, titulo, mensaje)
    _, args = modal_guard[0]
    assert "Cannot open database" in args[1]
    assert "disco lleno" in args[2]
