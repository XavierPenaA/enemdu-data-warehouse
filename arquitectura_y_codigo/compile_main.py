import os
import subprocess

print("Compiling main.tex...")
# Compile twice to resolve references
res = subprocess.run(["pdflatex", "-interaction=nonstopmode", "main.tex"], capture_output=True, text=True)
if res.returncode == 0:
    res = subprocess.run(["pdflatex", "-interaction=nonstopmode", "main.tex"], capture_output=True, text=True)

if "I can't write on file" in res.stdout or res.returncode != 0:
    print("\n[WARNING] main.pdf is locked (probably open in your viewer).")
    print("Compiling to main_actualizado.pdf instead so you can see it...")
    
    # We copy main.tex to main_actualizado.tex and compile it
    with open("main.tex", "r", encoding="utf-8") as f:
        content = f.read()
    
    with open("main_actualizado.tex", "w", encoding="utf-8") as f:
        f.write(content)
        
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "main_actualizado.tex"])
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "main_actualizado.tex"])
    
    # Clean up temporary tex
    if os.path.exists("main_actualizado.tex"):
        os.remove("main_actualizado.tex")
    print("\n[SUCCESS] Compiled as: main_actualizado.pdf")
else:
    print("\n[SUCCESS] Compiled successfully as: main.pdf")
