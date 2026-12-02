import csv
from pathlib import Path
from collections import Counter

BASE = Path("/home/ken/ShaolinOnline/environments/PreProduction")
REG = BASE / "registry"

def load_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

catalog = load_csv(REG / "ClientA_FunctionCatalog.csv")
classification = load_csv(REG / "ClientA_FunctionClassification.csv")

print("=== FUNCTION CATALOG ===")
print("Rows:", len(catalog))
print("Status:", dict(Counter(r["Decompile Status"] for r in catalog)))
print("Modules:", len(set(r["Module"] for r in catalog)))

print("\n=== CLASSIFICATION COVERAGE ===")
print("Rows:", len(classification))
for field in ["Primary Category", "Secondary Category",
              "Classification Method", "Review Status"]:
    print(f"\n{field}:")
    for value, count in Counter(
        (r.get(field) or "").strip() or "(EMPTY)"
        for r in classification
    ).most_common(30):
        print(f"  {value}: {count}")

catalog_keys = {r["Function Key"] for r in catalog}
classification_keys = {r["Function Key"] for r in classification}

print("\n=== KEY CONSISTENCY ===")
print("Catalog keys:", len(catalog_keys))
print("Classification keys:", len(classification_keys))
print("Missing classification:", len(catalog_keys - classification_keys))
print("Extra classification:", len(classification_keys - catalog_keys))

print("\n=== EXISTING INDEX FILE CANDIDATES ===")
terms = (
    "reference", "xref", "callgraph", "call_graph", "call",
    "import", "export", "dependency", "functionclassification",
    "functioncatalog", "iat"
)

found = []
for path in BASE.rglob("*"):
    if not path.is_file() or "BulkDecompile" in str(path):
        continue
    if any(term in path.name.lower() for term in terms):
        found.append(path)

for path in sorted(found):
    try:
        print(f"{path.relative_to(BASE)} | {path.stat().st_size:,} bytes")
    except OSError:
        pass

print("\nCandidate files:", len(found))
