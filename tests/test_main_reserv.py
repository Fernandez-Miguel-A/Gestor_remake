"""Pruebas de Main_Reserv.py (ventana principal GUI y preparacion de la BD)."""
import types

import pytest
from PySide6.QtCore import QDate, QPoint, Qt
from PySide6.QtSql import QSqlDatabase, QSqlQuery
from PySide6.QtWidgets import QDialog

import Main_Reserv
from conftest import reset_default_connection
from Run_reserv import Reserv

CHECKED, UNCHECKED = Qt.CheckState.Checked, Qt.CheckState.Unchecked
ACCEPTED, REJECTED = QDialog.DialogCode.Accepted, QDialog.DialogCode.Rejected


# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #
@pytest.fixture
def make_window(sql_db, image_dir):
    """Fabrica de ventanas GUI. Se pueden sembrar datos ANTES de llamarla."""
    creadas = []
    Main_Reserv.db = QSqlDatabase.database()   # global que usa Update_data()

    def _make():
        w = Main_Reserv.GUI()
        creadas.append(w)
        return w

    yield _make

    for w in creadas:
        w.close()
        w.deleteLater()
    Main_Reserv.db = None                      # soltar la referencia a la conexion


@pytest.fixture
def window(make_window):
    return make_window()


@pytest.fixture
def dialogo(monkeypatch):
    """Controla el dialogo Reserv: sin bloquear, con resultado y datos a medida."""
    estado = types.SimpleNamespace(result=ACCEPTED, data=None, creados=[])
    original_init = Reserv.__init__

    def init(self, view=None, data=None, tipo=Reserv.NEW):
        estado.creados.append(types.SimpleNamespace(view=view, data=data, tipo=tipo))
        original_init(self, view, data, tipo)

    monkeypatch.setattr(Reserv, "__init__", init)
    monkeypatch.setattr(Reserv, "show", lambda self: None)
    monkeypatch.setattr(Reserv, "exec", lambda self: estado.result)
    monkeypatch.setattr(Reserv, "get_data", lambda self: list(estado.data))
    return estado


def _tw(w):
    return w.ui.tableWidget


def _tw_col(w, col):
    return [_tw(w).item(r, col).text() for r in range(_tw(w).rowCount())]


def _tw2_col(w, col):
    t = w.ui.tableWidget_2
    return [t.item(r, col).text() for r in range(t.rowCount())]


def _cargar_todo(w):
    w.ui.chk_Todos.setChecked(True)
    w.UpdateTotalView()   # setChecked no emite nada si ya estaba marcado


# --------------------------------------------------------------------------- #
# Inicializacion e IDs
# --------------------------------------------------------------------------- #
def test_ids_iniciales_con_bd_vacia(window):
    assert window.ID == 0
    assert window.ID2 == 0
    assert window.rowCountTW() == 0


def test_ids_toman_el_maximo_de_la_bd(add_reserva, add_producto, make_window):
    for _ in range(3):
        add_reserva()
    add_producto()
    add_producto()
    w = make_window()
    assert w.ID == 3
    assert w.ID2 == 2


def test_get_new_id_incrementa_y_devuelve_int(window):
    assert window.getNew_ID() == 1
    assert window.getNew_ID() == 2


def test_get_new_id2_incrementa_y_devuelve_int(window):
    assert window.getNew_ID2() == 1
    assert window.getNew_ID2() == 2


def test_get_new_id_continua_desde_el_maximo_existente(add_reserva, make_window):
    add_reserva()
    add_reserva()
    assert make_window().getNew_ID() == 3


def test_productos_existentes_se_muestran_en_la_segunda_tabla(add_producto, make_window):
    add_producto("A1", "Tijera", "T-10")
    add_producto("B2", "Peine", "P-20")
    w = make_window()
    assert _tw2_col(w, 1) == ["A1", "B2"]
    assert _tw2_col(w, 2) == ["Tijera", "Peine"]
    assert _tw2_col(w, 3) == ["T-10", "P-20"]


def test_estado_inicial_de_vistas(window):
    assert window.ui.graphicsView.isHidden()
    assert not window.ui.tabWidget.isHidden()
    assert window.row_tmp is None


def test_reserv_count_data_es_el_numero_de_columnas(window):
    assert window.Reserv_CountData() == window.columnCountTW() == 7


