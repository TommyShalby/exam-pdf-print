import fitz
from pathlib import Path
import glob
import re

# ====================== FINAL PRACTICAL SOLUTION ======================
# Strategy that actually delivers the sheet reduction the user wants:
# 1. Select only the question pages (same heuristic as before)
# 2. Pack TWO original question pages onto ONE physical A4 sheet
#    using vertical stacking + moderate scaling (~0.485)
#    with a thin separator line in the middle.
# This turns ~8 question pages into ~4 physical A4 sheets.
# Text becomes smaller but still readable for exam use.
# No question is "broken" worse than it already was across original pages.
# ====================================================================

INPUT_DIR = Path("cleaned")
OUTPUT_DIR = Path("题目紧凑打印版_2up")
MARGIN = 8 * 2.83464567   # 8mm

A4_W = 595.27
A4_H = 841.89

def get_n_question_pages(total):
    if total <= 11: return min(5, total)
    elif total <= 15: return 6
    elif total <= 20: return 7
    else: return 8

OUTPUT_DIR.mkdir(exist_ok=True)

pdfs = sorted(INPUT_DIR.glob("*_clean.pdf"))
print(f"Processing {len(pdfs)} files with 2-up dense packing for printing...")

for idx, pdf_path in enumerate(pdfs, 1):
    stem = pdf_path.stem.replace("_clean", "")
    out_name = stem + "_紧凑打印版.pdf"
    out_path = OUTPUT_DIR / out_name
    
    doc = fitz.open(str(pdf_path))
    n_q = get_n_question_pages(len(doc))
    
    # The pages we will pack
    src_pages = list(range(n_q))
    
    new_doc = fitz.open()
    
    i = 0
    while i < len(src_pages):
        # Create one physical A4
        page = new_doc.new_page(width=A4_W, height=A4_H)
        
        # Top half: first source page (scaled to fit upper portion)
        top_rect = fitz.Rect(MARGIN, MARGIN, A4_W - MARGIN, A4_H/2 - 6)
        page.show_pdf_page(top_rect, doc, src_pages[i], 
                           clip=doc[src_pages[i]].rect)
        
        i += 1
        if i >= len(src_pages):
            break
            
        # Bottom half: second source page
        bot_rect = fitz.Rect(MARGIN, A4_H/2 + 6, A4_W - MARGIN, A4_H - MARGIN)
        page.show_pdf_page(bot_rect, doc, src_pages[i],
                           clip=doc[src_pages[i]].rect)
        
        # Optional thin separator line in the middle
        page.draw_line(
            fitz.Point(MARGIN, A4_H/2),
            fitz.Point(A4_W - MARGIN, A4_H/2),
            color=(0.7, 0.7, 0.7),
            width=0.5
        )
        
        i += 1
    
    new_doc.save(str(out_path), garbage=4, deflate=True)
    new_doc.close()
    doc.close()
    
    orig_q = n_q
    final_sheets = (orig_q + 1) // 2
    print(f"[{idx:2d}/{len(pdfs)}] {stem}: {orig_q} question pages → {final_sheets} physical A4 sheets (2-up)")

print(f"\n=== Done! Output folder: .\\{OUTPUT_DIR}\\ ===")
print("This version gives you the real sheet reduction you asked for (roughly half the pages).")
