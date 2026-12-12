#Run_reserv.py

import re

from buscar_ui import Ui_Buscar_widget



from PySide6.QtWidgets import QDialog, QApplication, QDateTimeEdit, QWidget, QTableWidgetItem, QMessageBox
from PySide6.QtGui import QPixmap, QAction, QKeySequence
from PySide6.QtCore import Qt, QDateTime

from PySide6.QtSql import QSqlDatabase, QSqlQuery, QSqlQueryModel

ROJO = u"background-color: rgb(255, 71, 71);"
VERDE = u"background-color: rgb(71, 255, 71);"


class _Buscar(QDialog):
    """docstring for _Buscar"""
    def __init__(self):
        super(_Buscar, self).__init__()
        self.ui = Ui_Buscar_widget()
        self.ui.setupUi(self)
        self.twparent = None
        self.ui.tableWidget.cellDoubleClicked.connect(self.clickedTW)

        self._accion_intro = QAction("Intro", self)
        self._accion_intro.setShortcut(Qt.Key.Key_Enter)
        self._accion_intro.triggered.connect(self.pre_clickedTW)
        self.addAction(self._accion_intro)

        self.ui.buscar_txt.setStyleSheet(ROJO)

        self.ui.buscar_btn.clicked.connect(self.buscar)

    def pre_clickedTW(self):
        print("\n\n pre_clickedTW::")
        ITEMS = self.ui.tableWidget.selectedItems()
        if not ITEMS:
            return
        print(ITEMS[0], ITEMS[0].row(), ITEMS[0].column())
        self.clickedTW(ITEMS[0].row(), ITEMS[0].column())

    def clickedTW(self, row, col) -> None:
        if not self.twparent:
            msgBox = QMessageBox.information(self, "_Buscar:", 
                        "No se conecto la Tabla origen, ver 'setTableParent(twView)'", 
                        QMessageBox.StandardButton.Ok, QMessageBox.StandardButton.Cancel)
            return
        id_clickeditem = self.findId_fromRow(row)
        self.twparent.selectItem(id_clickeditem)
        ##for i in range(self.twparent.rowCountTW()):
        ##    id = self.twparent.Id_fromRow(i)
        ##    print("\n\n clickedTW", id, id_clickeditem)
        ##    if id:
        ##        if id_clickeditem == id: ## Comparacion entre str.
        ##            self.twparent.selectRowTW(i)#TableWidget()
        ##            return


    def setTableParent(self, gp):
        self.twparent = gp


    def findId_fromRow(self, row:int) -> int:
        return int(self.ui.tableWidget.item(row, 0).text())


    def buscar(self):
        print("\n\nbuscar: ", self.ui.tipodecelda_cmb.currentText(), self.ui.buscar_txt.text())
        self.clearTable()
        query = QSqlQuery()
        sql = "select * FROM Reserv_Clientes WHERE Cod_clie = '{}'".format(self.ui.buscar_txt.text())
        sql1 = "select * FROM Reserv_Clientes WHERE {} = '{}'".format(self.ui.tipodecelda_cmb.currentText(), self.ui.buscar_txt.text())
        sql2 = "select id, {} FROM Reserv_Clientes".format(self.ui.tipodecelda_cmb.currentText())
        
        print("sql", sql2)
        query.exec_(sql2)
        # while q.next():
        #     datos = [q.value(i) for i in range(self.column_CountTW())]
        #     self.NewRow_Table_Widget(datos)

        i = 0
        self.ui.buscar_txt.setStyleSheet(ROJO)## Rojo por defecto
        if not self.ui.buscar_txt.text().upper().strip():
            return
        while query.next():
            id = query.value(0)
            campo_var = str(query.value(1))
            ##find = re.findall("(.*"+self.ui.buscar_txt.text()+".*)", campo_var)
            txt = self.ui.buscar_txt.text().upper().strip()
            reg_exp = re.compile("(.*"+re.escape(txt)+".*)", re.IGNORECASE)
            find = reg_exp.findall(campo_var)
            print("\n\nCeldas", i)
            i += 1
            print("find", find, reg_exp, self.ui.buscar_txt.text().upper().strip())
            print("id, campo_var", id, campo_var)
            if find:
                q = QSqlQuery()
                sql = "select * FROM Reserv_Clientes WHERE id = {}".format(id)
                q.exec_(sql)
                while q.next():
                    datos = [q.value(i) for i in range(self.column_CountTW())]
                    self.NewRow_Table_Widget(datos)

                self.ui.buscar_txt.setStyleSheet(VERDE)
            # else:
            #     self.ui.buscar_txt.setStyleSheet(u"background-color: rgb(255, 71, 71);")
        


    def clearTable(self):
        rows = self.rowCount()
        [self.ui.tableWidget.removeRow(0) for row in range(rows)]



    def column_CountTW(self):
        #self.ui.tableWidget.columnCount()
        return self.ui.tableWidget.columnCount()

    def rowCount(self):
        return self.ui.tableWidget.rowCount()

    def NewRow_Table_Widget(self, datos):
        row = self.rowCount()
        self.ui.tableWidget.insertRow(row)
        #self.ui.tableWidget.verticalHeader().setVisible(False)
        for col in range(self.column_CountTW()):
            item = QTableWidgetItem(str(datos[col]))
            item.setFlags(item.flags()^Qt.ItemIsEditable)
            self.ui.tableWidget.setItem(row, col, item)


if __name__ == "__main__":
    import sys

    app = QApplication(sys.argv)

    w = _Buscar()
    w.show()
    sys.exit(app.exec_())