# --------------------------------------------------------------------------- #
# UpdateTotalView: carga total / semanal
# --------------------------------------------------------------------------- #
@pytest.fixture
def semana(add_reserva):
    """Semana lun 9/11/2026 - dom 15/11/2026, mas dos reservas fuera de ella."""
    add_reserva("Lunes",    1, "9/11/2026")
    add_reserva("Domingo",  2, "15/11/2026")
    add_reserva("Antes",    1, "8/11/2026")
    add_reserva("Despues",  1, "16/11/2026")


def test_todos_carga_todas_las_reservas(semana, window):
    _cargar_todo(window)
    assert sorted(_tw_col(window, 1)) == ["Antes", "Despues", "Domingo", "Lunes"]
    assert window.ui.graphicsView._count_GItems == 4


def test_semanal_solo_carga_la_semana_de_la_fecha(semana, window):
    window.ui.chk_Todos.setChecked(False)
    window.ui.dateEdit.setDate(QDate(2026, 11, 11))    # miercoles
    window.UpdateTotalView()
    assert sorted(_tw_col(window, 1)) == ["Domingo", "Lunes"]
    assert window.ui.graphicsView._count_GItems == 2


@pytest.mark.parametrize("dia", [9, 10, 12, 15])  # lunes .. domingo de la misma semana
def test_cualquier_dia_de_la_semana_da_el_mismo_resultado(semana, window, dia):
    window.ui.dateEdit.setDate(QDate(2026, 11, dia))
    window.ui.chk_Todos.setChecked(False)
    window.UpdateTotalView()
    assert sorted(_tw_col(window, 1)) == ["Domingo", "Lunes"]


def test_cambiar_de_semana_recarga(semana, window):
    window.ui.dateEdit.setDate(QDate(2026, 11, 16))
    window.ui.chk_Todos.setChecked(False)
    window.ui.dateEdit.userDateChanged.emit(QDate(2026, 11, 16))
    assert _tw_col(window, 1) == ["Despues"]


def test_actualizar_no_duplica_filas(semana, window):
    window.UpdateTotalView()
    window.UpdateTotalView()
    assert window.rowCountTW() == window.ui.graphicsView._count_GItems


def test_marcar_todos_deshabilita_el_selector_de_fecha(window):
    window.ui.chk_Todos.setChecked(True)
    assert not window.ui.dateEdit.isEnabled()
    window.ui.chk_Todos.setChecked(False)
    assert window.ui.dateEdit.isEnabled()


def test_error_de_bd_se_informa_en_la_barra(sql_db, window):
    QSqlQuery().exec("DROP TABLE Reserv_Clientes")
    _cargar_todo(window)
    assert window.ui.lineEdit_txt.text().startswith("Fallo al cargar reservas")


def test_error_de_bd_en_modo_semanal(sql_db, window):
    QSqlQuery().exec("DROP TABLE Reserv_Clientes")
    window.UpdateTotalView()
    assert window.ui.lineEdit_txt.text().startswith("Fallo al")


# --------------------------------------------------------------------------- #
# Tabla / vistas
# --------------------------------------------------------------------------- #
DATOS = [4, "Ana", 2, "9/11/2026", "CORTE $1500", "$1500", "obs"]


def test_new_row_agrega_fila_no_editable_y_avisa_el_id(window):
    window.NewRow_Table_Widget(DATOS)
    assert _tw(window).rowCount() == 1
    assert [_tw(window).item(0, c).text() for c in range(7)] == [str(x) for x in DATOS]
    assert not (_tw(window).item(0, 1).flags() & Qt.ItemFlag.ItemIsEditable)
    assert window.ui.lineEdit_txt.text() == "New ID: 4"


def test_id_from_row(window):
    window.NewRow_Table_Widget(DATOS)
    assert window.Id_fromRow(0) == 4


def test_datos_tablewidget_convierte_id_y_cod_clie_a_int(window):
    window.NewRow_Table_Widget(DATOS)
    datos = window.datos_TableWidget(0)
    assert datos == DATOS
    assert isinstance(datos[0], int) and isinstance(datos[2], int)


def test_modif_table_widget_actualiza_la_fila(window):
    window.NewRow_Table_Widget(DATOS)
    window.Modif_Table_Widget(0, [4, "Zoe", 3, "1/1/2027", "", "$0", "x"])
    assert _tw(window).item(0, 1).text() == "Zoe"
    assert _tw(window).item(0, 2).text() == "3"


def test_modif_table_widget_crea_celdas_que_faltan(window):
    _tw(window).insertRow(0)       # fila sin items
    window.Modif_Table_Widget(0, DATOS)
    assert _tw(window).item(0, 1).text() == "Ana"


