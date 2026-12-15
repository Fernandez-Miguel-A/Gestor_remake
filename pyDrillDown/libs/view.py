import sqlite3
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, Qt, Signal, QSizeF, QEvent
from PySide6.QtGui import QColor, QLinearGradient, QPixmap, QBrush, QPen, QMouseEvent, QCursor
from PySide6.QtWidgets import QApplication 
from PySide6.QtWidgets import (
    QGraphicsScene,
    QGraphicsTextItem,
    QGraphicsView,
    QMessageBox,
    QGraphicsRectItem
)

from .grapichsitem import GItem


IMAGE_DIRECTORY = Path(__file__).resolve().parent / "../images"

class RubberBand(QGraphicsRectItem):
    def __init__(self, parent= None):
        super().__init__(parent)
    def paint(self, painter, opt, w=None):
        painter.save()
        painter.setOpacity(0.6)     ## Rectangulo con Opacidad al %60.
        painter.setPen(QPen(QColor(0, 120, 215)))
        painter.setBrush(QBrush(QColor(170, 204, 238)))
        painter.drawRoundedRect(self.rect(), 5, 5)
        painter.restore()


class GView(QGraphicsView):
    GItemPressed = Signal(GItem)
    GItemClicked = Signal(GItem)
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._database = None
        self._count_GItems = 0
        self._rect = RubberBand()
        self._rect.setRect(0, 0, 1, 1)
        self._rect.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self._rect.setZValue(10)
        self._drag_start = None
        self._drag_current = None
        self._selectedItems: set[GItem] = set()
        self._selection_anchor_items: set[GItem] = set()
        self._toggle_selection = False
        self._index_key = 0
        self._scene = QGraphicsScene(self)
        self._scene.addItem(self._rect)
        self._scene.setSceneRect(0, 0, 160, 90)
        self.setScene(self._scene)
        self.image_items: dict[int, GItem] = {}
        self.image_labels: dict[int, QGraphicsTextItem] = {} ## solo disponible para testear cuando se invoca a self.add_DefaultItems()

        #self.setFixedSize(470, 370)

        gradient = QLinearGradient(QPointF(0, 0), QPointF(0, 370))
        gradient.setColorAt(0, QColor("#868482"))
        gradient.setColorAt(1, QColor("#5d5b59"))
        self.setBackgroundBrush(gradient)
 


        
    def set_database(self, database: sqlite3.Connection) -> None:
        self._database = database

    def find_Image_fromCode(self, cod_clie: int) -> tuple:
        sql = f"SELECT fileName FROM images WHERE itemid = {cod_clie}"
        data = self._database.execute(sql)
        one = data.fetchone()
        if not one:
            d = self._database.execute("SELECT fileName FROM images WHERE itemid = 0")
            one = d.fetchone()
        return one

    def getPosGItem(self, index) -> QPointF:
        image_width = 120
        column_count = 4
        top_margin = 20
        gap = max(
            0,
            (self._scene.sceneRect().width() - column_count * image_width)
            / (column_count + 1),
        )
        column = index % column_count
        x = gap * (column + 1) + image_width * column
        y = (index // column_count) * 150 + top_margin
        return QPointF(x, y)

    def _layout_items(self) -> None:
        for image in self.image_items.values():
            index = image.getGIndex()
            if index is None:
                continue
            position = self.getPosGItem(index)
            image.setPos(position)
            label = self.image_labels.get(image.getGID())
            if label is not None:
                label.setPos(
                    position
                    + QPointF((120 - label.boundingRect().width()) / 2, 120.0)
                )

    def _update_scene_rect(self) -> None:
        top_margin = 55
        width = max(self.viewport().width(), 4 * 120)
        row_count = (len(self.image_items) + 3) // 4
        label_height = max(
            (label.boundingRect().height() for label in self.image_labels.values()),
            default=0,
        )
        content_height = (
            (row_count - 1) * 150 + 120 + label_height + 20 + top_margin
            if row_count
            else 0
        )
        height = max(self.viewport().height(), content_height)
        self._scene.setSceneRect(0, 0, width, height)
        self._layout_items()

    def add_DefaultItems(self) -> None:
        rows = self._database.execute(
            """
            SELECT items.id, images.fileName, items.itemtype
            FROM items
            JOIN images ON images.itemid = items.imagefile
            ORDER BY items.id
            """
        ).fetchall()

        for index, (record_id, filename, item_type) in enumerate(rows):
            print(f"Adding item {record_id}: {filename} ({item_type}), index: {index}")
            p = self.getPosGItem(index)
            pixmap = self.load_image(filename)
            image = GItem(record_id, pixmap)
            image.setGID(index)
            image.setGIndex(index)
            image.setPos(p)
            image.set_model(None)
            self._scene.addItem(image)
            self.image_items[record_id] = image

            label = QGraphicsTextItem(item_type)
            label.setDefaultTextColor(QColor("#d7d6d5"))
            label.setPos(
                p
                + QPointF((120 - label.boundingRect().width()) / 2, 120.0)
            )
            self._scene.addItem(label)
            self.image_labels[record_id] = label
        self._count_GItems = len(rows)
        self._update_scene_rect()

    def addGItem(self, data) -> None:
        row = self._database.execute(
            f"""
            SELECT items.id, images.fileName
            FROM items
            JOIN images ON images.itemid = items.imagefile
            WHERE items.imagefile == {data[2]}
            ORDER BY items.id
            """
        ).fetchone()
        #if not row: ## cod_clie: (5) o otro
        #    return

        if not row:
            defaultImage = self._database.execute(
                """
                SELECT items.id, images.fileName
                FROM items
                JOIN images ON images.itemid = items.imagefile
                WHERE items.imagefile == 0
                ORDER BY items.id
                """
            ).fetchone() ## cargo la Imagen por defecto, la imagen 'Qt-def'
            record_id, filename = data[0], defaultImage[1] ## 'id', 'pixmap vacio'
        else:
            record_id, filename = data[0], row[1]

        ##print(f"__addGItem() {record_id}, {filename} index: {self._count_GItems}")
        p = self.getPosGItem(self._count_GItems)
        pixmap = self.load_image(filename)
        image = GItem(record_id, pixmap)
        #image.setGID(data[0])       ## 'id'
        image.setGIndex(self._count_GItems)   ## 'index'
        image.setPos(p)
        image.set_model(data)
        self._scene.addItem(image)
        self.image_items[record_id] = image

        self._count_GItems += 1
        self._update_scene_rect()

    def UpdateGItem(self, datos) -> None:
        print("UpdateGItem:", datos)
        r = datos[0]
        for item in self._scene.items():
            #print("\n\nGItem:", item, item.getGID(), r)
            if isinstance(item, GItem) and item.getGID() == r:
                item.set_model(datos)
                tup_filename = self.find_Image_fromCode(datos[2])
                if tup_filename:
                    self.update_image(datos[0], tup_filename[0])  # imagen
                return

    def clearGView(self) -> None:
        self._scene.removeItem(self._rect)
        self._selectedItems.clear()
        self._scene.clear()
        self.image_items.clear()
        self.image_labels.clear()
        self._count_GItems = 0
        self._scene.addItem(self._rect)

    def removeGItem(self, datos) -> None:
        r = datos[0]
        index2 = None
        for item in self._scene.items():
            if isinstance(item, GItem) and item.getGID() == r:
                index2 = item.getGIndex()
                if item.text_item is not None:
                    self._scene.removeItem(item.text_item)
                self.image_items.pop(item.getGID(), None)
                label = self.image_labels.pop(item.getGID(), None)
                if label is not None:
                    self._scene.removeItem(label)
                self._scene.removeItem(item)
                self._selectedItems.discard(item)
                self._count_GItems -= 1
                break  

        for item in self._scene.items():
            if (
                isinstance(item, GItem)
                and index2 is not None
                and item.getGIndex() > index2
            ):
                item.setGIndex(item.getGIndex() - 1)
        self._update_scene_rect()


    def load_image(self, filename: str) -> QPixmap:
        if filename == "":
            return QPixmap()
        image_path = IMAGE_DIRECTORY / filename
        pixmap = QPixmap(str(image_path))
        if pixmap.isNull():
            raise FileNotFoundError(f"Unable to load image: {image_path}")
        return pixmap.scaled(
            120,
            120,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

    def PrintSelectedGItems(self):
        print("PrintSelectedGItems:")
        [print(f"\ndatos: {item.getGID()}, {item.model()}\n") for item in self._selectedItems]

    def selectedGItems(self) -> list:
        return self._selectedItems.copy()

    def selectAllGItems(self) -> None:
        self._selectedItems = set()
        for item in self._scene.items():
            if isinstance(item, GItem):
                item.set_selected(True)
                self._selectedItems.add(item)

    def clearSelection(self) -> None:
        [item.set_selected(False) for item in self._scene.items() if isinstance(item, GItem)]  ## Hay una Posible optimizacion, Ahora PENDIENTE.
        self._selectedItems = set()

    def _update_selected_items(self) -> None:
        selection_rect = self._rect.sceneBoundingRect()
        intersecting_items = {
            item
            for item in self._scene.items(
                selection_rect,
                Qt.ItemSelectionMode.IntersectsItemShape,
            )
            if isinstance(item, GItem)
        }
        self._selectedItems = (
            self._selection_anchor_items ^ intersecting_items
            if self._toggle_selection
            else intersecting_items
        )
        #self._selectedItems = [
        #    item for item in self.image_items.values() if item in selected_items
        #]
        #selected_items = set(self._selectedItems)
        for __Gitem in self.image_items.values():  ## Asi, o "self._scene.items()"
            __Gitem.set_selected(__Gitem in self._selectedItems)

        try:
            if __Gitem:
                item = __Gitem ## Tomo cualquier GItem
                self._index_key = item.getGIndex()
            else:
                self._index_key = 0
        except NameError as e:
            ### Ignoro el elemento
            pass
        except AttributeError as e:
            ### Ignoro el elemento
            pass
        
    
    def resizeEvent(self, event) -> None:
        self._update_scene_rect()
        super().resizeEvent(event)

    def _resize_selection_rect(self, current: QPointF) -> None:
        if self._drag_start is None:
            return
        width = current.x() - self._drag_start.x()
        drag_height = current.y() - self._drag_start.y()
        height_direction = -1 if drag_height < 0 else 1
        height = height_direction * max(
            1,
            abs(drag_height),
        )
        left = min(self._drag_start.x(), self._drag_start.x() + width)
        top = min(self._drag_start.y(), self._drag_start.y() + height)
        self._rect.setRect(0, 0, abs(width), abs(height))
        self._rect.setPos(left, top)
        self._update_selected_items()

    def selectItem_from_Index(self, i: int) -> int:
        if i < 0:
            i = 0
        elif i >= self._count_GItems:
            i = self._count_GItems -1
        for item in self._scene.items():
            if isinstance(item, GItem) and item.getGIndex() == i:
                item.set_selected(True)
                self._selectedItems = { item }
                return i
        return i

    def select_one_GItem(self, ID: int) -> None:
        self.clearSelection()
        for item in self._scene.items():
            if isinstance(item, GItem) and item.getGID() == ID:
                item.set_selected(True)
                self._index_key = item.getGIndex()
                self._selectedItems = { item }
                return

    def keyPressEvent(self, event) -> None:
        #if event.key() == Qt.Key.Key_Escape:
        #    self.clearSelections()
        #    event.accept()
        #    return
        if event.key() == Qt.Key.Key_Up:
            self._index_key -= 4
            self.clearSelection()
            self._index_key = self.selectItem_from_Index(self._index_key)
            event.accept()
            return
        elif event.key() == Qt.Key.Key_Down:
            self._index_key += 4
            self.clearSelection()
            self._index_key = self.selectItem_from_Index(self._index_key)
            event.accept()
            return
        elif event.key() == Qt.Key.Key_Left:
            self._index_key -= 1
            self.clearSelection()
            self._index_key = self.selectItem_from_Index(self._index_key)
            event.accept()
            return
        elif event.key() == Qt.Key.Key_Right:
            self._index_key += 1
            self.clearSelection()
            self._index_key = self.selectItem_from_Index(self._index_key)
            event.accept()
            return

        if event.key() in (Qt.Key.Key_PageDown, Qt.Key.Key_PageUp):
            if self._drag_start is None:
                page_delta = self.verticalScrollBar().pageStep()
                if event.key() == Qt.Key.Key_PageDown:
                    self.verticalScrollBar().setValue(
                        self.verticalScrollBar().value() + page_delta
                    )
                else:
                    self.verticalScrollBar().setValue(
                        self.verticalScrollBar().value() - page_delta
                    )

                mouse_position = self.viewport().mapFromGlobal(QCursor.pos())
                self._drag_current = self.mapToScene(mouse_position)
                ## super().keyPressEvent(event)
                self._resize_selection_rect(self._drag_current)
                
                event.accept()
                return

            super().keyPressEvent(event)
            mouse_position = self.viewport().mapFromGlobal(QCursor.pos())
            self._drag_current = self.mapToScene(mouse_position)
            self._resize_selection_rect(self._drag_current)
            event.accept()
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._toggle_selection = bool(
                            event.modifiers() & Qt.KeyboardModifier.ControlModifier
                        )
            self._selection_anchor_items = (
                self._selectedItems if self._toggle_selection else set()
            )
            self._drag_start = self.mapToScene(event.position().toPoint())
            self._drag_current = self._drag_start
            self._rect.setPos(self._drag_start)
            self._rect.setRect(0, 0, 1, 1)
            self._update_selected_items()
        super().mousePressEvent(event)
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus(Qt.FocusReason.MouseFocusReason)

    def mouseMoveEvent(self, event) -> None:
        ###print("mouseMoveEvent")
        if self._drag_start is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self._toggle_selection = bool(
                            event.modifiers() & Qt.KeyboardModifier.ControlModifier
                        )  ## Aqui Previene que se Propage Ctrl mas alla de lo que debe.
            if not self._toggle_selection:
                self._selection_anchor_items.clear()
            self._drag_current = self.mapToScene(event.position().toPoint())
            self._resize_selection_rect(self._drag_current)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._update_selected_items()
            ## self.PrintSelectedGItems()
        toggle_selection = self._toggle_selection
        self._drag_start = None
        self._drag_current = None
        self._toggle_selection = False
        self._selection_anchor_items.clear()
        if toggle_selection:
            self._rect.setRect(0, 0, 1, 1)
            super().mouseReleaseEvent(event)
            return
        item = next(
            (
                item
                for item in self.items(event.position().toPoint())
                if item is not self._rect
            ),
            None,
        )
        self._rect.setRect(0, 0, 1, 1)
        if isinstance(item, GItem):
            model = item.model()
            if model is not None:
                self.GItemClicked.emit(item)
                super().mouseReleaseEvent(event)
                return ## GItem creados con addGItem()
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event) -> None:
        if (
            self._drag_start is not None
            and self._drag_current is not None
            and event.angleDelta().y()
        ):
            super().wheelEvent(event)
            ### mouse_position = self.viewport().mapFromGlobal(QCursor.pos())
            ### self._drag_current = self.mapToScene(mouse_position)
            self._drag_current = self.mapToScene(event.position().toPoint())
            self._resize_selection_rect(self._drag_current)
            return
        super().wheelEvent(event)


    def update_image(self, record_id: int, filename: str) -> None:
        image = self.image_items.get(record_id)
        if image is None:
            return
        try:
            pixmap = self.load_image(filename)
        except FileNotFoundError as error:
            QMessageBox.critical(self, "Image error", str(error))
            return
        image.set_image_pixmap(pixmap)
        image.setTransformOriginPoint(image.boundingRect().center())
        image.setScale(1.0)
