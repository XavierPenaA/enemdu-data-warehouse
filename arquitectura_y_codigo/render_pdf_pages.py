import os
import sys

# Try to find PyMuPDF (fitz) or pdf2image
try:
    import fitz # PyMuPDF
    print("fitz is available")
except ImportError:
    fitz = None

try:
    from pdf2image import convert_from_path
    print("pdf2image is available")
except ImportError:
    convert_from_path = None

base = r'C:\Users\xavit\Desktop\Sebas\Universidad\Octavo Ciclo\Data mining\1_BDD_ENEMDU_2026_04_SPSS'
pdf_path = None
for f in os.listdir(base):
    if 'etodolog' in f:
        pdf_path = os.path.join(base, f)
        break

if not pdf_path:
    print("PDF not found")
    sys.exit(1)

print(f"Reading PDF: {pdf_path}")

if fitz:
    doc = fitz.open(pdf_path)
    # Convert pages 82-88 (0-indexed: 81-87) to PNG
    for page_num in range(81, min(len(doc), 88)):
        page = doc.load_page(page_num)
        pix = page.get_pixmap(dpi=150)
        output_path = f"page_{page_num+1}.png"
        pix.save(output_path)
        print(f"Saved: {output_path}")
elif convert_from_path:
    # Use pdf2image
    # pdf2image might require poppler, so fitz is usually easier if installed
    pass
else:
    print("No PDF rendering library available. Installing pymupdf...")