def test_get_row_from_id(window):
    window.NewRow_Table_Widget([4, "A", 1, "f", "t", "p", "o"])
    window.NewRow_Table_Widget([9, "B", 1, "f", "t", "p", "o"])
    assert window.getRowfromID(9) == 1
    assert window.getRowfromID("4") == 0
    assert window.getRowfromID(123) == -1


def test_make_reserv_clie_agrega_a_tabla_y_a_graphicsview(window):
    window.MakeReservClie(DATOS)
    assert window.rowCountTW() == 1
    assert 4 in window.ui.graphicsView.image_items


def test_update_reserv_clie_actualiza_tabla_y_graphicsview(window):
    window.MakeReservClie(DATOS)
    nuevo = [4, "Zoe", 2, "1/1/2027", "", "$0", ""]
    window.UpdateReservClie(0, nuevo)
    assert _tw(window).item(0, 1).text() == "Zoe"
    assert window.ui.graphicsView.image_items[4].model() == nuevo


def test_remove_reserv_clie_quita_de_tabla_y_graphicsview(window):
    window.MakeReservClie(DATOS)
    window.RemoveReservClie(0, DATOS)
    assert window.rowCountTW() == 0
    assert window.ui.graphicsView.image_items == {}


def test_clear_all_views_vacia_vistas_y_borra_la_bd(add_reserva, db_rows, window):
    add_reserva()
    add_reserva()
    _cargar_todo(window)
    assert window.rowCountTW() == 2

    window.ClearAllViews()

    assert window.rowCountTW() == 0
    assert window.ui.graphicsView._count_GItems == 0
    assert db_rows("SELECT COUNT(*) FROM Reserv_Clientes") == [[0]]


def test_la_tabla_es_accesible_con_tablewidget(window):
    assert window.TableWidget() is window.ui.tableWidget


# --------------------------------------------------------------------------- #
# Seleccion / cambio de vista
# --------------------------------------------------------------------------- #
@pytest.fixture
def con_tres(add_reserva, window):
    for n in ("A", "B", "C"):
        add_reserva(n, 1, "9/11/2026")
    _cargar_todo(window)
    return window


def test_alternar_vista_cambia_visibilidad(window):
    window.ui.View_Table.setChecked(True)
    assert not window.ui.graphicsView.isHidden()
    assert window.ui.tabWidget.isHidden()
    window.ui.View_Table.setChecked(False)
    assert window.ui.graphicsView.isHidden()
    assert not window.ui.tabWidget.isHidden()


def test_select_item_en_modo_tabla_selecciona_la_fila(con_tres):
    con_tres.selectItem(2)
    print(":: ::", _tw(con_tres).selectedItems())
    assert {i.row() for i in _tw(con_tres).selectedItems()} == {1}


def test_select_item_en_modo_graficos_selecciona_el_gitem(con_tres):
    con_tres.ui.View_Table.setChecked(True)
    con_tres.selectItem(3)
    (sel,) = con_tres.ui.graphicsView.selectedGItems()
    assert sel.getGID() == 3


def test_select_item_con_id_inexistente_no_hace_nada(con_tres):
    con_tres.selectItem(999)
    assert _tw(con_tres).selectedItems() == []


def test_select_all_items_selecciona_en_ambas_vistas(con_tres):
    con_tres.selectAllItems()
    assert len({i.row() for i in _tw(con_tres).selectedItems()}) == 3
    assert len(con_tres.ui.graphicsView.selectedGItems()) == 3


def test_set_gview_focus_no_falla(window):
    window.setGViewFocus(True)
    window.setGViewFocus(False)


# --------------------------------------------------------------------------- #
# CRUD sobre la BD
# --------------------------------------------------------------------------- #
NUEVA = ["", "Nora", 2, "12/11/2026", "CORTE $1500", "$1500", "nota"]


def test_insertar_data_guarda_la_fila(window, db_rows):
    window.insertar_data([None, "Nora", 2, "12/11/2026", "CORTE $1500", "$1500", "nota"])
    assert db_rows("SELECT * FROM Reserv_Clientes") == [
        [1, "Nora", 2, "12/11/2026", "CORTE $1500", "$1500", "nota"]
    ]


