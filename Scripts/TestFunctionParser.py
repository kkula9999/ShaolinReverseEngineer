import re
from pathlib import Path
from collections import Counter

src = Path(
    "/home/ken/ShaolinOnline/environments/PreProduction/"
    "analysis-output/BulkDecompile/ClientA/ShaoLin.exe/"
    "SO-CA-ShaoLin.exe-0040100f.txt"
)

text = src.read_text(errors="replace")

def field(*names):
    for name in names:
        m = re.search(rf"^{name}:\s*(.*)$", text, re.M)
        if m:
            return m.group(1)
    return "NOT FOUND"

print("=== FUNCTION METADATA ===")
for label, names in [
    ("Module", ("Module", "Program")),
    ("Function Key", ("Function Key",)),
    ("Function", ("Function",)),
    ("Address", ("Address",)),
    ("Size", ("Size",)),
]:
    print(f"{label}: {field(*names)}")

body = text.split("================================", 2)[-1]

signature = re.search(
    r"(?m)^[\w:*&<>]+\s+(?:(?:__\w+)\s+)?"
    r"[\w:~]+\s*\([^;]*?\)\s*$",
    body
)

sig = signature.group(0).strip() if signature else "NOT FOUND"
print("\n=== SIGNATURE ===")
print(sig)

own_function = field("Function")
own_function = re.sub(r"^thunk_", "", own_function)

keywords = {
    "if", "while", "for", "switch", "return",
    "sizeof", "catch"
}

calls = Counter(
    name for name in re.findall(
        r"\b([A-Za-z_~]\w*(?:::[A-Za-z_~]\w*)*)\s*\(",
        body
    )
    if name not in keywords
    and name != own_function
    and name != field("Function")
)

print("\n=== FUNCTION CALLS ===")
for name, count in calls.most_common():
    print(f"{count}: {name}")

offsets = sorted(set(re.findall(
    r"(?:param_\d+)\s*\+\s*(0x[0-9a-fA-F]+)",
    body
)))

print("\n=== PARAMETER MEMORY OFFSETS ===")
print(", ".join(offsets) if offsets else "NONE")

strings = re.findall(r'"((?:\\.|[^"\\])*)"', body)

print("\n=== STRING LITERALS ===")
print(strings if strings else "NONE")

print("\n=== BODY STATISTICS ===")
print("Source characters:", len(body))
print("Source lines:", len(body.splitlines()))
