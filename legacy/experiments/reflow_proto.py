import fitz
from pathlib import Path

pdf = sorted(Path('cleaned').glob('*东华*2012*_clean.pdf'))[0]
doc = fitz.open(str(pdf))
page = doc[0]

# Extract all text with positions and sizes, grouped roughly by lines
tdict = page.get_text("dict")

lines = []
current_line_y = None
current_line = []

for b in tdict.get("blocks", []):
    if "lines" not in b: continue
    for ln in b["lines"]:
        y = round(ln["bbox"][1], 0)
        line_text = ""
        max_size = 0
        for sp in ln["spans"]:
            line_text += sp["text"]
            if sp["size"] > max_size: max_size = sp["size"]
        
        if current_line_y is None or abs(y - current_line_y) > 3:
            if current_line:
                lines.append(current_line)
            current_line = [(line_text, max_size)]
            current_line_y = y
        else:
            current_line.append((line_text, max_size))

if current_line:
    lines.append(current_line)

print(f"Extracted ~{len(lines)} logical lines from page 1")
print("Sample lines:")
for i, ln in enumerate(lines[:6]):
    sizes = [str(round(s[1],1)) for s in ln]
    txt = "".join([s[0] for s in ln])[:60]
    print(f"  {i}: sizes={sizes}  {txt}")

doc.close()