def test_actualizar_data_modifica_solo_esa_fila(add_reserva, window, db_rows):
    a = add_reserva("Uno")
    b = add_reserva("Dos")
    window.actualizar_data([b, "Dos*", 3, "1/1/2027", "BARBA", "$0", "ok"])
    assert db_rows("SELECT id, Nombre, Cod_clie FROM Reserv_Clientes ORDER BY id") == [
        [a, "Uno", 1], [b, "Dos*", 3]
    ]


def test_actualizar_data_con_error_informa(sql_db, window):
    QSqlQuery().exec("DROP TABLE Reserv_Clientes")
    window.actualizar_data([1, "x", 1, "f", "t", "p", "o"])
    assert window.ui.lineEdit_txt.text().startswith("Fallo actualizar_data()")


def test_remover_data_borra_solo_esa_fila(add_reserva, window, db_rows):
    a = add_reserva("Uno")
    b = add_reserva("Dos")
    window.remover_data(a)
    assert db_rows("SELECT id FROM Reserv_Clientes") == [[b]]


def test_delete_database_all(add_reserva, window, db_rows):
    add_reserva()
    add_reserva()
    window._delete_dataBaseAll()
    assert db_rows("SELECT COUNT(*) FROM Reserv_Clientes") == [[0]]


# --------------------------------------------------------------------------- #
# Flujos con dialogo: nueva / modificar / eliminar
# --------------------------------------------------------------------------- #
def test_nueva_reserva_aceptada_se_guarda_y_se_muestra(window, dialogo, db_rows):
    dialogo.data = list(NUEVA)

    window.nueva_reserv()

    assert dialogo.creados[0].tipo == Reserv.NEW
    assert dialogo.creados[0].view is window.ui.graphicsView
    assert db_rows("SELECT id, Nombre, Cod_clie, fecha FROM Reserv_Clientes") == [
        [1, "Nora", 2, "12/11/2026"]
    ]
    assert _tw_col(window, 1) == ["Nora"]
    assert window.ui.graphicsView._count_GItems == 1


def test_nueva_reserva_cancelada_no_cambia_nada(window, dialogo, db_rows):
    dialogo.result = REJECTED
    dialogo.data = list(NUEVA)

    window.nueva_reserv()

    assert db_rows("SELECT COUNT(*) FROM Reserv_Clientes") == [[0]]
    assert window.rowCountTW() == 0


def test_dos_reservas_nuevas_reciben_ids_consecutivos(window, dialogo, db_rows):
    dialogo.data = list(NUEVA)
    window.nueva_reserv()
    window.nueva_reserv()
    assert _tw_col(window, 0) == ["1", "2"]
    assert db_rows("SELECT id FROM Reserv_Clientes ORDER BY id") == [[1], [2]]


@pytest.mark.xfail(
    strict=False,
    reason="BUG-Fixed: nueva_reserv asigna el id como str (getNew_ID devuelve str) y el "
    "GItem queda con GID '1', mientras que las vistas buscan por int (select_one_GItem, "
    "UpdateGItem, removeGItem). Items cargados desde la BD si usan int. "
    "Fix: que getNew_ID/getNew_ID2 devuelvan int.",
)
def test_gitem_de_una_reserva_nueva_se_encuentra_por_id_entero(window, dialogo):
    dialogo.data = list(NUEVA)
    window.nueva_reserv()
    window.ui.graphicsView.select_one_GItem(1)
    assert len(window.ui.graphicsView.selectedGItems()) == 1


@pytest.mark.xfail(
    strict=False,
    reason="BUG-Fixed: Consecuencia del bug anterior: tras crear una reserva y modificarla, "
    "UpdateGItem no encuentra el GItem (GID '1' != 1) y la vista de iconos "
    "queda con los datos viejos.",
)
def test_modificar_una_reserva_recien_creada_actualiza_el_icono(window, dialogo):
    dialogo.data = list(NUEVA)
    window.nueva_reserv()

    dialogo.data = [1, "Nora II", 2, "12/11/2026", "", "$0", ""]
    window.modif_TWreserv(0, 0)

    gitem = next(iter(window.ui.graphicsView.image_items.values()))
    assert gitem.model()[1] == "Nora II"

