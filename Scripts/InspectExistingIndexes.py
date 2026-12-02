import csv
from pathlib import Path

ROOT = Path(
    "/home/ken/ShaolinOnline/environments/PreProduction/registry"
)

FILES = [
    "ClientA_FunctionCatalog.csv",
    "ClientA_FunctionClassification.csv",
    "ShaoLin.exe.csv",
    "NetThread.dll.csv",
    "AnalysisRegistry.csv",
]

for filename in FILES:
    matches = list(ROOT.rglob(filename))

    print("\n" + "=" * 70)
    print(f"FILE: {filename}")

    if not matches:
        print("NOT FOUND")
        continue

    for path in matches:
        print(f"PATH: {path.relative_to(ROOT)}")
        print(f"SIZE: {path.stat().st_size:,} bytes")

        try:
            with path.open(
                "r", encoding="utf-8-sig", newline=""
            ) as f:
                reader = csv.DictReader(f)
                print("COLUMNS:", reader.fieldnames)

                for i, row in enumerate(reader):
                    if i >= 3:
                        break
                    print(f"ROW {i + 1}:")
                    for key, value in row.items():
                        print(f"  {key}: {str(value)[:200]}")
        except Exception as e:
            print("READ ERROR:", repr(e))
