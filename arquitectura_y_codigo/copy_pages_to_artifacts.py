import shutil
import os

src_dir = r"c:\Users\xavit\Desktop\Sebas\Universidad\Octavo Ciclo\Data mining\Trabajo_Creación_de_un_DataWarehouse"
dest_dir = r"C:\Users\xavit\.gemini\antigravity-ide\brain\42e384f9-c4cd-4903-8622-9e2e55e7ed18"

pages = [f"page_{i}.png" for i in range(82, 89)]
for page in pages:
    src_path = os.path.join(src_dir, page)
    dest_path = os.path.join(dest_dir, page)
    if os.path.exists(src_path):
        shutil.copy(src_path, dest_path)
        print(f"Copied {page} to artifacts")
    else:
        print(f"File {page} not found in source")