@pytest.mark.xfail(
    strict=False,
    reason="BUG: Si CARGO trabajos que NO estan registrados deberia Lanzar una excepcion.",
)
def test_modificar_reserva_aceptado_actualiza_bd_tabla_e_icono(add_reserva, window, dialogo, db_rows):
    rid = add_reserva("Ana", 1, "9/11/2026", "CORTE $1500", "$1500", "")
    _cargar_todo(window)
    dialogo.data = [rid, "Ana Maria", 2, "9/11/2026", "BARBA", "$0", "cambio"]

    window.modif_TWreserv(0, 0)

    assert dialogo.creados[-1].tipo == Reserv.MODIF
    assert dialogo.creados[-1].data == [rid, "Ana", 1, "9/11/2026", "CORTE $1500", "$1500", ""]
    assert db_rows("SELECT Nombre, Cod_clie, Trabajos, Observaciones FROM Reserv_Clientes") == [
        ["Ana Maria", 2, "BARBA", "cambio"]
    ]
    assert _tw(window).item(0, 1).text() == "Ana Maria"
    assert window.ui.graphicsView.image_items[rid].model()[1] == "Ana Maria"


@pytest.mark.xfail(strict=True, reason="BUG: no se validan los trabajos no registrados")
def test_trabajo_no_registrado_lanza_excepcion(add_reserva, window, dialogo):
    add_reserva("Ana", 1, "9/11/2026", "TRABAJO INEXISTENTE $1", "$1", "")
    _cargar_todo(window)
    dialogo.result = REJECTED

    with pytest.raises(ValueError):   # usá la excepción que decidas lanzar
        window.modif_TWreserv(0, 0)


def test_modificar_reserva_cancelado_no_cambia_nada(add_reserva, window, dialogo, db_rows):
    rid = add_reserva("Ana")
    _cargar_todo(window)
    dialogo.result = REJECTED
    dialogo.data = [rid, "Otro", 1, "9/11/2026", "", "$0", ""]

    window.modif_TWreserv(0, 0)

    assert db_rows("SELECT Nombre FROM Reserv_Clientes") == [["Ana"]]
    assert _tw(window).item(0, 1).text() == "Ana"


def test_doble_click_en_la_tabla_abre_el_dialogo_de_modificar(con_tres, dialogo):
    dialogo.result = REJECTED
    con_tres.ui.tableWidget.cellDoubleClicked.emit(1, 0)
    assert dialogo.creados[-1].tipo == Reserv.MODIF
    assert dialogo.creados[-1].data[1] == "B"


def test_click_en_un_gitem_abre_el_dialogo_de_modificar(con_tres, dialogo):
    dialogo.result = REJECTED
    gitem = con_tres.ui.graphicsView.image_items[3]
    con_tres.ui.graphicsView.GItemClicked.emit(gitem)
    assert dialogo.creados[-1].tipo == Reserv.MODIF
    assert dialogo.creados[-1].data == gitem.model()


def test_boton_nuevo_abre_el_dialogo(window, dialogo):
    dialogo.result = REJECTED
    window.ui.nuevo_btn.click()
    assert dialogo.creados[-1].tipo == Reserv.NEW


# ----- modif_AllView ----- #
def test_modif_all_view_en_modo_tabla_usa_la_fila_seleccionada(con_tres, monkeypatch):
    llamadas = []
    monkeypatch.setattr(con_tres, "modif_reserv", lambda row, datos: llamadas.append((row, datos[1])))
    _tw(con_tres).selectRow(2)
    con_tres.modif_AllView()
    assert llamadas == [(2, "C")]


def test_modif_all_view_sin_seleccion_no_hace_nada(con_tres, monkeypatch):
    llamadas = []
    monkeypatch.setattr(con_tres, "modif_reserv", lambda *a: llamadas.append(a))
    con_tres.modif_AllView()
    assert llamadas == []


def test_modif_all_view_en_modo_graficos_usa_el_gitem_seleccionado(con_tres, monkeypatch):
    llamadas = []
    monkeypatch.setattr(con_tres, "modif_reserv", lambda row, datos: llamadas.append((row, datos[1])))
    con_tres.ui.View_Table.setChecked(True)
    con_tres.ui.graphicsView.select_one_GItem(2)
    con_tres.modif_AllView()
    assert llamadas == [(1, "B")]


def test_modif_all_view_en_modo_graficos_sin_seleccion(con_tres, monkeypatch):
    llamadas = []
    monkeypatch.setattr(con_tres, "modif_reserv", lambda *a: llamadas.append(a))
    con_tres.ui.View_Table.setChecked(True)
    con_tres.modif_AllView()
    assert llamadas == []


# ----- eliminar ----- #
def test_eliminar_en_modo_tabla_borra_de_bd_y_vistas(con_tres, dialogo, db_rows):
    _tw(con_tres).selectRow(1)

    con_tres.Eliminar_Reserv_data()

    assert dialogo.creados[-1].tipo == Reserv.DEL
    assert _tw_col(con_tres, 1) == ["A", "C"]
    assert set(con_tres.ui.graphicsView.image_items) == {1, 3}
    assert db_rows("SELECT Nombre FROM Reserv_Clientes ORDER BY id") == [["A"], ["C"]]


