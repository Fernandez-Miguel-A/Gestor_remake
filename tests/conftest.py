"""Fixtures compartidas para toda la suite.

Estructura esperada del proyecto (la deducida de tus imports)::

    <raiz>/
        Main_Reserv.py  Run_reserv.py  Run_buscar.py
        (Gui_ui.py  reserv_ui.py  buscar_ui.py)   <- UIs de Designer
        pyDrillDown/
            connection.py
            libs/
                grapichsitem.py
                view.py
        tests/            <- esta carpeta

Ejecutar desde <raiz>::

    pip install pytest PySide6
    python -m pytest tests -v
"""
import importlib
import os
import sys
import types
from pathlib import Path

# Debe definirse ANTES de crear la QApplication: permite correr sin pantalla (CI).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT), str(Path(__file__).resolve().parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pytest  # noqa: E402
from PySide6.QtGui import QColor, QImage  # noqa: E402
from PySide6.QtSql import QSqlDatabase, QSqlQuery  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox  # noqa: E402

import ui_stubs  # noqa: E402


def _install_ui_stubs_if_missing() -> None:
    """Registra los stubs solo si las UIs reales de Designer no se pueden importar."""
    for modname, clsname in (
        ("Gui_ui", "Ui_Form"),
        ("reserv_ui", "Ui_Dialog"),
        ("buscar_ui", "Ui_Buscar_widget"),
    ):
        try:
            importlib.import_module(modname)
        except ImportError:
            module = types.ModuleType(modname)
            setattr(module, clsname, getattr(ui_stubs, clsname))
            sys.modules[modname] = module


_install_ui_stubs_if_missing()


# --------------------------------------------------------------------------- #
# Qt base
# --------------------------------------------------------------------------- #
@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture(autouse=True)
def _qt_app_always(qapp):
    """Toda prueba corre con una QApplication viva (los widgets la necesitan)."""
    return qapp


@pytest.fixture(autouse=True)
def modal_guard(monkeypatch):
    """Evita que una prueba se cuelgue esperando un dialogo modal.

    * ``QMessageBox.information/warning/critical/question`` quedan registrados
      en la lista devuelta y responden ``Ok`` (Yes en ``question``).
    * ``QDialog.exec`` lanza un error: cada prueba que abra un dialogo debe
      mockear ``exec`` explicitamente.
    """
    llamadas: list[tuple[str, tuple]] = []

    def _make(nombre, retorno):
        def _fake(*args, **kwargs):
            llamadas.append((nombre, args))
            return retorno

        return _fake

    Std = QMessageBox.StandardButton
    monkeypatch.setattr(QMessageBox, "information", _make("information", Std.Ok))
    monkeypatch.setattr(QMessageBox, "warning", _make("warning", Std.Ok))
    monkeypatch.setattr(QMessageBox, "critical", _make("critical", Std.Ok))
    monkeypatch.setattr(QMessageBox, "question", _make("question", Std.Yes))

    def _exec_bloqueante(self, *a, **k):
        raise AssertionError(
            f"{type(self).__name__}.exec() llamado sin mockear: bloquearia la prueba"
        )

    monkeypatch.setattr(QDialog, "exec", _exec_bloqueante)
    return llamadas


# --------------------------------------------------------------------------- #
# Base de datos Qt (conexion por defecto, usada por QSqlQuery() sin argumentos)
# --------------------------------------------------------------------------- #
SCHEMA = [
    "create table if not exists Clientes (Cod_clie INTEGER primary key "
    "autoincrement not null, nombre TEXT not null, fecha TEXT not null)",
    "create table if not exists Reserv_Clientes (id integer primary key "
    "autoincrement not null, NOMBRE text not null, Cod_clie integer, "
    "fecha text not null, Trabajos text not null, precio text not null, "
    "Observaciones text not null)",
    "create table if not exists Reserv_data (id integer primary key "
    "autoincrement not null, Cod_clie integer, fecha text not null, "
    "path text not null)",
    "create table if not exists productos (id integer primary key "
    "autoincrement not null, CODIGO text not null, NOMBRE text not null, "
    "MODELO text not null)",
]


