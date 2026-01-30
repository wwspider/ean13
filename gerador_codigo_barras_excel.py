import tkinter as tk
from tkinter import filedialog, messagebox
import openpyxl
from openpyxl.drawing.image import Image as XLImage
import barcode
from barcode.writer import ImageWriter
from PIL import ImageFont
import os
import tempfile
import sys

# ================= PYINSTALLER SAFE =================

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

ImageFont.load_default()

# ================= FUNÇÃO PRINCIPAL =================

def processar_excel():
    caminho = filedialog.askopenfilename(
        title="Selecionar arquivo Excel",
        filetypes=[("Arquivo Excel", "*.xlsx")]
    )

    if not caminho:
        return

    try:
        wb = openpyxl.load_workbook(caminho)
        ws = wb.active

        # localizar coluna EAN/UPC
        col_ean = None
        for col in range(1, ws.max_column + 1):
            valor = ws.cell(row=1, column=col).value
            if valor and str(valor).strip().upper() == "EAN/UPC":
                col_ean = col
                break

        if not col_ean:
            messagebox.showerror("Erro", "Coluna 'EAN/UPC' não encontrada.")
            return

        col_barcode = ws.max_column + 1
        ws.cell(row=1, column=col_barcode).value = "CÓDIGO DE BARRAS"

        temp_dir = tempfile.mkdtemp()

        for row in range(2, ws.max_row + 1):
            valor = ws.cell(row=row, column=col_ean).value
            if not valor:
                continue

            numero = str(valor).strip()
            if not numero.isdigit():
                continue

            if len(numero) < 12:
                continue

            if len(numero) == 13:
                numero = numero[:12]

            try:
                ean = barcode.get("ean13", numero, writer=ImageWriter())
                caminho_img = ean.save(os.path.join(temp_dir, f"barcode_{row}"))

                img = XLImage(caminho_img)
                img.width = 150
                img.height = 60

                ws.add_image(img, ws.cell(row=row, column=col_barcode).coordinate)
            except Exception as e:
                print(f"Erro na linha {row}: {e}")

        salvar = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Arquivo Excel", "*.xlsx")],
            title="Salvar novo arquivo Excel"
        )

        if not salvar:
            return

        wb.save(salvar)
        messagebox.showinfo("Sucesso", f"Arquivo gerado com sucesso:\n{salvar}")

    except Exception as e:
        messagebox.showerror("Erro", f"Ocorreu um erro:\n{e}")


# ================= INTERFACE =================

root = tk.Tk()
root.title("Gerador de Código de Barras no Excel")
root.geometry("500x300")
root.minsize(450, 250)

frame = tk.Frame(root, padx=20, pady=20)
frame.pack(expand=True, fill="both")

frame.columnconfigure(0, weight=1)

label = tk.Label(
    frame,
    text="Selecione um arquivo Excel (.xlsx) com a coluna EAN/UPC.\nO sistema irá criar uma nova coluna com o código de barras.",
    justify="center"
)
label.grid(row=0, column=0, pady=(0, 20))

btn = tk.Button(
    frame,
    text="📂 Selecionar Excel e Gerar Códigos de Barras",
    command=processar_excel,
    height=2
)
btn.grid(row=1, column=0, sticky="ew")

rodape = tk.Label(
    frame,
    text="Desenvolvido por Willian Wiggers | wwspider.com.br",
    fg="green",
    cursor="hand2"
)
rodape.grid(row=2, column=0, pady=(20, 0))

rodape.bind("<Button-1>", lambda e: os.system("start https://wwspider.com.br"))

root.mainloop()
