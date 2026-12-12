# Calculador de Costo de Menú

Este proyecto es una herramienta diseñada para gestionar y calcular el costo de recetas y menús, tomando en cuenta diferentes monedas (MT, CUP, USD) a partir de un listado de productos base almacenado en Excel. El proyecto incluye tanto una aplicación de escritorio local como una versión web.

## Estructura del Proyecto

El repositorio está compuesto por los siguientes componentes principales:

- **`excelcosto.py`**: Aplicación de escritorio desarrollada en Python usando la librería `tkinter` para la interfaz y `pandas` para el manejo de datos. Permite cargar un listado de productos, seleccionar ingredientes para armar un "menú libre" o receta, especificar cantidades y calcular el costo total, porcentaje en USD, y el costo por peso. También permite generar un reporte exportable en formato de texto.
- **`productos.xlsx`**: Fuente única del catálogo. La aplicación de escritorio y el proceso de generación del catálogo web deben usar este archivo.
- **`update_data.py`**: Lee exclusivamente `productos.xlsx` desde la raíz y regenera `costo-web/src/data.json`, que consumen la web y la API. Usa solo la biblioteca estándar de Python.
- **`costo-web/`**: Directorio que contiene el código fuente de la aplicación web (frontend).
- **`package.json` / `vercel.json`**: Archivos de configuración para la construcción y despliegue de la versión web, preparados para plataformas como Vercel.

## Requisitos Previos

### Para la aplicación de escritorio (Python)
- Python 3.x
- Librerías de Python: `pandas`, `openpyxl` (para leer archivos de Excel), `tkinter` (usualmente incluido por defecto en Python).

Puedes instalar las dependencias necesarias con:
```bash
pip install pandas openpyxl
```

### Para la aplicación web
- Node.js y npm instalados en el sistema.
- Python 3, necesario para regenerar el catálogo durante la construcción. `update_data.py` no requiere instalar paquetes de Python.

## Cómo Usar

### 1. Aplicación de Escritorio
1. Asegúrate de que `productos.xlsx` esté en la carpeta raíz del proyecto y contenga los datos actualizados.
2. Ejecuta la aplicación de escritorio con el siguiente comando:
   ```bash
   python excelcosto.py
   ```
3. Utiliza la interfaz gráfica para seleccionar los productos, ingresar las cantidades necesarias y calcular los costos de tus platos.

### 2. Actualizar y construir la aplicación web

`productos.xlsx` es la única fuente de productos. Para regenerar el catálogo manualmente, desde la raíz del proyecto ejecuta:

```bash
python update_data.py
```

El comando de construcción de la raíz también ejecuta ese script antes de compilar el frontend. Si el Excel no existe, tiene columnas incompatibles o no contiene productos válidos, el proceso falla en lugar de publicar el `data.json` anterior:

```bash
npm run install
npm run build
```

Así, la interfaz web y la API reciben solamente los productos del Excel actual, sin mezclar entradas de catálogos anteriores.

## Flujo de Datos

El flujo normal de trabajo mantiene `productos.xlsx` como fuente única de verdad. `excelcosto.py` lo lee para las operaciones locales; `update_data.py` genera el catálogo JSON que utiliza la aplicación web y sus endpoints. La compilación regenera este JSON desde el Excel antes de empaquetar la aplicación.