def test_eliminar_cancelado_no_borra(con_tres, dialogo, db_rows):
    dialogo.result = REJECTED
    _tw(con_tres).selectRow(1)
    con_tres.Eliminar_Reserv_data()
    assert con_tres.rowCountTW() == 3
    assert db_rows("SELECT COUNT(*) FROM Reserv_Clientes") == [[3]]


def test_eliminar_sin_seleccion_no_abre_dialogo(con_tres, dialogo):
    con_tres.Eliminar_Reserv_data()
    assert dialogo.creados == []


def test_eliminar_en_modo_graficos_borra_de_bd_y_vistas(con_tres, dialogo, db_rows):
    con_tres.ui.View_Table.setChecked(True)
    con_tres.ui.graphicsView.select_one_GItem(2)

    con_tres.Eliminar_Reserv_data()

    assert dialogo.creados[-1].tipo == Reserv.DEL
    assert _tw_col(con_tres, 1) == ["A", "C"]
    assert set(con_tres.ui.graphicsView.image_items) == {1, 3}
    assert db_rows("SELECT Nombre FROM Reserv_Clientes ORDER BY id") == [["A"], ["C"]]


def test_eliminar_en_modo_graficos_sin_seleccion(con_tres, dialogo):
    con_tres.ui.View_Table.setChecked(True)
    con_tres.Eliminar_Reserv_data()
    assert dialogo.creados == []


def test_boton_eliminar_dispara_el_flujo(con_tres, dialogo):
    _tw(con_tres).selectRow(0)
    con_tres.ui.elim_btn.click()
    assert dialogo.creados[-1].tipo == Reserv.DEL


# --------------------------------------------------------------------------- #
# Busqueda (integracion con _Buscar)
# --------------------------------------------------------------------------- #
def test_buscar_reserv_conecta_la_tabla_origen(window, monkeypatch):
    class FakeBuscar:
        Accepted = ACCEPTED
        instancias = []

        def __init__(self):
            self.parent = None
            FakeBuscar.instancias.append(self)

        def setTableParent(self, p):
            self.parent = p

        def show(self):
            pass

        def exec(self):
            return ACCEPTED

    monkeypatch.setattr(Main_Reserv, "_Buscar", FakeBuscar)
    window.buscar_Reserv()
    assert FakeBuscar.instancias[0].parent is window


def test_resultado_de_busqueda_selecciona_la_fila_en_la_ventana(con_tres):
    """Integracion real _Buscar -> GUI.selectItem."""
    from Run_buscar import _Buscar

    b = _Buscar()
    b.setTableParent(con_tres)
    b.ui.tipodecelda_cmb.setCurrentText("Nombre")
    b.ui.buscar_txt.setText("B")
    b.buscar()
    assert b.rowCount() == 1

    b.ui.tableWidget.cellDoubleClicked.emit(0, 1)

    assert {i.row() for i in _tw(con_tres).selectedItems()} == {1}


# --------------------------------------------------------------------------- #
# Menu contextual y atajos
# --------------------------------------------------------------------------- #
def test_menu_contextual_tiene_las_seis_acciones(window):
    textos = [a.text() for a in window._menu.actions() if not a.isSeparator()]
    assert textos == ["Nuevo", "Modificar", "Eliminar", "Eliminar Todos", "Buscar",
                      "Seleccionar Todos"]
    assert sum(a.isSeparator() for a in window._menu.actions()) == 2


@pytest.mark.parametrize(
    "atributo, atajo",
    [
        ("_accion_nuevo", "Ctrl+N"), ("_accion_modificar", "Ctrl+M"),
        ("_accion_eliminar", "Ctrl+D"), ("_accion_eliminarTds", "Ctrl+Del"),
        ("_accion_buscar", "Ctrl+F"), ("_accion_selecTodos", "Ctrl+A"),
    ],
)
def test_atajos_de_teclado(window, atributo, atajo):
    accion = getattr(window, atributo)
    assert accion.shortcut().toString() == atajo
    assert accion in window.actions()


def test_enter_y_return_modifican(window):
    assert window._accion_enter.shortcut().toString() == "Return"
    assert window._accion_intro.shortcut().toString() == "Enter"


