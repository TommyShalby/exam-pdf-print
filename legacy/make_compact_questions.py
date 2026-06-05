import fitz
from pathlib import Path
import glob
import re

# ====================== CONFIG ======================
INPUT_DIR = Path("cleaned")
OUTPUT_DIR = Path("题目紧凑A4版")
MARGIN_MM = 10.0          # tight margin for A4 printing
MM_TO_PT = 2.83464567
MARGIN_PT = MARGIN_MM * MM_TO_PT

# Heuristic: how many front pages are "mostly questions"
def get_question_pages(total):
    if total <= 11:
        return min(5, total)
    elif total <= 15:
        return 6
    elif total <= 20:
        return 7
    else:
        return 8   # safe for the longest ones (29p -> keep 8)

# ===================================================

OUTPUT_DIR.mkdir(exist_ok=True)

pdfs = sorted(INPUT_DIR.glob("*_clean.pdf"))
print(f"Found {len(pdfs)} cleaned PDFs")

for idx, pdf_path in enumerate(pdfs, 1):
    name = pdf_path.stem.replace("_clean", "")
    out_name = name + "_题目紧凑A4版.pdf"
    out_path = OUTPUT_DIR / out_name
    
    doc = fitz.open(str(pdf_path))
    total = len(doc)
    n_q = get_question_pages(total)
    
    new_doc = fitz.open()
    
    for i in range(n_q):
        page = doc[i]
        
        # 1. Compute union of real content (text + images)
        rects = []
        
        # Text spans
        try:
            tdict = page.get_text("dict")
            for b in tdict.get("blocks", []):
                if "lines" not in b: continue
                for ln in b["lines"]:
                    for sp in ln["spans"]:
                        r = fitz.Rect(sp["bbox"])
                        if r.width > 8 and r.height > 4:
                            rects.append(r)
        except:
            pass
        
        # Images (important diagrams)
        for img in page.get_images(full=True):
            try:
                for r in page.get_image_rects(img[0]):
                    if r.width > 20 and r.height > 20:
                        rects.append(r)
            except:
                pass
        
        if not rects:
            # Fallback: keep original page
            new_doc.insert_pdf(doc, from_page=i, to_page=i)
            continue
        
        content = rects[0]
        for r in rects[1:]:
            content = content | r
        
        # 2. Calculate shift to make top margin = MARGIN_PT
        top_gap = content.y0
        shift_y = -(top_gap - MARGIN_PT)   # negative = move UP
        
        # 3. Create a new tight page
        # A4 size
        page_width = 595.27
        page_height = 841.89
        
        # Insert the original page first
        new_page = new_doc.new_page(width=page_width, height=page_height)
        
        # Copy content from original page
        new_page.show_pdf_page(
            fitz.Rect(0, 0, page_width, page_height),
            doc,
            i
        )
        
        # Shift everything up to remove top waste
        if abs(shift_y) > 3:
            new_page.shift_contents((0, shift_y))
        
        # 4. Set tight cropbox / mediabox (remove side + bottom waste too)
        # We keep the shifted content but trim the page box
        new_page.set_mediabox(
            fitz.Rect(
                MARGIN_PT,
                MARGIN_PT,
                page_width - MARGIN_PT,
                page_height - MARGIN_PT
            )
        )
    
    # Save
    new_doc.save(
        str(out_path),
        garbage=4,
        deflate=True,
        clean=True
    )
    new_doc.close()
    doc.close()
    
    print(f"[{idx:2d}/{len(pdfs)}] {name}: kept {n_q} question pages -> {out_name}")

print(f"\n=== All done! Output in .\\{OUTPUT_DIR}\\ ===")
