"""Pruebas de Run_buscar.py (dialogo _Buscar)."""
import re

import pytest
from PySide6.QtCore import Qt

from Run_buscar import ROJO, VERDE, _Buscar


class FakeParent:
    """Doble de la ventana principal: solo registra selectItem()."""

    def __init__(self):
        self.seleccionados = []

    def selectItem(self, id_):
        self.seleccionados.append(id_)


@pytest.fixture
def buscar(sql_db):
    w = _Buscar()
    yield w
    w.close()


@pytest.fixture
def datos(add_reserva):
    """Cuatro reservas con nombres/trabajos variados."""
    add_reserva("Maria",  1, "9/11/2026",  "CORTE $1500",   "$1500", "")
    add_reserva("Marta",  2, "10/11/2026", "TINTURA $5000", "$5000", "alergica")
    add_reserva("Juan",   3, "9/11/2026",  "BARBA",         "$0",    "")
    add_reserva("Lucia",  1, "11/11/2026", "CORTE $1500",   "$1500", "")


def _buscar(w, campo, texto):
    w.ui.tipodecelda_cmb.setCurrentText(campo)
    w.ui.buscar_txt.setText(texto)
    w.buscar()


def _col(w, col):
    t = w.ui.tableWidget
    return [t.item(r, col).text() for r in range(t.rowCount())]


# ------------------------------- construccion ----------------------------- #
def test_estado_inicial(buscar):
    assert buscar.twparent is None
    assert buscar.rowCount() == 0
    assert buscar.column_CountTW() == 7
    assert buscar.ui.buscar_txt.styleSheet() == ROJO


def test_el_boton_buscar_ejecuta_la_busqueda(buscar, datos):
    buscar.ui.tipodecelda_cmb.setCurrentText("Nombre")
    buscar.ui.buscar_txt.setText("juan")
    buscar.ui.buscar_btn.click()
    assert _col(buscar, 1) == ["Juan"]


# --------------------------------- buscar --------------------------------- #
def test_busca_por_subcadena_ignorando_mayusculas(buscar, datos):
    _buscar(buscar, "Nombre", "mar")
    assert _col(buscar, 1) == ["Maria", "Marta"]


def test_resultado_completo_de_la_fila(buscar, datos):
    _buscar(buscar, "Nombre", "Juan")
    fila = [buscar.ui.tableWidget.item(0, c).text() for c in range(7)]
    assert fila == ["3", "Juan", "3", "9/11/2026", "BARBA", "$0", ""]


def test_hay_resultados_pone_el_campo_en_verde(buscar, datos):
    _buscar(buscar, "Nombre", "mar")
    assert buscar.ui.buscar_txt.styleSheet() == VERDE


def test_sin_resultados_deja_tabla_vacia_y_campo_rojo(buscar, datos):
    _buscar(buscar, "Nombre", "zzz")
    assert buscar.rowCount() == 0
    assert buscar.ui.buscar_txt.styleSheet() == ROJO


def test_texto_vacio_o_en_blanco_no_busca(buscar, datos):
    _buscar(buscar, "Nombre", "   ")
    assert buscar.rowCount() == 0
    assert buscar.ui.buscar_txt.styleSheet() == ROJO


def test_cada_busqueda_reemplaza_los_resultados_anteriores(buscar, datos):
    _buscar(buscar, "Nombre", "mar")
    _buscar(buscar, "Nombre", "lucia")
    assert _col(buscar, 1) == ["Lucia"]


def test_un_fallo_tras_un_acierto_vuelve_a_rojo(buscar, datos):
    _buscar(buscar, "Nombre", "mar")
    _buscar(buscar, "Nombre", "zzz")
    assert buscar.ui.buscar_txt.styleSheet() == ROJO
    assert buscar.rowCount() == 0


@pytest.mark.parametrize(
    "campo, texto, esperados",
    [
        ("fecha", "10/11", ["Marta"]),
        ("Cod_clie", "1", ["Maria", "Lucia"]),
        ("Trabajos", "corte", ["Maria", "Lucia"]),
        ("Observaciones", "alerg", ["Marta"]),
        ("Precio", "5000", ["Marta"]),
    ],
)
def test_busca_en_la_columna_elegida(buscar, datos, campo, texto, esperados):
    _buscar(buscar, campo, texto)
    assert _col(buscar, 1) == esperados