def test_accion_nuevo_abre_el_dialogo(window, dialogo):
    dialogo.result = REJECTED
    window._accion_nuevo.trigger()
    assert dialogo.creados[-1].tipo == Reserv.NEW


def test_accion_eliminar_todos_borra_todo(con_tres, db_rows):
    con_tres._accion_eliminarTds.trigger()
    assert con_tres.rowCountTW() == 0
    assert db_rows("SELECT COUNT(*) FROM Reserv_Clientes") == [[0]]


def test_accion_seleccionar_todos(con_tres):
    con_tres._accion_selecTodos.trigger()
    assert len(con_tres.ui.graphicsView.selectedGItems()) == 3


def test_escape_limpia_la_seleccion_en_ambas_vistas(con_tres):
    con_tres.selectAllItems()
    con_tres._accion_escape.trigger()
    assert _tw(con_tres).selectedItems() == []
    assert con_tres.ui.graphicsView.selectedGItems() == set()


def test_menu_contextual_se_muestra_en_la_posicion_global(window):
    posiciones = []
    window._menu.exec = lambda pos=None: posiciones.append(pos)  # instancia, no clase
    punto = QPoint(5, 7)

    window.ui.tableWidget.customContextMenuRequested.emit(punto)

    assert posiciones == [window.ui.tableWidget.viewport().mapToGlobal(punto)]


def test_menu_contextual_de_graphicsview(window):
    posiciones = []
    window._menu.exec = lambda pos=None: posiciones.append(pos)
    punto = QPoint(3, 4)

    window.ui.graphicsView.customContextMenuRequested.emit(punto)

    assert posiciones == [window.ui.graphicsView.mapToGlobal(punto)]


# --------------------------------------------------------------------------- #
# Pestana de productos
# --------------------------------------------------------------------------- #
def _llenar_producto(w, codigo, nombre, modelo):
    w.ui.codigo_txt.setText(codigo)
    w.ui.nombre_txt.setText(nombre)
    w.ui.modelo_txt.setText(modelo)


def test_insertar_producto_agrega_fila_y_registro(window, db_rows):
    _llenar_producto(window, "X1", "Navaja", "N-5")
    window.ui.new_btn.click()
    assert _tw2_col(window, 1) == ["X1"]
    assert _tw2_col(window, 2) == ["Navaja"]
    assert db_rows("SELECT CODIGO, Nombre, MODELO FROM productos") == [["X1", "Navaja", "N-5"]]


def test_insertar_dos_productos_numera_correlativamente(window):
    _llenar_producto(window, "X1", "A", "1")
    window.Insertar()
    _llenar_producto(window, "X2", "B", "2")
    window.Insertar()
    assert _tw2_col(window, 0) == ["1", "2"]


def test_doble_click_en_producto_carga_los_campos(add_producto, make_window):
    add_producto("A1", "Tijera", "T-10")
    w = make_window()
    w.ui.tableWidget_2.cellDoubleClicked.emit(0, 0)
    assert (w.ui.codigo_txt.text(), w.ui.nombre_txt.text(), w.ui.modelo_txt.text()) == (
        "A1", "Tijera", "T-10")
    assert w.row_tmp == 0


def test_modificar_producto_actualiza_tabla_y_bd(add_producto, make_window, db_rows):
    add_producto("A1", "Tijera", "T-10")
    w = make_window()
    w.Modifi_rsv(0, 0)
    _llenar_producto(w, "A9", "Tijera Pro", "T-99")

    w.ui.modif_btn_2.click()

    assert _tw2_col(w, 1) == ["A9"]
    assert _tw2_col(w, 2) == ["Tijera Pro"]
    assert db_rows("SELECT CODIGO, Nombre, MODELO FROM productos") == [["A9", "Tijera Pro", "T-99"]]
    assert w.row_tmp is None


def test_modificar_producto_sin_fila_elegida_no_hace_nada(add_producto, make_window, db_rows):
    add_producto("A1", "Tijera", "T-10")
    w = make_window()
    _llenar_producto(w, "ZZ", "ZZ", "ZZ")
    w.Modifi_Base()
    assert db_rows("SELECT CODIGO FROM productos") == [["A1"]]


def test_update_data_con_error_informa(sql_db, window):
    QSqlQuery().exec("DROP TABLE productos")
    window.Update_data("c", "m", "n", 1)
    assert window.ui.lineEdit_txt.text().startswith("Fallo Update_data()")


