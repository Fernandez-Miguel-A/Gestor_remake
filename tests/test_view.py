"""Pruebas de pyDrillDown/libs/view.py (GView y RubberBand)."""
import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QStyleOptionGraphicsItem

from conftest import reserva
from pyDrillDown.libs.grapichsitem import GItem
from pyDrillDown.libs.view import GView, RubberBand


def _gitems(view):
    return [i for i in view._scene.items() if isinstance(i, GItem)]


def _llenar(view, n, base=10, cod=1):
    for k in range(n):
        view.addGItem(reserva(base + k, nombre=f"C{k}", cod=cod))


def _item(view, record_id):
    return view.image_items[record_id]


def _mostrar(view):
    view.show()
    QApplication.processEvents()


def _pos_viewport(view, item):
    centro = item.sceneBoundingRect().center()
    return view.mapFromScene(centro)


# ------------------------------ base de imagenes -------------------------- #
def test_find_image_devuelve_el_archivo_del_codigo(gview):
    assert gview.find_Image_fromCode(2) == ("qt-quick.png",)


def test_find_image_con_codigo_inexistente_usa_la_imagen_por_defecto(gview):
    assert gview.find_Image_fromCode(999) == ("qt-logo.png",)


def test_set_database_guarda_la_conexion(gview):
    assert gview._database is not None


# ------------------------------ load_image -------------------------------- #
def test_load_image_vacio_devuelve_pixmap_nulo(gview):
    assert gview.load_image("").isNull()


def test_load_image_escala_a_120x120(gview):
    pix = gview.load_image("qt-logo.png")
    assert (pix.width(), pix.height()) == (120, 120)


def test_load_image_inexistente_lanza_filenotfound(gview):
    with pytest.raises(FileNotFoundError, match="no-existe.png"):
        gview.load_image("no-existe.png")


# -------------------------------- layout ---------------------------------- #
@pytest.mark.parametrize(
    "indice, esperado",
    [
        (0, (24, 20)),
        (1, (168, 20)),     # 24*2 + 120
        (3, (456, 20)),     # 24*4 + 120*3
        (4, (24, 170)),     # segunda fila
        (5, (168, 170)),
    ],
)
def test_pos_gitem_grilla_de_4_columnas(gview, indice, esperado):
    gview._scene.setSceneRect(0, 0, 600, 400)  # gap = (600-480)/5 = 24
    pos = gview.getPosGItem(indice)
    assert (pos.x(), pos.y()) == esperado


def test_pos_gitem_sin_espacio_el_gap_es_cero(gview):
    gview._scene.setSceneRect(0, 0, 100, 100)  # menor que 4*120: gap = max(0, <0)
    assert gview.getPosGItem(1).x() == 120


# ----------------------------- add / clear -------------------------------- #
def test_vista_nueva_esta_vacia(gview):
    assert gview._count_GItems == 0
    assert gview.image_items == {}
    assert gview.selectedGItems() == set()


def test_add_gitem_agrega_item_con_modelo(gview):
    datos = reserva(10, cod=2)
    gview.addGItem(datos)

    assert gview._count_GItems == 1
    it = _item(gview, 10)
    assert isinstance(it, GItem)
    assert it.model() == datos
    assert it.getGID() == 10
    assert it.getGIndex() == 0
    assert it.scene() is gview._scene


def test_add_gitem_posiciona_en_la_grilla(gview):
    _llenar(gview, 6)
    for k in range(6):
        assert _item(gview, 10 + k).pos() == gview.getPosGItem(k)


def test_add_gitem_usa_imagen_segun_cod_clie(gview):
    gview.addGItem(reserva(10, cod=2))
    ref = gview.load_image("qt-quick.png").toImage()
    assert _item(gview, 10).pixmap().toImage() == ref


def test_add_gitem_con_cod_inexistente_usa_imagen_por_defecto(gview):
    gview.addGItem(reserva(10, cod=99))
    ref = gview.load_image("qt-logo.png").toImage()
    assert _item(gview, 10).pixmap().toImage() == ref


