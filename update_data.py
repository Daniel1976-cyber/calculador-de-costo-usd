import json
import posixpath
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
NAMESPACES = {"main": MAIN_NS}

# El Excel de la raíz es la única fuente del catálogo web.
ROOT_DIR = Path(__file__).resolve().parent
EXCEL_FILE = ROOT_DIR / "productos.xlsx"
JSON_OUTPUT = ROOT_DIR / "costo-web" / "src" / "data.json"


def read_excel_rows(path):
    with zipfile.ZipFile(path) as workbook:
        workbook_xml = ElementTree.fromstring(workbook.read("xl/workbook.xml"))
        relationships_xml = ElementTree.fromstring(
            workbook.read("xl/_rels/workbook.xml.rels")
        )
        relationships = {
            relation.attrib["Id"]: relation.attrib["Target"]
            for relation in relationships_xml.findall(
                f"{{{PKG_REL_NS}}}Relationship"
            )
        }

        sheet = workbook_xml.find("main:sheets/main:sheet", NAMESPACES)
        if sheet is None:
            raise ValueError("el Excel no contiene hojas")
        target = relationships[sheet.attrib[f"{{{REL_NS}}}id"]]
        sheet_path = (
            target.lstrip("/")
            if target.startswith("/")
            else posixpath.normpath(posixpath.join("xl", target))
        )

        shared_strings = []
        if "xl/sharedStrings.xml" in workbook.namelist():
            strings_xml = ElementTree.fromstring(
                workbook.read("xl/sharedStrings.xml")
            )
            shared_strings = [
                "".join(
                    text.text or ""
                    for text in item.findall(".//main:t", NAMESPACES)
                )
                for item in strings_xml.findall("main:si", NAMESPACES)
            ]

        sheet_xml = ElementTree.fromstring(workbook.read(sheet_path))
        rows = []
        for row in sheet_xml.findall(".//main:sheetData/main:row", NAMESPACES):
            values = {}
            for cell in row.findall("main:c", NAMESPACES):
                match = re.match(r"[A-Z]+", cell.attrib["r"])
                if match is None:
                    continue
                column = 0
                for letter in match.group():
                    column = column * 26 + ord(letter) - ord("A") + 1
                column -= 1

                value = cell.find("main:v", NAMESPACES)
                raw_value = value.text if value is not None else ""
                if cell.attrib.get("t") == "s" and raw_value:
                    raw_value = shared_strings[int(raw_value)]
                elif cell.attrib.get("t") == "inlineStr":
                    raw_value = "".join(
                        text.text or ""
                        for text in cell.findall(".//main:t", NAMESPACES)
                    )
                values[column] = raw_value
            rows.append(values)

        if not rows:
            return []

        headers = rows[0]
        return [
            {header: row.get(index) for index, header in headers.items()}
            for row in rows[1:]
        ]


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
        rows = read_excel_rows(EXCEL_FILE)
    except Exception as exc:
        print(f"Error al leer '{EXCEL_FILE.name}': {exc}", file=sys.stderr)
        return 1

    # Normalizar encabezados para aceptar variantes de acentos y espacios.
    mapping = {}
    for column in rows[0].keys() if rows else ():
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

    normalized_rows = [
        {mapping.get(column, column): value for column, value in row.items()}
        for row in rows
    ]
    required = {"id", "nombre", "precio"}
    available = set(normalized_rows[0]) if normalized_rows else set()
    missing = required.difference(available)
    if missing:
        print(
            "Error: el Excel no contiene las columnas requeridas "
            f"(Código, Producto y Precio). Faltan: {', '.join(sorted(missing))}.",
            file=sys.stderr,
        )
        return 1

    def safe_float(value):
        if value is None or str(value).strip() == "":
            return 0.0
        try:
            return float(value)
        except (ValueError, TypeError):
            return 0.0

    products = []
    for row in normalized_rows:
        product_id = row["id"]
        name = row["nombre"]
        if product_id is None or name is None:
            continue

        product_id = str(product_id).strip()
        if re.fullmatch(r"\d+\.0", product_id):
            product_id = product_id[:-2]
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