def reset_default_connection() -> None:
    """Cierra y elimina la conexion Qt por defecto, si existe."""
    name = "qt_sql_default_connection"  # nombre de la conexion por defecto de Qt
    if QSqlDatabase.contains(name):
        db = QSqlDatabase.database(name, False)
        if db.isOpen():
            db.close()
        del db
        QSqlDatabase.removeDatabase(name)


def _open_default_connection() -> None:
    db = QSqlDatabase.addDatabase("QSQLITE")
    db.setDatabaseName(":memory:")
    assert db.open(), db.lastError().text()
    for sentencia in SCHEMA:
        q = QSqlQuery()
        assert q.exec(sentencia), q.lastError().text()


@pytest.fixture
def sql_db():
    """SQLite en memoria como conexion por defecto, con el esquema de la app (vacio).

    No entrega el objeto QSqlDatabase (solo su nombre) para no retener una
    referencia que impida eliminar la conexion al terminar. Quien necesite el
    objeto puede pedirlo con ``QSqlDatabase.database()``.
    """
    reset_default_connection()
    _open_default_connection()
    yield "qt_sql_default_connection"
    reset_default_connection()


def _exec(sql: str, *params):
    q = QSqlQuery()
    assert q.prepare(sql), q.lastError().text()
    for p in params:
        q.addBindValue(p)
    assert q.exec(), q.lastError().text()
    return q


@pytest.fixture
def add_reserva(sql_db):
    """Inserta una fila en Reserv_Clientes y devuelve su id."""

    def _add(nombre="Maria", cod_clie=1, fecha="9/11/2026", trabajos="",
             precio="$0", obs=""):
        q = _exec(
            "INSERT INTO Reserv_Clientes (NOMBRE, Cod_clie, fecha, Trabajos, "
            "precio, Observaciones) VALUES (?, ?, ?, ?, ?, ?)",
            nombre, cod_clie, fecha, trabajos, precio, obs,
        )
        return q.lastInsertId()

    return _add


@pytest.fixture
def add_cliente(sql_db):
    def _add(cod, nombre, fecha):
        _exec("INSERT INTO Clientes VALUES (?, ?, ?)", cod, nombre, fecha)

    return _add


@pytest.fixture
def add_producto(sql_db):
    def _add(codigo="C1", nombre="Tijera", modelo="M1"):
        q = _exec("INSERT INTO productos (CODIGO, NOMBRE, MODELO) VALUES (?, ?, ?)",
                  codigo, nombre, modelo)
        return q.lastInsertId()

    return _add


@pytest.fixture
def db_rows(sql_db):
    """Devuelve una funcion ``rows(sql) -> list[list]`` para inspeccionar la BD."""

    def _rows(sql: str):
        q = QSqlQuery()
        assert q.exec(sql), q.lastError().text()
        n = q.record().count()
        out = []
        while q.next():
            out.append([q.value(i) for i in range(n)])
        return out

    return _rows


# --------------------------------------------------------------------------- #
# Imagenes
# --------------------------------------------------------------------------- #
IMAGENES = ["qt-logo.png", "qt-quick.png", "qt-creator.png", "qt-project.png"]


@pytest.fixture
def image_dir(tmp_path, monkeypatch):
    """Carpeta temporal con las 4 imagenes que usa ``connection.create_connection``.

    Redirige ``view.IMAGE_DIRECTORY`` para que ``GView.load_image`` no dependa
    de los archivos reales del proyecto.
    """
    from pyDrillDown.libs import view

    carpeta = tmp_path / "images"
    carpeta.mkdir()
    for nombre in IMAGENES:
        img = QImage(40, 40, QImage.Format.Format_ARGB32)
        img.fill(QColor("white"))
        assert img.save(str(carpeta / nombre))
    monkeypatch.setattr(view, "IMAGE_DIRECTORY", carpeta)
    return carpeta


@pytest.fixture
def gview(image_dir):
    """GView real conectada a la BD en memoria de ``create_connection``."""
    from pyDrillDown.connection import create_connection
    from pyDrillDown.libs.view import GView

    view = GView()
    view.set_database(create_connection())
    view.resize(500, 400)
    yield view
    view.close()


def reserva(id_, nombre="Maria", cod=1, fecha="9/11/2026", trabajos="",
            precio="$0", obs=""):
    """Tupla/lista de 7 campos con el mismo orden que la tabla Reserv_Clientes."""
    return [id_, nombre, cod, fecha, trabajos, precio, obs]