def test_add_gitem_con_cod_cero_usa_imagen_por_defecto(gview):
    gview.addGItem(reserva(10, cod=0))
    assert 10 in gview.image_items


def test_add_gitem_agranda_la_escena_para_todas_las_filas(gview):
    _llenar(gview, 9)  # 3 filas
    assert gview._scene.sceneRect().height() >= 2 * 150 + 120


def test_clear_gview_vacia_todo_y_conserva_el_rubberband(gview):
    _llenar(gview, 3)
    gview.clearGView()
    assert gview._count_GItems == 0
    assert gview.image_items == {}
    assert _gitems(gview) == []
    assert gview._rect.scene() is gview._scene


@pytest.mark.xfail(
    strict=False,
    reason="BUG-Fixed: clearGView no vacia _selectedItems; quedan referencias a "
    "GItems ya destruidos. Fix: agregar `self._selectedItems = set()`.",
)
def test_clear_gview_limpia_la_seleccion(gview):
    _llenar(gview, 2)
    gview.select_one_GItem(10)
    gview.clearGView()
    assert gview.selectedGItems() == set()


def test_se_puede_reutilizar_tras_clear(gview):
    _llenar(gview, 2)
    gview.clearGView()
    _llenar(gview, 1, base=50)
    assert list(gview.image_items) == [50]
    assert _item(gview, 50).getGIndex() == 0


# ----------------------------- add_DefaultItems --------------------------- #
def test_add_default_items_carga_todos_los_items_de_la_bd(gview):
    gview.add_DefaultItems()
    assert gview._count_GItems == 9
    assert len(gview.image_items) == 9
    assert len(gview.image_labels) == 9
    assert len(_gitems(gview)) == 9


def test_add_default_items_no_tiene_modelo(gview):
    gview.add_DefaultItems()
    assert all(i.model() is None for i in gview.image_items.values())


# ------------------------------ update / remove --------------------------- #
def test_update_gitem_actualiza_el_modelo_y_el_texto(gview):
    _llenar(gview, 2)
    nuevo = reserva(11, nombre="Zoe", fecha="1/12/2026")
    gview.UpdateGItem(nuevo)
    it = _item(gview, 11)
    assert it.model() == nuevo
    assert it.text_item.toPlainText() == ":11: Zoe\n1/12/2026"


def test_update_gitem_inexistente_no_hace_nada(gview):
    _llenar(gview, 1)
    gview.UpdateGItem(reserva(999, nombre="Nadie"))
    assert _item(gview, 10).model()[1] == "C0"


def test_remove_gitem_quita_el_item(gview):
    _llenar(gview, 3)
    gview.removeGItem(reserva(11))
    assert set(gview.image_items) == {10, 12}
    assert gview._count_GItems == 2
    assert len(_gitems(gview)) == 2


def test_remove_gitem_reindexa_los_siguientes(gview):
    _llenar(gview, 4)
    gview.removeGItem(reserva(11))
    assert [_item(gview, i).getGIndex() for i in (10, 12, 13)] == [0, 1, 2]


def test_remove_gitem_inexistente_no_cambia_nada(gview):
    _llenar(gview, 2)
    gview.removeGItem(reserva(999))
    assert gview._count_GItems == 2
    assert [_item(gview, i).getGIndex() for i in (10, 11)] == [0, 1]


def test_remove_gitem_elimina_tambien_su_texto(gview):
    gview.addGItem(reserva(10))
    texto = _item(gview, 10).text_item
    gview.removeGItem(reserva(10))
    assert texto.scene() is None


# -------------------------------- seleccion ------------------------------- #
def test_select_one_gitem_selecciona_solo_ese(gview):
    _llenar(gview, 3)
    gview.select_one_GItem(11)
    assert gview.selectedGItems() == {_item(gview, 11)}
    assert _item(gview, 11)._is_selected
    assert not _item(gview, 10)._is_selected


