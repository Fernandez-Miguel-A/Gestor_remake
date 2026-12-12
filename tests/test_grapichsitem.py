"""Pruebas de pyDrillDown/libs/grapichsitem.py (GItem)."""
import pytest
from PySide6.QtCore import QTimeLine
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import QGraphicsScene, QGraphicsSceneHoverEvent

from pyDrillDown.libs.grapichsitem import GItem


def _pixmap(color="white", size=120):
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(QColor(color))
    return QPixmap.fromImage(img)


@pytest.fixture
def item():
    it = GItem(7, _pixmap())
    yield it
    it.time_line.stop()


@pytest.fixture
def item_en_escena(item):
    scene = QGraphicsScene()
    scene.addItem(item)
    yield item
    scene.clear()


DATOS = [3, "Maria", 1, "9/11/2026", "CORTE $1500", "$1500", "obs"]


# ----------------------------- construccion ------------------------------- #
def test_estado_inicial(item):
    assert item.record_id == 7
    assert item.model() is None
    assert item.text_item is None
    assert item.z == 0.0
    assert item.acceptHoverEvents()


def test_id_e_indice_sin_asignar_son_none(item):
    assert item.getGID() is None
    assert item.getGIndex() is None


def test_set_y_get_gid(item):
    item.setGID(42)
    assert item.getGID() == 42


def test_set_y_get_gindex(item):
    item.setGIndex(5)
    assert item.getGIndex() == 5


def test_gid_y_gindex_no_se_pisan(item):
    item.setGID(1)
    item.setGIndex(2)
    assert (item.getGID(), item.getGIndex()) == (1, 2)


# -------------------------------- modelo ---------------------------------- #
def test_set_model_none_no_hace_nada(item):
    item.set_model(None)
    assert item.model() is None
    assert item.text_item is None
    assert item.getGID() is None


def test_set_model_guarda_datos_y_gid(item):
    item.set_model(DATOS)
    assert item.model() == DATOS
    assert item.getGID() == 3


def test_set_model_crea_texto_con_id_nombre_y_fecha(item):
    item.set_model(DATOS)
    assert item.text_item is not None
    assert item.text_item.toPlainText() == ":3: Maria\n9/11/2026"


def test_el_texto_es_hijo_del_item(item):
    item.set_model(DATOS)
    assert item.text_item.parentItem() is item


def test_set_model_reemplaza_el_texto_anterior(item_en_escena):
    item_en_escena.set_model(DATOS)
    viejo = item_en_escena.text_item
    nuevos = [3, "Ana", 1, "10/11/2026", "", "$0", ""]

    item_en_escena.set_model(nuevos)

    assert item_en_escena.text_item is not viejo
    assert item_en_escena.text_item.toPlainText() == ":3: Ana\n10/11/2026"
    assert viejo.scene() is None  # se retiro de la escena


@pytest.mark.xfail(
    strict=True,
    raises=AttributeError,
    reason="BUG: GItem.set_text hace self.scene().removeItem(...) y scene() es "
    "None si el item aun no se agrego a una escena. Fix: "
    "`self.text_item.setParentItem(None)` / `if self.scene(): ...`.",
)
def test_set_model_dos_veces_fuera_de_escena(item):
    """Sin escena, ``self.scene()`` es None: no deberia explotar al reemplazar el texto."""
    item.set_model(DATOS)
    item.set_model([3, "Ana", 1, "10/11/2026", "", "$0", ""])
    assert item.text_item.toPlainText().startswith(":3: Ana")


# ------------------------------- seleccion -------------------------------- #
def _pixel(item, x=60, y=60):
    return item.pixmap().toImage().pixelColor(x, y)


def test_seleccionar_tine_la_imagen(item):
    original = _pixel(item)
    item.set_selected(True)
    tinted = _pixel(item)
    assert tinted != original
    assert tinted.blue() > tinted.red()  # tinte azul


def test_deseleccionar_restaura_la_imagen(item):
    original = _pixel(item)
    item.set_selected(True)
    item.set_selected(False)
    assert _pixel(item) == original


def test_seleccionar_no_modifica_el_pixmap_fuente(item):
    item.set_selected(True)
    assert item._source_pixmap.toImage().pixelColor(60, 60) == QColor("white")


def test_seleccionar_con_pixmap_nulo_no_falla():
    it = GItem(1, QPixmap())
    it.set_selected(True)
    assert it.pixmap().isNull()
    it.time_line.stop()


def test_set_image_pixmap_conserva_el_estado_seleccionado(item):
    item.set_selected(True)
    item.set_image_pixmap(_pixmap("red"))
    color = _pixel(item)
    assert color.red() > 100 and color != QColor("red")  # rojo con tinte azul encima


def test_set_image_pixmap_sin_seleccion_usa_la_imagen_nueva(item):
    item.set_image_pixmap(_pixmap("red"))
    assert _pixel(item) == QColor("red")


# --------------------------------- hover ---------------------------------- #
def test_hover_enter_sube_el_z(item_en_escena):
    item_en_escena.hoverEnterEvent(QGraphicsSceneHoverEvent())
    assert item_en_escena.z == 1.0
    assert item_en_escena.zValue() == 1.0
    assert item_en_escena.time_line.direction() == QTimeLine.Direction.Forward


def test_hover_leave_baja_el_z_y_revierte_la_animacion(item_en_escena):
    item_en_escena.hoverEnterEvent(QGraphicsSceneHoverEvent())
    item_en_escena.time_line.stop()
    item_en_escena.hoverLeaveEvent(QGraphicsSceneHoverEvent())
    assert item_en_escena.z == 0.0
    assert item_en_escena.time_line.direction() == QTimeLine.Direction.Backward


@pytest.mark.parametrize("frame, escala", [(0, 1.0), (150, 1.5), (30, 1.1)])
def test_set_frame_escala_el_item(item, frame, escala):
    item.set_frame(frame)
    assert item.scale() == pytest.approx(escala)


def test_update_item_position_aplica_el_z(item):
    item.z = 1.0
    item.update_item_position()
    assert item.zValue() == 1.0
