#Run_reserv.py

import re

from reserv_ui import Ui_Dialog



from PySide6.QtWidgets import QDialog, QApplication, QDateTimeEdit, QMessageBox
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt, QDateTime, Signal

from PySide6.QtSql import QSqlDatabase, QSqlQuery, QSqlQueryModel


# class ClassName(Ui_Dialog, QDialog):
#     """docstring for ClassName"""
#     def __init__(self):
#         super(ClassName, self).__init__()
#         super(ClassName, self).setupUi(self)
#         self.arg = None

class obj_tmp:
    def find_Image_fromCode(self, x):
        return None


class Reserv(QDialog):
    """docstring for Reserv"""
    NEW, MODIF, DEL = range(3)
    imageChanged = Signal(int, str)
    def __init__(self, view=None, data= None, tipo=NEW):
        super(Reserv, self).__init__()
        self.ui = Ui_Dialog()
        self.ui.setupUi(self)
        self.arg =  data if data else (None, "Maria", 0, "7/04/2024", "", "", "")
        #self.arg = (None, "Maria", "3", "7/04/2024", "DEGRADE", "$3000", "")
        self.arg2_tipe = tipo
        self.view = view if view else obj_tmp()

        if self.arg2_tipe == self.NEW:
            self.ui.ok_btn.setText("Ok")#Nuevo
            self.ui.ok_btn.clicked.connect(self.accept)
        elif self.arg2_tipe == self.MODIF:
            self.ui.ok_btn.setText("Modif")#Modificar
            self.ui.ok_btn.clicked.connect(self.Confirm)
        elif self.arg2_tipe == self.DEL:
            self.ui.ok_btn.setText("Borrar")#Eliminar
            self.ui.ok_btn.clicked.connect(self.Confirm)

        self.ui.cancel_btn.clicked.connect(self.reject)

        ##self.ui.trab_listW.clicked.connect(lambda x: self.function("adsdas"))
        #self.ui.trab_listW.itemClicked.connect(self.trabajos_act)
        self.ui.trab_listW.itemDoubleClicked.connect(self.trabajos_act)
        self.ui.trab_listW.itemChanged.connect(self.Precios)#itemChanged, itemActivated
        #self.ui.cod_Clie_cmb.currentIndexChanged.connect(self.load_Ico)

        self.load_DefaultData()
        self.Precios()

    def setView(self, w):
        self.view = w

    def load_DefaultData(self):
        self.ui.id_l.setText(f":{self.arg[0]}:" if self.arg[0] != None else ":ID:")# campo ID
        self.ui.name_txt.setText(self.arg[1])## ok + str(self.arg[0])
        self.ui.precio_txt.setText(self.arg[5])
        self.ui.obs_txt.setText(self.arg[6])

        if self.arg2_tipe == self.DEL:
            self.ui.name_txt.setEnabled(False)#1
            self.ui.precio_txt.setEnabled(False)#5
            self.ui.obs_txt.setEnabled(False)#6


        for o in self.arg[4].split("|"):
            print(":: ::", o)
            nombre = re.sub(r"(\s|_)*\$\d+\s*$", "", o).strip()
            if not nombre:
                continue
            if not re.search(r"\$\d+\s*$", o): # si el trabajo NO tiene precio lo IGNORO.
                continue
            # "OPERACION\s+\$\d+" (el PRECIO es ESTRICTO)
            patron = rf"^{re.escape(nombre)}\s+(\$\d+)\s*$"
            print("::load_DefaultData::", nombre, patron)
            trbs = self.ui.trab_listW.findItems(patron, Qt.MatchRegularExpression)#### MatchExactly, MatchRegularExpression
            if trbs:
                trb = trbs[0]
                trb.setCheckState(Qt.Checked)
            else:
                QMessageBox.information(None, "Informacion", f"Parece que en esta reservacion hay trabajos que NO admite esta aplicacion.\n vease: {nombre}")

        if self.arg2_tipe == self.DEL:
            self.ui.trab_listW.setEnabled(False)#4

        if self.arg[2] != None:
            if self.arg[2] != 0:
                #self.ui.cod_Clie_cmb.insertItem(self.ui.cod_Clie_cmb.count(), self.arg[2])
                self.ui.cod_Clie_cmb.setCurrentText(str(self.arg[2]))

            self.load_infoClie(self.arg[2])##Ico_l
            self.ui.cod_Clie_cmb.currentTextChanged.connect(self.load_infoClie)


        datetime = QDateTime.fromString(self.arg[3], "d/M/yyyy")
        ##self.ui.obs_txt.setText(str(datetime))##mostrar el datetime cargado en crudo
        self.ui.work_date.setDateTime(datetime)


        if self.arg2_tipe == self.DEL:
            self.ui.cod_Clie_cmb.setEnabled(False)#2
            self.ui.work_date.setEnabled(False)#3

    def load_infoClie(self, s: str) -> None:
        cod_clie = int(s)
        ##cod_clie == self.arg[2]
        print("\n\n\n load_Ico(cod_clie):", cod_clie)
        if cod_clie == 0 or not self.view:
            if not self.view:
                print("\n ¡Imposible acceder a la Base de Datos de Imagenes!\n ¡self.view NO Inicializado!")
            self.ui.Ico_l.setPixmap(QPixmap())
            self.ui.reg_date.setDateTime(QDateTime.fromString("1/01/2000", "d/M/yyyy"))
            self.ui.name_txt.setText(self.arg[1])
            self.ui.reg_date.setStyleSheet("color: rgb(255, 71, 71);")
            self.ui.Ico_l.setStyleSheet("background-color: rgb(255, 123, 242);")
            return
        ##q = QSqlQuery()
        ##sql = "SELECT path, fecha FROM Reserv_data WHERE Cod_clie = '%s' "%(cod_clie)### self.ui.cod_Clie_cmb.currentIndex()
        ##_sql = "SELECT imagefile FROM items WHERE imagefile = ?"
        p = self.view.find_Image_fromCode(cod_clie)
        ##q.exec_(sql)
        if p:
            path = p[0]
            q = QSqlQuery()
            q.exec(f"SELECT Cod_clie, nombre, fecha FROM Clientes WHERE Cod_clie = {cod_clie}") ## aqui::
            if q.next():
                nombre = q.value(1)
                fecha = q.value(2)
                print(f"QSqlQuery::exitoso nombre: {nombre}, fecha: {fecha}")
                self.ui.reg_date.setStyleSheet("")
                self.ui.name_txt.setEnabled(False)
            else:
                nombre = self.arg[1] ## Nombre 
                fecha = "1/01/2000"  ## Cuidado estoy estableciendo un valor por defecto a un cod_clie dado.
                print(f"QSqlQuery::fallido nombre: {nombre}, fecha: {fecha}")
                self.ui.reg_date.setStyleSheet("color: rgb(255, 71, 71);")
                self.ui.name_txt.setEnabled(self.arg2_tipe != self.DEL)

            pix = self.view.load_image(path)
            self.ui.Ico_l.setPixmap(pix.scaled(120, 100))

            datetime = QDateTime.fromString(fecha, "d/M/yyyy")
            self.ui.reg_date.setDateTime(datetime)
            self.ui.Ico_l.setStyleSheet("")
            self.ui.name_txt.setText(nombre)

        else:  ## No se encontro el cod_clie solicitado
            self.ui.Ico_l.setPixmap(QPixmap())
            self.ui.reg_date.setDateTime(QDateTime.fromString("1/01/2000", "d/M/yyyy"))
            self.ui.name_txt.setText(self.arg[1])
            self.ui.reg_date.setStyleSheet("color: rgb(255, 71, 71);")
            self.ui.Ico_l.setStyleSheet("background-color: rgb(255, 123, 242);")
            self.ui.name_txt.setEnabled(self.arg2_tipe != self.DEL)
            return


    def function(self, name_item):#añade un nuevo ListWIdem
        print(name_item)
        self.ui.trab_listW.addItem(name_item)   #Nuevo ListWidgetItem
        #self.ui.name_txt.setText(name_item)

        trb = self.ui.trab_listW.item(self.ui.trab_listW.count()-1)
        trb.setCheckState(Qt.Unchecked)

    def trabajos_act(self, trb):
        ##self.function("adsaasd")
        #self.ui.name_txt.setText(trb.text())
        if not re.search(r"\$\d+\s*$", trb.text()):# si el trabajo NO tiene precio lo IGNORO.
            return

        if trb.checkState() == Qt.Checked:
            trb.setCheckState(Qt.Unchecked)
        else:
            trb.setCheckState(Qt.Checked)

        #self.Precios()

    def Precios(self, item=None):
        precio_final = 0
        for i in range(self.ui.trab_listW.count()):
            trb = self.ui.trab_listW.item(i)

            if trb.checkState() == Qt.Checked:
                #self.ui.obs_txt.setText(str(precio_final))
                precio = re.findall(r"\$(\d+)", trb.text())
                print("Precios::", precio, precio[0], self.ui.precio_txt.text())
                if not precio:
                    continue
                else:
                    precio = precio[0]
                precio_final += int(precio)
        self.ui.precio_txt.setText("$"+str(precio_final))

    def trabajos(self):
        _trabajos = ""
        for i in range(self.ui.trab_listW.count()):
            trb = self.ui.trab_listW.item(i)
            if trb.checkState() == Qt.Checked:
                _trabajos += "|" + trb.text()
        _trabajos = _trabajos[1:] if _trabajos else ""
        return _trabajos


    def get_data(self):
        datos = [self.arg[0], ## if datos[0] is "":;   datos[0] = self.getNew_ID()
            self.ui.name_txt.text(), int(self.ui.cod_Clie_cmb.currentText()), self.ui.work_date.date().toString("d/M/yyyy"),
            self.trabajos(), self.ui.precio_txt.text(), self.ui.obs_txt.toPlainText()]#nombre_txt, falta trabajar en 'date()'

        return datos

    def Confirm(self):
        titulo = "asdasd"
        mensaje = "log(s)"
        if self.arg2_tipe == self.MODIF:
            titulo = "Informacion"
            mensaje = "¡Seguro que desea Modificar la Reservacion!"
        elif self.arg2_tipe == self.DEL:
            titulo = "Informacion"
            mensaje = "¡Seguro que desea Eliminar la Reservacion!"

        msgBox = QMessageBox.warning(self, titulo, mensaje, 
            QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel) ## Previene a que haga cambios al presionar , Enter, Enter nuevamente.
        if msgBox == QMessageBox.StandardButton.Cancel.value:
            pass
            #self.reject()
        else:
            self.accept()





if __name__ == "__main__":
    import sys

    app = QApplication(sys.argv)

    w = Reserv()
    w.show()
    sys.exit(app.exec())