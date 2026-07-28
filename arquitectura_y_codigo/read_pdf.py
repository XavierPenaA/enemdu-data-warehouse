import pdfplumber, os

base = r'C:\Users\xavit\Desktop\Sebas\Universidad\Octavo Ciclo\Data mining\1_BDD_ENEMDU_2026_04_SPSS'
for f in os.listdir(base):
    if 'etodolog' in f:
        path = os.path.join(base, f)
        break

with pdfplumber.open(path) as pdf:
    total = len(pdf.pages)
    print(f'Total: {total} paginas')
    # Leer paginas 60-90 donde esta la parte de Saiku/reportes
    for i in range(59, min(total, 90)):
        text = pdf.pages[i].extract_text()
        if text and len(text.strip()) > 20:
            print(f'\n--- P{i+1} ---')
            print(text[:1500])
