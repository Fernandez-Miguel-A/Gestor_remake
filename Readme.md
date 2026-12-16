# Gestor de reservas

Aplicacion de escritorio en Python y PySide6 para gestionar reservas de
clientes y un catalogo de productos. La ventana principal permite consultar
reservas en una tabla o en una vista grafica, filtrarlas por semana o mostrar
todas, y crear, modificar, eliminar y buscar reservas. Tambien incluye
operaciones para agregar, editar y eliminar productos.

## Requisitos

- Python 3.10 o posterior (los comandos de ejemplo usan Python 3.13).
- PySide6.
- pytest para ejecutar las pruebas.

Instala las dependencias necesarias desde PowerShell:

```powershell
py -3.13 -m pip install PySide6 pytest
```

## Ejecutar la aplicacion

Desde la carpeta raiz del proyecto:

```powershell
py -3.13 Main_Reserv.py
```

La aplicacion crea o utiliza `data.db` en el directorio desde el que se inicia.
Al arrancar, `Main_Reserv.py` prepara las tablas SQLite `Clientes`,
`Reserv_Clientes`, `Reserv_data` y `productos`, y agrega algunos registros de
ejemplo.

## Ejecutar las pruebas

Las pruebas usan pytest (no `unittest`), junto con fixtures para la base de
datos Qt y una configuracion Qt sin pantalla. Desde la raiz del proyecto,
ejecuta:

```powershell
py -3.13 -m pytest tests -v
```

Para ejecutar un archivo o una prueba puntual:

```powershell
py -3.13 -m pytest tests/test_view.py -v
py -3.13 -m pytest tests/test_view.py::test_vista_nueva_esta_vacia -v
```

Las pruebas marcadas `xfail` documentan errores conocidos y se reportan como
fallos esperados; pytest las incluye en el resumen.

## Estructura principal

- `Main_Reserv.py`: ventana principal, operaciones de reservas/productos y
  preparacion de la base de datos.
- `Run_reserv.py`: dialogo para crear, modificar o eliminar reservas.
- `Run_buscar.py`: dialogo de busqueda de reservas.
- `Gui_ui.py`, `reserv_ui.py`, `buscar_ui.py`: interfaces generadas desde los
  archivos `.ui` de Qt Designer.
- `pyDrillDown/`: vista grafica, elementos e imagenes.
- `tests/`: pruebas automatizadas y fixtures compartidas.


## comandos para crear las librerias y luego el ejecutable :

1° Construir librerias y archivos importados:
- cmd-libs: 
           `py -3.13 setup.py build_ext build`
 **Nota:** En setup debo incluir explicitamente a todas las importaciones.

2°Construir el script principal como "*.exe":
- cmd-app1: 
           `auto-py-to-exe -c librerias_pyd.json`
**cargar:** Abajo de la aplicacion, en "Configuracion" ->
                       "Importar JSON" -> "Convertir .py a .exe"

**Verifica** que el "archivo selecionado" sea el SCRIPT de punto de extrada:
   -sea "main.py" ó "main_window.py" ó "app.py", etc.

- cmd-app2: 
         `librerias_pyd.bat`
