import json
from pathlib import Path

import pandas as pd


def _age_group(age: int) -> str:
    if age <= 29:
        return "18-29"
    if age <= 39:
        return "30-39"
    if age <= 49:
        return "40-49"
    return "50-64"


def _bmi_group(bmi: float) -> str:
    if bmi < 18.5:
        return "bajo peso"
    if bmi < 25.0:
        return "normal"
    if bmi < 30.0:
        return "sobrepeso"
    return "obesidad"


def _children_group(children: int) -> str:
    if children == 0:
        return "0"
    if children <= 2:
        return "1-2"
    return "3+"


def pregunta_01():
    """
    Una aseguradora quiere publicar datos de sus afiliados para que un grupo
    de investigación estudie el costo de los seguros, sin que nadie pueda
    reconocer a una persona. El archivo `data/insurance.csv.gz` tiene una fila
    por afiliado con su edad (`age`), sexo (`sex`), índice de masa corporal
    (`bmi`), número de hijos (`children`), si fuma (`smoker`), región
    (`region`) y el costo de su seguro (`charges`).

    El archivo no tiene nombres ni documentos, pero eso no basta: la edad, el
    sexo, el índice de masa corporal, el número de hijos y la región son
    cuasi-identificadores, porque combinados pueden señalar a una persona.
    `smoker` es el atributo sensible que se quiere proteger.

    En este laboratorio usted va a medir el riesgo de reidentificación y a
    decidir qué publicar. Use estas definiciones:

    - Una clase de equivalencia es un grupo de registros con los mismos
      valores en todos los cuasi-identificadores. Un conjunto de datos cumple
      k-anonimato si toda clase tiene al menos k registros. Use k = 5.
    - `age_group`: `18-29`, `30-39`, `40-49` o `50-64`.
    - `bmi_group`: `bajo peso` (menos de 18.5), `normal` (desde 18.5 y menos
      de 25), `sobrepeso` (desde 25 y menos de 30) u `obesidad` (30 o más).
    - `children_group`: `0`, `1-2` o `3+`.

    Evalúe dos esquemas de generalización:

    - `with_children`: `age_group`, `sex`, `bmi_group`, `children_group` y
      `region`.
    - `without_children`: `age_group`, `sex`, `bmi_group` y `region`; el
      número de hijos no se publica.

    En cada esquema, suprima (no publique) los registros de las clases con
    menos de 5 registros. Luego, entre las clases publicadas, identifique las
    que no tienen diversidad en el atributo sensible, es decir, aquellas en
    las que todos los afiliados fuman o ninguno fuma: en esas clases, saber
    que alguien pertenece a ellas revela si fuma.

    Escriba `submission/privacy_report.json` con estas claves:

    - `original_k`: el menor tamaño de clase usando los cuasi-identificadores
      originales, sin generalizar.
    - `original_unique_records`: cuántos registros son los únicos de su clase
      con los cuasi-identificadores originales.
    - `schemes`: un diccionario con una entrada por esquema (`with_children` y
      `without_children`), cada una con las claves `quasi_identifiers` (la
      lista de columnas del esquema), `equivalence_classes` (clases antes de
      suprimir), `k_before_suppression`, `suppressed_records`,
      `published_records`, `published_classes`,
      `classes_without_smoker_diversity` y
      `records_without_smoker_diversity`.
    - `selected_scheme`: el esquema que suprime menos registros.
    - `mean_charges_original` y `mean_charges_published`: el costo promedio
      de todos los afiliados y el de los registros publicados con el esquema
      seleccionado.
    - `smoker_rate_original` y `smoker_rate_published`: la proporción de
      fumadores en ambos casos.

    Escriba también `submission/insurance_published.csv`, sin el índice de
    Pandas, con los registros publicados del esquema seleccionado, en el
    mismo orden del archivo original, y las columnas del esquema seguidas de
    `smoker` y `charges`.

    La función también debe retornar el reporte como un diccionario.

    Ejemplo del formato del reporte:

        {
          "original_k": 1,
          "original_unique_records": 1330,
          "schemes": {
            "with_children": {
              "quasi_identifiers": ["age_group", "sex", ...],
              "equivalence_classes": 278,
              ...
            },
            ...
          },
          ...
        }
    """
    activity_dir = Path(__file__).resolve().parents[1]
    data_path = activity_dir / "data" / "insurance.csv.gz"
    submission_dir = activity_dir / "submission"
    submission_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(data_path)

    orig_qis = ["age", "sex", "bmi", "children", "region"]
    orig_sizes = df.groupby(orig_qis).size()
    original_k = int(orig_sizes.min())
    original_unique_records = int((orig_sizes == 1).sum())

    generalized = df.copy()
    generalized["age_group"] = generalized["age"].map(_age_group)
    generalized["bmi_group"] = generalized["bmi"].map(_bmi_group)
    generalized["children_group"] = generalized["children"].map(_children_group)

    scheme_defs = {
        "with_children": [
            "age_group",
            "sex",
            "bmi_group",
            "children_group",
            "region",
        ],
        "without_children": [
            "age_group",
            "sex",
            "bmi_group",
            "region",
        ],
    }

    k_threshold = 5
    schemes_report = {}
    published_dfs = {}

    for name, qis in scheme_defs.items():
        class_sizes = generalized.groupby(qis).size()
        sizes_per_row = generalized.groupby(qis)["charges"].transform("size")
        published = generalized.loc[sizes_per_row >= k_threshold, qis + ["smoker", "charges"]].copy()
        published_dfs[name] = published

        pub_groups = published.groupby(qis)["smoker"]
        pub_nunique = pub_groups.nunique()
        pub_sizes = pub_groups.size()
        no_div_mask = pub_nunique == 1

        schemes_report[name] = {
            "quasi_identifiers": qis,
            "equivalence_classes": int(len(class_sizes)),
            "k_before_suppression": int(class_sizes.min()),
            "suppressed_records": int((sizes_per_row < k_threshold).sum()),
            "published_records": int(len(published)),
            "published_classes": int(len(pub_sizes)),
            "classes_without_smoker_diversity": int(no_div_mask.sum()),
            "records_without_smoker_diversity": int(pub_sizes[no_div_mask].sum()),
        }

    selected_scheme = min(
        schemes_report, key=lambda name: schemes_report[name]["suppressed_records"]
    )
    selected_df = published_dfs[selected_scheme]
    selected_df.to_csv(submission_dir / "insurance_published.csv", index=False)

    report = {
        "original_k": original_k,
        "original_unique_records": original_unique_records,
        "schemes": schemes_report,
        "selected_scheme": selected_scheme,
        "mean_charges_original": float(df["charges"].mean()),
        "mean_charges_published": float(selected_df["charges"].mean()),
        "smoker_rate_original": float((df["smoker"] == "yes").mean()),
        "smoker_rate_published": float((selected_df["smoker"] == "yes").mean()),
    }

    (submission_dir / "privacy_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return report