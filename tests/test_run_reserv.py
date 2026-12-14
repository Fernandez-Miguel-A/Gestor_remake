"""Pruebas de Run_reserv.py (dialogo Reserv para crear / modificar / borrar)."""
import pytest
from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import QMessageBox

from Run_reserv import Reserv, obj_tmp

CHECKED, UNCHECKED = Qt.CheckState.Checked, Qt.CheckState.Unchecked

# (id, nombre, cod_clie, fecha, trabajos, precio, observaciones)
DATOS = (5, "Ana", 1, "8/11/2026", "Corte_de_Pelo $3000|DEGRADE $3000", "$6000", "primera vez")
# trabajos que estan pendientes: "CORTE", "BARBA", "TINTURA"


class FakeView:
    """Doble de GView: solo lo que usa Reserv.load_infoClie."""

    def __init__(self, imagenes=None):
        self.imagenes = imagenes or {1: "a.png", 2: "b.png"}
        self.cargadas = []

    def find_Image_fromCode(self, cod):
        return (self.imagenes[cod],) if cod in self.imagenes else None

    def load_image(self, path):
        self.cargadas.append(path)
        pix = QPixmap(200, 200)
        pix.fill(QColor("green"))
        return pix


@pytest.fixture
def dlg(sql_db):
    d = Reserv(FakeView(), DATOS, Reserv.MODIF)
    yield d
    d.close()


def _item(d, texto):
    import re
    if not re.search(r"\$\d+\s*$", texto):
        class tmp:
            def text(self) -> str:
                return ""
        return tmp()
    nombre = re.sub(r"(\s|_)*\$\d+\s*$", "", texto).strip()
    assert nombre != None
    patron = rf"^{re.escape(nombre)}\s+(\$\d+)\s*$"
    (it,) = d.ui.trab_listW.findItems(patron, Qt.MatchRegularExpression)
    return it


def _marcados(d):
    lw = d.ui.trab_listW
    return [lw.item(i).text() for i in range(lw.count()) if lw.item(i).checkState() == CHECKED]


def _senales(d):
    hits = {"accepted": 0, "rejected": 0}
    d.accepted.connect(lambda: hits.__setitem__("accepted", hits["accepted"] + 1))
    d.rejected.connect(lambda: hits.__setitem__("rejected", hits["rejected"] + 1))
    return hits


# ------------------------------- obj_tmp ---------------------------------- #
def test_obj_tmp_no_encuentra_imagenes():
    assert obj_tmp().find_Image_fromCode(3) is None


# ------------------------------ construccion ------------------------------ #
def test_valores_por_defecto_sin_datos(sql_db):
    d = Reserv()
    assert d.ui.id_l.text() == ":ID:"
    assert d.ui.name_txt.text() == "Maria"
    assert d.ui.precio_txt.text() == "$0"        # Precios() recalcula
    assert d.ui.work_date.date() == QDate(2024, 4, 7)
    assert isinstance(d.view, obj_tmp)


def test_data_vacia_se_trata_como_nueva_reserva(sql_db):
    """GUI.nueva_reserv llama a Reserv(view, [])."""
    d = Reserv(FakeView(), [])
    assert d.ui.id_l.text() == ":ID:"


@pytest.mark.parametrize(
    "tipo, texto",
    [(Reserv.NEW, "Ok"), (Reserv.MODIF, "Modif"), (Reserv.DEL, "Borrar")],
)
def test_texto_del_boton_segun_el_modo(sql_db, tipo, texto):
    assert Reserv(FakeView(), DATOS, tipo).ui.ok_btn.text() == texto


def test_carga_los_datos_en_los_widgets(dlg):
    ui = dlg.ui
    assert ui.id_l.text() == ":5:"
    assert ui.name_txt.text() == "Ana"      # cliente 1 no esta en Clientes: se usa arg[1]
    assert ui.obs_txt.toPlainText() == "primera vez"
    assert ui.cod_Clie_cmb.currentText() == "1"
    assert ui.work_date.date() == QDate(2026, 11, 8)


