import fitz
from pathlib import Path

# === True Reflow Implementation (same font size, full width) ===

INPUT_DIR = Path("cleaned")
OUTPUT_DIR = Path("题目真正重排版_原字体大小")
MARGIN = 10 * 2.83464567  # 10mm

A4_W = 595.27
A4_H = 841.89

TEXT_WIDTH = A4_W - 2 * MARGIN   # ~575 pt usable width for text

def get_n_question_pages(total):
    if total <= 11: return min(5, total)
    elif total <= 15: return 6
    elif total <= 20: return 7
    else: return 8

OUTPUT_DIR.mkdir(exist_ok=True)

# Process one sample first for testing
pdf = sorted(INPUT_DIR.glob("*东华*2012*_clean.pdf"))[0]

print(f"Building true reflow for: {pdf.name}")

doc = fitz.open(str(pdf))
n_q = get_n_question_pages(len(doc))

new_doc = fitz.open()

# Use built-in CJK font that supports Chinese well
CJK_FONT = "china-s"

current_y = MARGIN
page_num = 0
new_page = new_doc.new_page(width=A4_W, height=A4_H)

for pidx in range(n_q):
    page = doc[pidx]
    
    # Get text blocks with good structure
    blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)["blocks"]
    
    elements = []
    
    # Collect text blocks
    for b in blocks:
        if b["type"] != 0: continue  # text block
        if "lines" not in b: continue
        
        # Get the bounding box of the whole block
        bbox = fitz.Rect(b["bbox"])
        text_content = ""
        sizes = []
        
        for ln in b["lines"]:
            for sp in ln["spans"]:
                text_content += sp["text"]
                sizes.append(sp["size"])
        
        if text_content.strip():
            avg_size = sum(sizes) / len(sizes) if sizes else 12
            elements.append({
                "type": "text",
                "y": bbox.y0,
                "bbox": bbox,
                "text": text_content.strip(),
                "size": round(avg_size, 1)
            })
    
    # Collect images
    for img in page.get_images(full=True):
        xref = img[0]
        try:
            rects = page.get_image_rects(xref)
            for r in rects:
                elements.append({
                    "type": "image",
                    "y": r.y0,
                    "rect": r,
                    "xref": xref,
                    "page": page
                })
        except:
            pass
    
    # Sort by vertical position
    elements.sort(key=lambda e: e["y"])
    
    for elem in elements:
        if current_y > A4_H - MARGIN - 80:
            # Start new page
            page_num += 1
            new_page = new_doc.new_page(width=A4_W, height=A4_H)
            current_y = MARGIN
        
        if elem["type"] == "text":
            text = elem["text"]
            size = elem["size"]
            
            # Use insert_textbox for wrapping at full width
            # Calculate approximate height needed
            # Simple estimate: ~1.2 * size per line
            rect_height = 200  # generous for now
            
            text_rect = fitz.Rect(
                MARGIN, 
                current_y, 
                A4_W - MARGIN, 
                current_y + rect_height
            )
            
            # Insert with the original size (no scaling!)
            new_page.insert_textbox(
                text_rect,
                text,
                fontsize=size,
                fontname=CJK_FONT,
                align=0   # left
            )
            
            # Advance y by rough estimate (we can improve this later)
            # Count lines roughly
            chars_per_line = max(40, int(TEXT_WIDTH / (size * 0.55)))
            lines = max(1, (len(text) // chars_per_line) + 1)
            used_height = lines * size * 1.35 + 4
            
            current_y += used_height
            
        elif elem["type"] == "image":
            # Insert diagram at reasonable size (not tiny)
            src_page = elem["page"]
            xref = elem["xref"]
            
            # Keep diagrams reasonably large
            max_img_width = TEXT_WIDTH * 0.95
            img_rect = elem["rect"]
            scale = min(1.0, max_img_width / img_rect.width)
            
            new_h = img_rect.height * scale
            new_w = img_rect.width * scale
            
            img_rect_on_new = fitz.Rect(
                MARGIN + (TEXT_WIDTH - new_w) / 2,
                current_y,
                MARGIN + (TEXT_WIDTH - new_w) / 2 + new_w,
                current_y + new_h
            )
            
            try:
                new_page.insert_image(img_rect_on_new, xref=xref, page=src_page)
                current_y += new_h + 12
            except:
                pass

# Save
out_name = pdf.stem.replace("_clean", "") + "_真正重排版.pdf"
out_path = OUTPUT_DIR / out_name
new_doc.save(str(out_path), garbage=4, deflate=True)
new_doc.close()
doc.close()

print(f"\nFirst version saved to: {out_path}")
print("This is a first attempt at true reflow with original font sizes.")
print("I will improve wrapping height calculation and image placement in next iterations.")
