"""Stubs minimos de las UIs generadas por Qt Designer.

Solo se usan si los modulos reales (``Gui_ui``, ``reserv_ui``, ``buscar_ui``)
no se pueden importar (ver ``conftest.py``). Contienen unicamente los widgets
que el codigo de la aplicacion realmente utiliza, con los tipos que se deducen
de como se usan (p. ej. ``obs_txt`` es un QTextEdit porque se llama a
``toPlainText()``).

Si tus UIs reales tienen otros nombres o tipos, los tests que dependan de ellos
usaran los reales automaticamente.
"""
from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDateTimeEdit,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTableWidget,
    QTabWidget,
    QTextEdit,
)

TRABAJOS = ["CORTE $1500", "DEGRADE $3000", "TINTURA $5000", "BARBA"]


class Ui_Dialog:
    """Reemplazo de ``reserv_ui.Ui_Dialog`` (dialogo de reserva)."""

    def setupUi(self, Dialog):
        self.ok_btn = QPushButton("Ok", Dialog)
        self.cancel_btn = QPushButton("Cancel", Dialog)
        self.id_l = QLabel(Dialog)
        self.name_txt = QLineEdit(Dialog)
        self.precio_txt = QLineEdit(Dialog)
        self.obs_txt = QTextEdit(Dialog)
        self.cod_Clie_cmb = QComboBox(Dialog)
        self.cod_Clie_cmb.addItems([str(i) for i in range(6)])
        self.Ico_l = QLabel(Dialog)
        self.reg_date = QDateTimeEdit(Dialog)
        self.work_date = QDateTimeEdit(Dialog)
        self.trab_listW = QListWidget(Dialog)
        for texto in TRABAJOS:
            item = QListWidgetItem(texto)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.trab_listW.addItem(item)


class Ui_Buscar_widget:
    """Reemplazo de ``buscar_ui.Ui_Buscar_widget`` (dialogo de busqueda)."""

    COLUMNAS = ["id", "NOMBRE", "Cod_clie", "fecha", "Trabajos", "precio",
                "Observaciones"]

    def setupUi(self, Widget):
        self.tableWidget = QTableWidget(Widget)
        self.tableWidget.setColumnCount(7)
        self.tableWidget.setHorizontalHeaderLabels(self.COLUMNAS)
        self.buscar_txt = QLineEdit(Widget)
        self.tipodecelda_cmb = QComboBox(Widget)
        self.tipodecelda_cmb.addItems(self.COLUMNAS[1:])
        self.buscar_btn = QPushButton("Buscar", Widget)


class Ui_Form:
    """Reemplazo de ``Gui_ui.Ui_Form`` (ventana principal)."""

    def setupUi(self, Form):
        # Import tardio: necesita que ``sys.path`` ya incluya la raiz del proyecto.
        from pyDrillDown.libs.view import GView

        self.graphicsView = GView(Form)

        self.tabWidget = QTabWidget(Form)
        self.tableWidget = QTableWidget()
        self.tableWidget.setColumnCount(7)
        self.tableWidget_2 = QTableWidget()
        self.tableWidget_2.setColumnCount(4)
        self.tabWidget.addTab(self.tableWidget, "Reservas")
        self.tabWidget.addTab(self.tableWidget_2, "Productos")

        self.nuevo_btn = QPushButton("Nuevo", Form)
        self.modif_btn = QPushButton("Modificar", Form)
        self.elim_btn = QPushButton("Eliminar", Form)
        self.buscar_btn = QPushButton("Buscar", Form)

        self.chk_Todos = QCheckBox("Todos", Form)
        self.dateEdit = QDateEdit(QDate(2026, 11, 11), Form)
        self.View_Table = QCheckBox("Vista", Form)
        self.lineEdit_txt = QLineEdit(Form)

        self.new_btn = QPushButton("Nuevo producto", Form)
        self.modif_btn_2 = QPushButton("Modificar producto", Form)
        self.elim_btn_2 = QPushButton("Eliminar producto", Form)
        self.codigo_txt = QLineEdit(Form)
        self.nombre_txt = QLineEdit(Form)
        self.modelo_txt = QLineEdit(Form)