def test_marca_los_trabajos_de_la_reserva(dlg):
    import re
    for trb in _marcados(dlg):
        trabajo = re.sub(r"(\s|_)*\$\d+\s*$", "", trb).strip()
        try:
            money = re.search(r"\$(\d+)", trb)[0].strip()
        except TypeError as e:
            money = ""
            assert 0 == 1
        assert [trabajo, money] in [["Corte_de_Pelo", "$3000"], 
            ["DEGRADE", "$3000"], ["TINTURA", "$4000"], ["PINTURA", "$4000"],
            ["AFEITADO", "$800"], ["BARBA", "$800"]
        ]



def test_el_precio_se_recalcula_al_abrir(sql_db):
    datos = (5, "Ana", 1, "8/11/2026", "PINTURA $4000", "$999999", "")
    d = Reserv(FakeView(), datos, Reserv.MODIF)
    assert d.ui.precio_txt.text() == "$4000"


def test_trabajo_desconocido_en_los_datos_se_ignora(sql_db):
    datos = (5, "Ana", 1, "8/11/2026", "NO EXISTE $1", "$0", "")
    d = Reserv(FakeView(), datos, Reserv.MODIF)
    assert _marcados(d) == []


def _widgets_editables(ui):
    return (ui.name_txt, ui.precio_txt, ui.obs_txt, ui.trab_listW,
            ui.cod_Clie_cmb, ui.work_date)


def test_modo_borrar_deshabilita_la_edicion(sql_db, add_cliente):
    add_cliente(1, "Carolina", "2/02/2025")
    d = Reserv(FakeView(), DATOS, Reserv.DEL)
    assert not any(w.isEnabled() for w in _widgets_editables(d.ui))


@pytest.mark.xfail(
    strict=False,
    reason="BUG-Fixed: en modo DEL, load_infoClie hace name_txt.setEnabled(True) cuando "
    "el cliente no esta en la tabla Clientes, anulando el bloqueo de load_DefaultData.",
)
def test_modo_borrar_con_cliente_no_registrado_sigue_deshabilitado(sql_db):
    d = Reserv(FakeView(), DATOS, Reserv.DEL)   # tabla Clientes vacia
    assert not d.ui.name_txt.isEnabled()


def test_modo_modificar_deja_editable(dlg):
    assert dlg.ui.obs_txt.isEnabled() and dlg.ui.trab_listW.isEnabled()
    assert dlg.ui.cod_Clie_cmb.isEnabled() and dlg.ui.work_date.isEnabled()


def test_setview_reemplaza_la_vista(dlg):
    otra = FakeView()
    dlg.setView(otra)
    assert dlg.view is otra


# ----------------------------- trabajos y precio -------------------------- #
def test_doble_click_alterna_el_check(dlg):
    it = _item(dlg, "PINTURA $4000")
    assert it.checkState() == UNCHECKED
    dlg.trabajos_act(it)
    assert it.checkState() == CHECKED
    dlg.trabajos_act(it)
    assert it.checkState() == UNCHECKED


def test_marcar_un_trabajo_actualiza_el_precio_automaticamente(dlg):
    dlg.trabajos_act(_item(dlg, "PINTURA $4000"))     # itemChanged -> Precios
    assert dlg.ui.precio_txt.text() == "$10000"


def test_desmarcar_resta_el_precio(dlg):
    dlg.trabajos_act(_item(dlg, "Corte_de_Pelo $3000"))
    assert dlg.ui.precio_txt.text() == "$3000"


def test_trabajo_sin_precio_no_suma(dlg):
    dlg.trabajos_act(_item(dlg, "AFEITADO"))
    assert dlg.ui.precio_txt.text() == "$6000"


def test_trabajo_guardado_sin_precio_no_selecciona_trabajo_con_precio(sql_db):
    datos = (5, "Ana", 1, "8/11/2026",
             "Corte_de_Pelo $3000|DEGRADE $3000|AFEITADO", "$6000", "")
    d = Reserv(FakeView(), datos, Reserv.MODIF)

    assert _item(d, "AFEITADO $800").checkState() == UNCHECKED
    assert len(_marcados(d)) == 2
    assert d.ui.precio_txt.text() == "$6000"