def test_eliminar_producto_borra_fila_y_registro(add_producto, make_window, db_rows):
    add_producto("A1", "Tijera", "T-10")
    add_producto("B2", "Peine", "P-20")
    w = make_window()
    w.Modifi_rsv(1, 0)

    w.ui.elim_btn_2.click()

    assert _tw2_col(w, 1) == ["A1"]
    assert db_rows("SELECT CODIGO FROM productos") == [["A1"]]
    assert w.row_tmp is None


def test_eliminar_producto_sin_fila_elegida_no_hace_nada(add_producto, make_window, db_rows):
    add_producto()
    w = make_window()
    w.Erase_Base()
    assert db_rows("SELECT COUNT(*) FROM productos") == [[1]]


@pytest.mark.xfail(
    strict=False,
    reason="BUG: Erase_Base usa `if self.row_tmp:` y la fila 0 es falsy, asi que "
    "el primer producto de la tabla nunca se puede eliminar. "
    "Fix: `if self.row_tmp is not None:`.",
)
def test_eliminar_el_primer_producto(add_producto, make_window, db_rows):
    add_producto("A1", "Tijera", "T-10")
    w = make_window()
    w.Modifi_rsv(0, 0)
    w.Erase_Base()
    assert db_rows("SELECT COUNT(*) FROM productos") == [[0]]


# --------------------------------------------------------------------------- #
# Preparacion de la base de datos
# --------------------------------------------------------------------------- #
@pytest.fixture
def bd_en_disco(tmp_path, monkeypatch):
    """Ejecuta prepareDataBase() sobre un data.db nuevo dentro de tmp_path."""
    reset_default_connection()
    monkeypatch.chdir(tmp_path)
    Main_Reserv.prepareDataBase()

    def _rows(sql):
        q = QSqlQuery()
        assert q.exec(sql), q.lastError().text()
        n, out = q.record().count(), []
        while q.next():
            out.append([q.value(i) for i in range(n)])
        return out

    yield _rows
    Main_Reserv.db.close()
    del Main_Reserv.db
    reset_default_connection()


def test_prepare_database_crea_el_archivo_y_las_tablas(bd_en_disco, tmp_path):
    assert (tmp_path / "data.db").exists()
    tablas = {r[0] for r in bd_en_disco("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"Clientes", "Reserv_Clientes", "Reserv_data", "productos"} <= tablas


def test_prepare_database_precarga_clientes(bd_en_disco):
    assert bd_en_disco("SELECT Cod_clie, Nombre FROM Clientes ORDER BY Cod_clie") == [
        [1, "Maria"], [2, "Juana"], [3, "Matias"], [4, "Esteban"]
    ]


def test_prepare_database_precarga_registro_de_imagenes(bd_en_disco):
    assert bd_en_disco("SELECT id, Cod_clie FROM Reserv_data ORDER BY id") == [
        [111, 1], [112, 2], [113, 3]
    ]


def test_prepare_database_deja_las_reservas_vacias(bd_en_disco):
    assert bd_en_disco("SELECT COUNT(*) FROM Reserv_Clientes") == [[0]]


def test_prepare_database_es_reentrante(tmp_path, monkeypatch, bd_en_disco):
    """Una segunda ejecucion sobre el mismo data.db no debe fallar ni duplicar clientes."""
    Main_Reserv.db.close()
    reset_default_connection()
    Main_Reserv.prepareDataBase()
    assert bd_en_disco("SELECT COUNT(*) FROM Clientes") == [[4]]


@pytest.mark.xfail(
    strict=False,
    reason="BUG-Fixed: prepareDataBase llama a db_create() (INSERT en productos) ANTES de "
    "crear la tabla productos, asi que en una BD nueva los 4 productos de ejemplo "
    "no se insertan (solo aparecerian a partir de la 2da ejecucion).",
)
def test_prepare_database_precarga_productos_en_bd_nueva(bd_en_disco):
    assert bd_en_disco("SELECT COUNT(*) FROM productos") == [[4]]


def test_db_create_inserta_cuatro_productos(sql_db, db_rows):
    Main_Reserv.db_create()
    assert db_rows("SELECT id, CODIGO FROM productos ORDER BY id") == [
        [101, "Cod13"], [102, "Cod13"], [103, "fir12"], [104, "ir13"]
    ]


def test_registro_db_create_inserta_tres_imagenes(sql_db, db_rows):
    Main_Reserv.Registro_db_create()
    assert db_rows("SELECT COUNT(*) FROM Reserv_data") == [[3]]