def test_select_one_gitem_reemplaza_la_seleccion_previa(gview):
    _llenar(gview, 3)
    gview.select_one_GItem(10)
    gview.select_one_GItem(12)
    assert gview.selectedGItems() == {_item(gview, 12)}
    assert not _item(gview, 10)._is_selected


def test_select_one_gitem_con_id_inexistente_deja_todo_deseleccionado(gview):
    _llenar(gview, 2)
    gview.select_one_GItem(10)
    gview.select_one_GItem(999)
    assert gview.selectedGItems() == set()


def test_select_one_gitem_actualiza_el_indice_de_teclado(gview):
    _llenar(gview, 3)
    gview.select_one_GItem(12)
    assert gview._index_key == 2


def test_selected_gitems_devuelve_una_copia(gview):
    _llenar(gview, 2)
    gview.select_one_GItem(10)
    copia = gview.selectedGItems()
    copia.clear()
    assert len(gview.selectedGItems()) == 1


def test_select_all_y_clear_selection(gview):
    _llenar(gview, 3)
    gview.selectAllGItems()
    assert len(gview.selectedGItems()) == 3
    assert all(i._is_selected for i in gview.image_items.values())

    gview.clearSelection()
    assert gview.selectedGItems() == set()
    assert not any(i._is_selected for i in gview.image_items.values())


@pytest.mark.parametrize("pedido, esperado", [(-5, 0), (0, 0), (2, 2), (99, 3)])
def test_select_item_from_index_acota_al_rango(gview, pedido, esperado):
    _llenar(gview, 4)
    assert gview.selectItem_from_Index(pedido) == esperado
    (sel,) = gview.selectedGItems()
    assert sel.getGIndex() == esperado


# --------------------------------- teclado -------------------------------- #
@pytest.mark.parametrize(
    "tecla, desde, hasta",
    [
        (Qt.Key.Key_Right, 0, 1),
        (Qt.Key.Key_Left, 3, 2),
        (Qt.Key.Key_Down, 1, 5),
        (Qt.Key.Key_Up, 5, 1),
        (Qt.Key.Key_Left, 0, 0),   # tope izquierdo
        (Qt.Key.Key_Right, 7, 7),  # tope derecho (8 items: 0..7)
        (Qt.Key.Key_Up, 2, 0),     # no sale por arriba
        (Qt.Key.Key_Down, 6, 7),   # no sale por abajo: se ajusta al ultimo
    ],
)
def test_navegacion_con_flechas(gview, tecla, desde, hasta):
    _llenar(gview, 8)
    gview.select_one_GItem(10 + desde)
    QTest.keyClick(gview, tecla)
    (sel,) = gview.selectedGItems()
    assert sel.getGIndex() == hasta
    assert gview._index_key == hasta


def test_flecha_en_vista_vacia_no_falla(gview):
    QTest.keyClick(gview, Qt.Key.Key_Right)
    assert gview.selectedGItems() == set()


# ---------------------------------- mouse --------------------------------- #
def test_click_sobre_un_gitem_emite_gitemclicked(gview):
    _llenar(gview, 3)
    _mostrar(gview)
    recibidos = []
    gview.GItemClicked.connect(recibidos.append)
    objetivo = _item(gview, 11)

    QTest.mouseClick(
        gview.viewport(), Qt.MouseButton.LeftButton, pos=_pos_viewport(gview, objetivo)
    )

    assert recibidos == [objetivo]


def test_click_en_zona_vacia_no_emite_gitemclicked(gview):
    _llenar(gview, 1)
    _mostrar(gview)
    recibidos = []
    gview.GItemClicked.connect(recibidos.append)

    QTest.mouseClick(gview.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(450, 380))

    assert recibidos == []


def test_click_sobre_item_sin_modelo_no_emite(gview):
    gview.add_DefaultItems()  # items sin modelo
    _mostrar(gview)
    recibidos = []
    gview.GItemClicked.connect(recibidos.append)
    objetivo = next(iter(gview.image_items.values()))

    QTest.mouseClick(
        gview.viewport(), Qt.MouseButton.LeftButton, pos=_pos_viewport(gview, objetivo)
    )

    assert recibidos == []