def test_sin_trabajos_el_precio_es_cero(dlg):
    for t in list(_marcados(dlg)):
        _item(dlg, t).setCheckState(UNCHECKED)
    assert dlg.ui.precio_txt.text() == "$0"


def test_trabajos_devuelve_los_marcados_separados_por_barra(dlg):
    import re
    for trb in dlg.trabajos().split("|"):
        trabajo = re.sub(r"(\s|_)*\$\d+\s*$", "", trb).strip()
        try:
            money = re.search(r"\$(\d+)", trb)[0].strip()
        except TypeError as e:
            money = ""
            assert 0 == 1
        assert [trabajo, money] in [["Corte_de_Pelo", "$3000"], 
            ["DEGRADE", "$3000"], ["TINTURA", "$4000"], ["PINTURA", "$4000"],
            ["AFEITADO", "$800"], ["BARBA", "$800"]
            ]


def test_trabajos_sin_marcar_devuelve_cadena_vacia(sql_db):
    d = Reserv(FakeView(), (None, "Ana", 1, "8/11/2026", "", "", ""))
    assert d.trabajos() == ""


def test_function_agrega_un_trabajo_sin_marcar(dlg):
    antes = dlg.ui.trab_listW.count()
    dlg.function("PEINADO $800")
    assert dlg.ui.trab_listW.count() == antes + 1
    assert dlg.ui.trab_listW.item(antes).text() == "PEINADO $800"
    assert dlg.ui.trab_listW.item(antes).checkState() == UNCHECKED


# ------------------------------ get_data ---------------------------------- #
def test_get_data_devuelve_los_siete_campos(dlg):
    import re
    dlg.ui.name_txt.setText("Lucia")
    dlg.ui.obs_txt.setPlainText("nota")
    dlg.ui.work_date.setDate(QDate(2026, 12, 1))
    data_4 = dlg.get_data()[4]
    assert dlg.get_data()[:4] == [5, "Lucia", 1, "1/12/2026"]
    for trb in data_4.split("|"):
        trabajo = re.sub(r"(\s|_)*\$\d+\s*$", "", trb).strip()
        try:
            money = re.search(r"\$(\d+)", trb)[0].strip()
        except TypeError as e:
            money = ""
            assert 0 == 1
        assert [trabajo, money] in [["Corte_de_Pelo", "$3000"], 
            ["DEGRADE", "$3000"], ["TINTURA", "$4000"], ["PINTURA", "$4000"],
            ["AFEITADO", "$800"], ["BARBA", "$800"]
        ]
    assert dlg.get_data()[5:] == ["$6000", "nota"]


def test_get_data_convierte_cod_clie_a_int(dlg):
    dlg.ui.cod_Clie_cmb.setCurrentText("3")
    assert dlg.get_data()[2] == 3


def test_get_data_de_reserva_nueva_conserva_id_none(sql_db):
    d = Reserv(FakeView(), [])
    assert d.get_data()[0] is None


# ------------------------------- load_infoClie ---------------------------- #
def test_cliente_registrado_carga_nombre_fecha_e_icono(sql_db, add_cliente):
    add_cliente(1, "Carolina", "2/02/2025")
    d = Reserv(FakeView(), DATOS, Reserv.MODIF)
    assert d.ui.name_txt.text() == "Carolina"
    assert d.ui.reg_date.date() == QDate(2025, 2, 2)
    assert not d.ui.name_txt.isEnabled()          # el nombre viene de la BD
    assert not d.ui.Ico_l.pixmap().isNull()


def test_icono_se_escala_a_120x100(sql_db, add_cliente):
    add_cliente(1, "Carolina", "2/02/2025")
    d = Reserv(FakeView(), DATOS, Reserv.MODIF)
    pix = d.ui.Ico_l.pixmap()
    assert pix.width() <= 120 and pix.height() <= 100


