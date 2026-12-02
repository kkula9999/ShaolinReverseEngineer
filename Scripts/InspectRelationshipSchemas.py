import csv
from pathlib import Path

BASE = Path(
    "/home/ken/ShaolinOnline/environments/PreProduction/analysis-results"
)

FILES = [
    "CrossModuleRelationshipDB/References_AllModules.csv",
    "CrossModuleRelationshipDB/PE_ImportExport/CrossModule_API_CallGraph.csv",
    "CrossModuleRelationshipDB/PE_ImportExport/FunctionLevel_API_Calls.csv",
    "CrossModuleRelationshipDB/PE_ImportExport/FunctionLevel_API_Call_Summary.csv",
    "CrossModuleRelationshipDB/ExternalSymbolReferences.csv",
    "CrossModuleRelationshipDB/PE_ImportExport/InternalDLL_Imports.csv",
    "GlobalRelationships/ShaoLin.exe/References_v2.csv",
    "GlobalRelationships/NetThread.dll/References_v2.csv",
]

for relative in FILES:
    path = BASE / relative

    print("\n" + "=" * 75)
    print("FILE:", relative)

    if not path.exists():
        print("NOT FOUND")
        continue

    print("SIZE:", f"{path.stat().st_size:,}", "bytes")

    try:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            print("COLUMNS:", reader.fieldnames)

            for i, row in enumerate(reader):
                if i >= 3:
                    break
                print(f"ROW {i + 1}:")
                for key, value in row.items():
                    print(f"  {key}: {str(value)[:180]}")
    except Exception as e:
        print("READ ERROR:", repr(e))