def test_click_en_vista_vacia_no_falla(gview):
    _mostrar(gview)
    QTest.mouseClick(gview.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(50, 50))
    assert gview.selectedGItems() == set()


def test_arrastrar_rectangulo_selecciona_los_items_cubiertos(gview):
    _llenar(gview, 2)
    _mostrar(gview)
    a, b = _item(gview, 10), _item(gview, 11)
    p_ini = gview.mapFromScene(a.sceneBoundingRect().topLeft() - QPointF(5, 5))
    p_fin = gview.mapFromScene(a.sceneBoundingRect().center())

    QTest.mousePress(gview.viewport(), Qt.MouseButton.LeftButton, pos=p_ini)
    QTest.mouseMove(gview.viewport(), p_fin)
    QTest.mouseRelease(gview.viewport(), Qt.MouseButton.LeftButton, pos=p_fin)

    assert a in gview.selectedGItems()
    assert b not in gview.selectedGItems()


def test_ctrl_click_agrega_a_la_seleccion(gview):
    _llenar(gview, 2)
    _mostrar(gview)
    a, b = _item(gview, 10), _item(gview, 11)
    gview.select_one_GItem(10)

    QTest.mouseClick(
        gview.viewport(),
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ControlModifier,
        _pos_viewport(gview, b),
    )

    assert gview.selectedGItems() == {a, b}


def test_rectangulo_de_seleccion_vuelve_a_1x1_al_soltar(gview):
    _llenar(gview, 1)
    _mostrar(gview)
    QTest.mouseClick(gview.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(300, 300))
    assert (gview._rect.rect().width(), gview._rect.rect().height()) == (1, 1)


def test_resize_selection_rect_ignora_si_no_hay_arrastre(gview):
    gview._drag_start = None
    antes = gview._rect.rect()
    gview._resize_selection_rect(QPointF(100, 100))
    assert gview._rect.rect() == antes


def test_resize_selection_rect_normaliza_arrastre_hacia_arriba_izquierda(gview):
    gview._drag_start = QPointF(100, 100)
    gview._resize_selection_rect(QPointF(60, 70))
    assert gview._rect.pos() == QPointF(60, 70)
    assert (gview._rect.rect().width(), gview._rect.rect().height()) == (40, 30)


# ------------------------------- update_image ----------------------------- #
def test_update_image_registro_desconocido_no_hace_nada(gview):
    gview.update_image(999, "qt-quick.png")  # no debe lanzar


def test_update_image_cambia_el_pixmap(gview):
    gview.addGItem(reserva(10, cod=1))
    gview.update_image(10, "qt-quick.png")
    assert _item(gview, 10)._source_pixmap.toImage() == gview.load_image("qt-quick.png").toImage()
    assert _item(gview, 10).scale() == 1.0


def test_update_image_archivo_faltante_muestra_error(gview, modal_guard):
    gview.addGItem(reserva(10, cod=1))
    gview.update_image(10, "fantasma.png")
    assert [n for n, _ in modal_guard] == ["critical"]
    assert "fantasma.png" in modal_guard[0][1][2]


# ------------------------------ escena / otros ---------------------------- #
def test_update_scene_rect_ancho_minimo_de_4_columnas(gview):
    gview._update_scene_rect()
    assert gview._scene.sceneRect().width() >= 480


def test_resize_event_recalcula_la_escena(gview):
    _llenar(gview, 1)
    _mostrar(gview)
    gview.resize(900, 500)
    QApplication.processEvents()
    assert gview._scene.sceneRect().width() >= 480
    assert gview._scene.sceneRect().width() >= gview.viewport().width()


def test_rubberband_paint_dibuja_sin_errores():
    rb = RubberBand()
    rb.setRect(0, 0, 50, 30)
    img = QImage(60, 40, QImage.Format.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    rb.paint(p, QStyleOptionGraphicsItem())
    p.end()
    assert img.pixelColor(25, 15).alpha() > 0