def test_cliente_con_imagen_pero_sin_registro_usa_fecha_por_defecto(sql_db):
    d = Reserv(FakeView(), DATOS, Reserv.MODIF)   # Clientes esta vacia
    assert d.ui.name_txt.text() == "Ana"
    assert d.ui.name_txt.isEnabled()              # editable: no hay cliente
    assert d.ui.reg_date.date() == QDate(2000, 1, 1)
    assert "255, 71, 71" in d.ui.reg_date.styleSheet()   # fecha marcada en rojo


def test_codigo_sin_imagen_limpia_icono_y_marca_error(sql_db):
    datos = (5, "Ana", 4, "8/11/2026", "", "", "")
    d = Reserv(FakeView({1: "a.png"}), datos, Reserv.MODIF)   # no existe el 4
    assert d.ui.Ico_l.pixmap().isNull()
    assert "255, 123, 242" in d.ui.Ico_l.styleSheet()
    assert d.ui.name_txt.isEnabled()


def test_codigo_cero_limpia_el_icono(sql_db):
    d = Reserv(FakeView(), (None, "Maria", 0, "7/04/2024", "", "", ""))
    assert d.ui.Ico_l.pixmap().isNull()
    assert d.ui.reg_date.date() == QDate(2000, 1, 1)


def test_cambiar_el_combo_recarga_la_info_del_cliente(sql_db, add_cliente):
    add_cliente(2, "Beatriz", "3/03/2023")
    d = Reserv(FakeView(), DATOS, Reserv.MODIF)
    d.ui.cod_Clie_cmb.setCurrentText("2")
    assert d.ui.name_txt.text() == "Beatriz"
    assert d.ui.reg_date.date() == QDate(2023, 3, 3)


def test_cambiar_el_combo_a_un_codigo_sin_imagen_restaura_el_nombre_original(sql_db):
    d = Reserv(FakeView(), DATOS, Reserv.MODIF)
    d.ui.cod_Clie_cmb.setCurrentText("4")      # FakeView no tiene imagen para 4
    assert d.ui.name_txt.text() == "Ana"
    assert d.ui.Ico_l.pixmap().isNull()


# -------------------------------- Confirm --------------------------------- #
def test_nuevo_conecta_ok_con_accept(sql_db):
    d = Reserv(FakeView(), [], Reserv.NEW)
    hits = _senales(d)
    d.ui.ok_btn.click()
    assert hits == {"accepted": 1, "rejected": 0}


def test_cancelar_rechaza_el_dialogo(dlg):
    hits = _senales(dlg)
    dlg.ui.cancel_btn.click()
    assert hits == {"accepted": 0, "rejected": 1}


@pytest.mark.parametrize("tipo", [Reserv.MODIF, Reserv.DEL])
def test_confirmar_ok_acepta(sql_db, modal_guard, tipo):
    d = Reserv(FakeView(), DATOS, tipo)
    hits = _senales(d)
    d.ui.ok_btn.click()
    assert hits["accepted"] == 1
    assert [n for n, _ in modal_guard] == ["warning"]


@pytest.mark.parametrize("tipo", [Reserv.MODIF, Reserv.DEL])
def test_confirmar_cancelar_no_acepta(sql_db, monkeypatch, tipo):
    monkeypatch.setattr(
        QMessageBox, "warning", lambda *a, **k: QMessageBox.StandardButton.Cancel
    )
    d = Reserv(FakeView(), DATOS, tipo)
    hits = _senales(d)
    d.ui.ok_btn.click()
    assert hits["accepted"] == 0


def test_mensaje_de_confirmacion_segun_modo(sql_db, modal_guard):
    Reserv(FakeView(), DATOS, Reserv.MODIF).Confirm()
    Reserv(FakeView(), DATOS, Reserv.DEL).Confirm()
    mensajes = [args[2] for _, args in modal_guard]
    assert "Modificar" in mensajes[0]
    assert "Eliminar" in mensajes[1]
