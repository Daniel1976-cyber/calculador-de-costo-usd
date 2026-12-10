import json
import sys
from pathlib import Path

import pandas as pd

# El Excel de la raíz es la única fuente del catálogo web.
ROOT_DIR = Path(__file__).resolve().parent
EXCEL_FILE = ROOT_DIR / "productos.xlsx"
JSON_OUTPUT = ROOT_DIR / "costo-web" / "src" / "data.json"


def main():
    print(f"Leyendo '{EXCEL_FILE.name}' desde {EXCEL_FILE.parent}...")
    if not EXCEL_FILE.is_file():
        print(
            f"Error: no se encontró el archivo fuente '{EXCEL_FILE}'. "
            "No se actualizará el catálogo generado.",
            file=sys.stderr,
        )
        return 1

    try:
        df = pd.read_excel(EXCEL_FILE)
    except Exception as exc:
        print(f"Error al leer '{EXCEL_FILE.name}': {exc}", file=sys.stderr)
        return 1

    # Normalizar encabezados para aceptar variantes de acentos y espacios.
    mapping = {}
    for column in df.columns:
        name = str(column).strip().lower()
        if "digo" in name:  # Código / Codigo
            mapping[column] = "id"
        elif "descrip" in name or "producto" in name:
            mapping[column] = "nombre"
        elif "cup" in name:
            mapping[column] = "precio_cup"
        elif "usd" in name:
            mapping[column] = "precio_usd"
        elif "precio mt" in name or name == "precio":
            mapping[column] = "precio"

    df = df.rename(columns=mapping)
    required = {"id", "nombre", "precio"}
    missing = required.difference(df.columns)
    if missing:
        print(
            "Error: el Excel no contiene las columnas requeridas "
            f"(Código, Producto y Precio). Faltan: {', '.join(sorted(missing))}.",
            file=sys.stderr,
        )
        return 1

    def safe_float(value):
        if pd.isna(value):
            return 0.0
        try:
            return float(value)
        except (ValueError, TypeError):
            return 0.0

    products = []
    for _, row in df.iterrows():
        product_id = row["id"]
        name = row["nombre"]
        if pd.isna(product_id) or pd.isna(name):
            continue

        product_id = str(product_id).strip()
        name = str(name).strip()
        if not product_id or not name:
            continue

        products.append({
            "id": product_id,
            "nombre": name,
            "precio": safe_float(row["precio"]),
            "precio_cup": safe_float(row.get("precio_cup", 0.0)),
            "precio_usd": safe_float(row.get("precio_usd", 0.0)),
            "unidad": "u",
        })

    if not products:
        print(
            f"Error: no se encontraron productos válidos en '{EXCEL_FILE.name}'. "
            "No se conservará ni publicará un catálogo anterior.",
            file=sys.stderr,
        )
        return 1

    JSON_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary_output = JSON_OUTPUT.with_suffix(".json.tmp")
    try:
        temporary_output.write_text(
            json.dumps(products, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        temporary_output.replace(JSON_OUTPUT)
    except OSError as exc:
        temporary_output.unlink(missing_ok=True)
        print(f"Error al guardar el catálogo '{JSON_OUTPUT}': {exc}", file=sys.stderr)
        return 1

    print(f"Éxito: se exportaron {len(products)} productos a '{JSON_OUTPUT}'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
