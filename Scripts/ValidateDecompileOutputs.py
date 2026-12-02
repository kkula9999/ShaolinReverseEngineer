import re
from pathlib import Path
from collections import Counter

ROOT = Path(
    "/home/ken/ShaolinOnline/environments/PreProduction/"
    "analysis-output/BulkDecompile/ClientA"
)

files = sorted(ROOT.rglob("*.txt"))

stats = Counter()
modules = Counter()
anomalies = []
samples = []

for path in files:
    text = path.read_text(errors="replace")
    header = text.split("================================", 1)[0]

    def get_field(name):
        m = re.search(rf"^{name}:\s*(.*)$", header, re.M)
        return m.group(1).strip() if m else None

    module = get_field("Program")
    function = get_field("Function")
    address = get_field("Address")
    size = get_field("Size")
    key = get_field("Function Key")

    stats["FILES"] += 1
    modules[module or "MISSING"] += 1

    missing = [
        name for name, value in [
            ("Program", module),
            ("Function", function),
            ("Address", address),
            ("Size", size),
            ("Function Key", key),
        ] if not value
    ]

    if missing:
        stats["MISSING_METADATA"] += 1
        if len(anomalies) < 20:
            anomalies.append(
                f"MISSING {','.join(missing)}: {path.name}"
            )

    parts = text.split("================================")
    body = parts[-1] if len(parts) >= 3 else ""

    if len(parts) < 3:
        stats["MISSING_BODY_SEPARATOR"] += 1

    if not re.search(r"\breturn\b|\bif\s*\(|\bwhile\s*\(|\bfor\s*\(|\{", body):
        stats["NO_BODY_INDICATOR"] += 1
        if len(anomalies) < 20:
            anomalies.append(f"NO BODY INDICATOR: {path.name}")

    if "{" in body and "}" in body:
        stats["BODY_BRACES_PRESENT"] += 1
    else:
        stats["BODY_BRACES_MISSING"] += 1
        if len(anomalies) < 20:
            anomalies.append(f"BRACES MISSING: {path.name}")

    if re.search(r"\)\s*\n\s*\{", body):
        stats["SIGNATURE_PATTERN_FOUND"] += 1
    else:
        stats["SIGNATURE_PATTERN_NOT_FOUND"] += 1
        if len(samples) < 10:
            samples.append(
                f"\n--- {module} {address} {function} ---\n"
                + "\n".join(body.splitlines()[:12])
            )

print("=== GLOBAL VALIDATION ===")
print("Files:", stats["FILES"])
print("Modules:", len(modules))
print("\n=== STRUCTURE COUNTS ===")
for key, value in stats.items():
    if key != "FILES":
        print(f"{key}: {value}")

print("\n=== FILES BY MODULE ===")
for module, count in sorted(modules.items()):
    print(f"{module}: {count}")

print("\n=== ANOMALIES (MAX 20) ===")
print("\n".join(anomalies) if anomalies else "NONE")

print("\n=== SIGNATURE PATTERN SAMPLES (MAX 10) ===")
print("\n".join(samples) if samples else "NONE")
