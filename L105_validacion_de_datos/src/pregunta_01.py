import json
import re
from pathlib import Path

import pandas as pd


REQUIRED_COLUMNS = [
    "supplier_id",
    "supplier",
    "country",
    "city",
    "purchase_date",
    "amount",
    "discount",
    "weight",
    "units",
    "unit_price",
    "contact_email",
]


def _normalize_header(name: str) -> str:
    cleaned = name.lstrip("\ufeff").strip().lower()
    return re.sub(r"\s+", "_", cleaned)


def _is_missing(value: str) -> bool:
    stripped = value.strip()
    return stripped == "" or stripped.upper() == "N/A"


def main():
    """
    Antes de limpiar o analizar un conjunto de datos, un analista debe
    documentar qué problemas tiene. En este laboratorio usted no va a limpiar
    `data/ventas.csv.gz`: va a construir un reporte de calidad que deje evidencia
    de sus problemas, tal como están en el archivo.

    Lea `data/ventas.csv.gz` sin modificar sus valores. Para trabajar con los
    encabezados, normalícelos: páselos a minúsculas, elimine los espacios al
    inicio y al final (y cualquier marca BOM) y reemplace los espacios
    internos por `_`. Las columnas requeridas son `supplier_id`, `supplier`,
    `country`, `city`, `purchase_date`, `amount`, `discount`, `weight`,
    `units`, `unit_price` y `contact_email`.

    Escriba el reporte en `submission/data_quality_report.json` con estas
    claves:

    - `row_count`: cantidad de filas de datos.
    - `column_count`: cantidad de columnas.
    - `missing_required_columns`: lista ordenada de columnas requeridas que no
      están en el archivo.
    - `unexpected_columns`: lista ordenada de columnas del archivo que no son
      requeridas.
    - `duplicate_row_count`: cantidad de filas idénticas a una fila anterior.
    - `duplicate_supplier_id_row_count`: cantidad de filas cuyo `supplier_id`
      aparece más de una vez (cuente todas esas filas, no solo las
      repetidas).
    - `missing_value_count_by_column`: diccionario con la cantidad de valores
      faltantes de cada columna. Considere faltantes las celdas vacías y las
      que contienen `N/A`.
    - `invalid_email_count`: cantidad de valores de `contact_email` que no
      tienen la forma `usuario@dominio.extension`.
    - `invalid_unit_count`: cantidad de valores numéricos de `units` que no son
      enteros positivos. Los valores faltantes no se cuentan aquí.
    - `country_values`: lista ordenada de los valores distintos de `country`,
      escritos exactamente como aparecen en el archivo.

    La función también debe retornar el reporte como un diccionario.

    Ejemplo del formato del reporte:

        {
          "row_count": 103,
          "column_count": 11,
          "missing_required_columns": [],
          ...
          "country_values": [" Colombia ", "CO", ...]
        }
    """
    activity_dir = Path(__file__).resolve().parents[1]
    data_path = activity_dir / "data" / "ventas.csv.gz"
    report_path = activity_dir / "submission" / "data_quality_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(
        data_path,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )
    df.columns = [_normalize_header(col) for col in df.columns]

    actual_cols = set(df.columns)
    required_cols = set(REQUIRED_COLUMNS)

    missing_required_columns = sorted(required_cols - actual_cols)
    unexpected_columns = sorted(actual_cols - required_cols)

    duplicate_row_count = int(df.duplicated().sum())
    supplier_ids = df["supplier_id"].str.strip()
    duplicate_supplier_id_row_count = int(supplier_ids.duplicated(keep=False).sum())

    missing_value_count_by_column = {
        col: int(df[col].map(_is_missing).sum()) for col in df.columns
    }

    email_pattern = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    invalid_email_count = int(
        sum(
            not email_pattern.match(val.strip())
            for val in df["contact_email"]
            if not _is_missing(val)
        )
    )

    invalid_unit_count = 0
    for val in df["units"]:
        if _is_missing(val):
            continue
        try:
            num = float(val.strip())
        except ValueError:
            continue
        if num <= 0 or not num.is_integer():
            invalid_unit_count += 1

    country_values = sorted(
        {val for val in df["country"] if not _is_missing(val)}
    )

    report = {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "missing_required_columns": missing_required_columns,
        "unexpected_columns": unexpected_columns,
        "duplicate_row_count": duplicate_row_count,
        "duplicate_supplier_id_row_count": duplicate_supplier_id_row_count,
        "missing_value_count_by_column": missing_value_count_by_column,
        "invalid_email_count": invalid_email_count,
        "invalid_unit_count": invalid_unit_count,
        "country_values": country_values,
    }

    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return report