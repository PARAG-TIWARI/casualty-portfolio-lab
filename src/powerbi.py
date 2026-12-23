"""Build a portable Power BI project from the SQL output, with no absolute paths."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BI = ROOT / "powerbi"
REPORT = BI / "Casualty.Report"
MODEL = BI / "Casualty.SemanticModel"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/"


def save(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(obj, indent=2) + "\n")


def definition(path, schema, **fields):
    save(path, {"$schema": SCHEMA + schema + "/schema.json", **fields})


def semantic_model():
    with (ROOT / "outputs/portfolio.csv").open() as handle:
        records = list(csv.DictReader(handle))
    columns = []
    for key in records[0]:
        text = key in ["line"]
        columns.append(
            {
                "name": key,
                "sourceColumn": key,
                "dataType": "string" if text else "int64",
                "summarizeBy": "none" if text or key == "year" else "sum",
            }
        )
    types = ", ".join(
        c["name"] + (" = text" if c["dataType"] == "string" else " = Int64.Type")
        for c in columns
    )
    rows = [
        "{"
        + ", ".join(
            json.dumps(v) if k in ("region", "line") else v for k, v in record.items()
        )
        + "}"
        for record in records
    ]
    expression = "#table(type table [" + types + "], {\n" + ",\n".join(rows) + "\n})"
    partition = {
        "name": "Book",
        "mode": "import",
        "source": {"type": "m", "expression": expression},
    }
    measures = {
        "Earned Premium": "SUM(Book[premium])",
        "Paid Ratio": "DIVIDE(SUM(Book[paid]), [Earned Premium])",
        "Forecast Ratio": "DIVIDE(SUM(Book[forecast]), [Earned Premium])",
        "Actual Ratio": "DIVIDE(SUM(Book[actual]), [Earned Premium])",
        "Gap pp": "100 * ([Actual Ratio] - [Forecast Ratio])",
        "Future Paid": "SUM(Book[actual]) - SUM(Book[paid])",
        "Expected Future": "SUM(Book[forecast]) - SUM(Book[paid])",
    }
    dax = [
        {
            "name": k,
            "expression": v,
            "formatString": "0.00%"
            if "Ratio" in k
            else ("0.00" if k == "Gap pp" else "#,0"),
        }
        for k, v in measures.items()
    ]
    table = {
        "name": "Book",
        "columns": columns,
        "measures": dax,
        "partitions": [partition],
    }
    save(
        MODEL / "model.bim",
        {
            "compatibilityLevel": 1550,
            "model": {
                "culture": "en-US",
                "defaultPowerBIDataSourceVersion": "powerBI_V3",
                "tables": [table],
            },
        },
    )
    (BI / "measures.dax").write_text(
        "\n\n".join(f"{k} = {v}" for k, v in measures.items())
    )


def report():
    folder = REPORT / "definition"
    page = "e934bc401cd078b3bd44"
    definition(
        folder / "version.json",
        "report/definition/versionMetadata/1.0.0",
        version="2.0.0",
    )
    definition(
        folder / "report.json",
        "report/definition/report/2.0.0",
        themeCollection={
            "baseTheme": {
                "name": "CY24SU06",
                "reportVersionAtImport": {
                    "visual": "2.1.0",
                    "report": "2.0.0",
                    "page": "1.0.0",
                },
                "type": "SharedResources",
            }
        },
        resourcePackages=[],
    )
    definition(
        folder / "pages/pages.json",
        "report/definition/pagesMetadata/1.0.0",
        pageOrder=[page],
        activePageName=page,
    )
    directory = folder / "pages" / page
    definition(
        directory / "page.json",
        "report/definition/page/1.0.0",
        name=page,
        displayName="Casualty | 2007 backtest",
        displayOption="FitToPage",
        width=1280,
        height=720,
    )

    def visual(index, kind, x, y, width, height, **roles):
        state = {}
        for role, names in roles.items():
            projections = []
            for key in names:
                field = "Column" if key in ["year", "line", "age"] else "Measure"
                selector = {
                    "Expression": {"SourceRef": {"Entity": "Book"}},
                    "Property": key,
                }
                projections.append(
                    {"field": {field: selector}, "queryRef": "Book." + key}
                )
            state[role] = {"projections": projections}
        name = f"{index:020x}"
        definition(
            directory / "visuals" / name / "visual.json",
            "report/definition/visualContainer/2.1.0",
            name=name,
            position={
                "x": x,
                "y": y,
                "z": index,
                "width": width,
                "height": height,
                "tabOrder": index,
            },
            visual={
                "visualType": kind,
                "query": {"queryState": state},
                "drillFilterOtherVisuals": True,
            },
        )

    for i, key in enumerate(["year", "line", "age"]):
        visual(i + 1, "slicer", 10 + i * 420, 8, 405, 124, Values=[key])
    for i, key in enumerate(["Paid Ratio", "Forecast Ratio", "Actual Ratio", "Gap pp"]):
        visual(i + 4, "card", 10 + i * 315, 140, 305, 120, Values=[key])
    visual(
        8,
        "lineChart",
        10,
        275,
        610,
        430,
        Category=["year"],
        Y=["Actual Ratio", "Forecast Ratio"],
    )
    visual(9, "clusteredBarChart", 640, 275, 620, 430, Category=["line"], Y=["Gap pp"])


if __name__ == "__main__":
    definition(
        BI / "Casualty.pbip",
        "pbipProperties/1.0.0",
        version="1.0",
        artifacts=[{"report": {"path": "Casualty.Report"}}],
        settings={"enableAutoRecovery": True},
    )
    definition(
        MODEL / "definition.pbism",
        "semanticModel/definitionProperties/1.0.0",
        version="1.0",
        settings={},
    )
    definition(
        REPORT / "definition.pbir",
        "report/definitionProperties/2.0.0",
        version="4.0",
        datasetReference={"byPath": {"path": "../Casualty.SemanticModel"}},
    )
    semantic_model()
    report()