def test_el_texto_se_recorta_antes_de_buscar(buscar, datos):
    _buscar(buscar, "Nombre", "  juan  ")
    assert _col(buscar, 1) == ["Juan"]


@pytest.mark.xfail(
    strict=False,
    raises=re.error,
    reason="BUG-Fixed: el texto del usuario se inserta sin re.escape() en la regex; "
    "'(' , '[' o '*' lanzan re.error y cierran el dialogo con excepcion. "
    "Fix: re.compile('.*' + re.escape(texto) + '.*', re.IGNORECASE).",
)
@pytest.mark.parametrize("texto", ["(", "[ab", "*"])
def test_caracteres_especiales_de_regex_no_deben_romper_la_busqueda(buscar, datos, texto):
    _buscar(buscar, "Nombre", texto)


@pytest.mark.xfail(
    strict=False,
    reason="BUG-Fixed (misma causa): '$' es un ancla de regex, asi que buscar '$5000' "
    "en la columna precio (guardada como '$5000') nunca encuentra nada.",
)
def test_buscar_un_precio_con_signo_pesos(buscar, datos):
    _buscar(buscar, "precio", "$5000")
    assert _col(buscar, 1) == ["Marta"]

#### BUG-Fixed
def test_el_punto_se_interpreta_como_comodin(buscar, datos):
    """Comportamiento actual (por usar regex sin escapar): 'M.RIA' encuentra 'Maria'."""
    _buscar(buscar, "Nombre", "M.RIA")
    assert _col(buscar, 1) != ["Maria"]


# ------------------------- helpers de la tabla ---------------------------- #
def test_new_row_agrega_fila_no_editable(buscar):
    buscar.NewRow_Table_Widget([1, "Ana", 2, "1/1/2026", "x", "$1", "o"])
    assert buscar.rowCount() == 1
    item = buscar.ui.tableWidget.item(0, 1)
    assert item.text() == "Ana"
    assert not (item.flags() & Qt.ItemFlag.ItemIsEditable)


def test_clear_table_elimina_todas_las_filas(buscar):
    for i in range(3):
        buscar.NewRow_Table_Widget([i, "x", 1, "f", "t", "p", "o"])
    buscar.clearTable()
    assert buscar.rowCount() == 0


def test_find_id_from_row_devuelve_el_id_como_int(buscar):
    buscar.NewRow_Table_Widget([42, "Ana", 2, "f", "t", "p", "o"])
    assert buscar.findId_fromRow(0) == 42


# ------------------------- interaccion con la ventana padre --------------- #
def test_set_table_parent(buscar):
    p = FakeParent()
    buscar.setTableParent(p)
    assert buscar.twparent is p


def test_doble_click_selecciona_el_id_en_la_ventana_padre(buscar):
    p = FakeParent()
    buscar.setTableParent(p)
    buscar.NewRow_Table_Widget([7, "Ana", 2, "f", "t", "p", "o"])
    buscar.ui.tableWidget.cellDoubleClicked.emit(0, 1)
    assert p.seleccionados == [7]


def test_click_sin_padre_muestra_aviso_y_no_falla(buscar, modal_guard):
    buscar.NewRow_Table_Widget([7, "Ana", 2, "f", "t", "p", "o"])
    buscar.clickedTW(0, 0)
    assert [n for n, _ in modal_guard] == ["information"]
    assert "setTableParent" in modal_guard[0][1][2]


def test_pre_clicked_con_fila_seleccionada_equivale_a_doble_click(buscar):
    p = FakeParent()
    buscar.setTableParent(p)
    buscar.NewRow_Table_Widget([7, "Ana", 2, "f", "t", "p", "o"])
    buscar.NewRow_Table_Widget([8, "Bea", 3, "f", "t", "p", "o"])
    buscar.ui.tableWidget.selectRow(1)
    buscar.pre_clickedTW()
    assert p.seleccionados == [8]


def test_pre_clicked_sin_seleccion_no_hace_nada(buscar):
    p = FakeParent()
    buscar.setTableParent(p)
    buscar.NewRow_Table_Widget([7, "Ana", 2, "f", "t", "p", "o"])
    buscar.pre_clickedTW()
    assert p.seleccionados == []


def test_enter_esta_asociado_a_la_accion_de_seleccion(buscar):
    assert buscar._accion_intro.shortcut().toString() == "Enter"
    assert buscar._accion_intro in buscar.actions()
