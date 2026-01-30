import tkinter as tk
from tkinter import ttk
from tkinter import filedialog, messagebox
import openpyxl
from openpyxl.drawing.image import Image as XLImage
import barcode
from barcode.writer import ImageWriter
from PIL import ImageFont
import os
import tempfile
import sys

from reportlab.platypus import SimpleDocTemplate, Image as RLImage, Spacer, Table, TableStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ================= PYINSTALLER SAFE =================

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

ImageFont.load_default()

# ================= FUNÇÃO EXCEL =================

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

        col_ean = None
        header_row = None

        for r in range(1, 6):
            for col in range(1, ws.max_column + 1):
                valor = ws.cell(row=r, column=col).value
                if valor and str(valor).strip().upper() == "EAN/UPC":
                    col_ean = col
                    header_row = r
                    break
            if col_ean:
                break

        if not col_ean:
            messagebox.showerror("Erro", "Coluna 'EAN/UPC' não encontrada nas 5 primeiras linhas.")
            return

        col_barcode = col_ean + 1
        ws.insert_cols(col_barcode)
        ws.cell(row=header_row, column=col_barcode).value = "CÓDIGO DE BARRAS"

        temp_dir = tempfile.mkdtemp()

        for row in range(header_row + 1, ws.max_row + 1):
            valor = ws.cell(row=row, column=col_ean).value
            if not valor:
                continue

            numero = str(valor).strip()
            if not numero.isdigit() or len(numero) < 12:
                continue

            if len(numero) == 13:
                numero = numero[:12]

            try:
                ean = barcode.get("ean13", numero, writer=ImageWriter())
                caminho_img = ean.save(os.path.join(temp_dir, f"barcode_{row}"))

                img = XLImage(caminho_img)
                img.width = 150
                img.height = 60

                cell_ref = ws.cell(row=row, column=col_barcode).coordinate
                ws.add_image(img, cell_ref)

                # Ajustar largura da coluna e altura da linha automaticamente
                ws.column_dimensions[openpyxl.utils.get_column_letter(col_barcode)].width = 28
                ws.row_dimensions[row].height = 55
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
        messagebox.showinfo("Sucesso", f"Arquivo Excel gerado com sucesso:\n{salvar}")

    except Exception as e:
        messagebox.showerror("Erro", f"Ocorreu um erro:\n{e}")


# ================= FUNÇÃO PDF (COLAR/TXT) =================

def gerar_pdf_manual():
    texto = text_numeros.get("1.0", tk.END).strip()

    if not texto:
        messagebox.showerror("Erro", "Cole os números antes de gerar o PDF.")
        return

    try:
        linhas = [linha.strip() for linha in texto.splitlines() if linha.strip()]

        temp_dir = tempfile.mkdtemp()

        fonte_path = resource_path("arial.ttf")
        pdfmetrics.registerFont(TTFont("Arial", fonte_path))

        dados_tabela = []

        for i, numero in enumerate(linhas):
            if not numero.isdigit() or len(numero) < 12:
                continue

            if len(numero) == 13:
                numero = numero[:12]

            ean = barcode.get("ean13", numero, writer=ImageWriter())
            caminho_img = ean.save(os.path.join(temp_dir, f"barcode_manual_{i}"))

            img = RLImage(caminho_img)
            largura_desejada = 60 * mm
            proporcao = img.imageHeight / img.imageWidth
            altura_calculada = largura_desejada * proporcao

            img.drawWidth = largura_desejada
            img.drawHeight = altura_calculada

            dados_tabela.append([img])

        if not dados_tabela:
            messagebox.showerror("Erro", "Nenhum número válido encontrado.")
            return

        salvar_pdf = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("Arquivo PDF", "*.pdf")],
            title="Salvar PDF"
        )

        if not salvar_pdf:
            return

        doc = SimpleDocTemplate(
            salvar_pdf,
            pagesize=A4,
            rightMargin=15,
            leftMargin=15,
            topMargin=20,
            bottomMargin=30
        )

        tabela = Table(dados_tabela, colWidths=[70 * mm])
        tabela.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ]))

        elementos = [tabela, Spacer(1, 20)]
        doc.build(elementos)

        messagebox.showinfo("Sucesso", f"PDF gerado com sucesso:\n{salvar_pdf}")

    except Exception as e:
        messagebox.showerror("Erro", f"Erro ao gerar PDF:\n{e}")


# ================= INTERFACE =================

root = tk.Tk()
root.title("Gerador Unificado de Códigos de Barras")
root.geometry("700x500")
root.minsize(650, 480)

notebook = tk.ttk.Notebook(root)
notebook.pack(expand=True, fill="both")

# Aba Excel
aba_excel = tk.Frame(notebook, padx=20, pady=20)
notebook.add(aba_excel, text="Excel (EAN/UPC → Código de Barras)")

lbl_excel = tk.Label(
    aba_excel,
    text="Selecione um arquivo Excel (.xlsx) com a coluna EAN/UPC para gerar a coluna CÓDIGO DE BARRAS",
    wraplength=500,
    justify="center"
)
lbl_excel.pack(pady=20)

btn_excel = tk.Button(
    aba_excel,
    text="📂 Selecionar Excel e Processar",
    command=processar_excel,
    height=2,
    width=40
)
btn_excel.pack()

# Aba Manual
aba_manual = tk.Frame(notebook, padx=20, pady=20)
notebook.add(aba_manual, text="Manual (Colar → PDF)")

lbl_manual = tk.Label(
    aba_manual,
    text="Cole os números EAN abaixo (um por linha) para gerar o PDF com códigos de barras:",
    wraplength=500,
    justify="center"
)
lbl_manual.pack(pady=(0, 10))

text_numeros = tk.Text(aba_manual, height=12)
text_numeros.pack(expand=True, fill="both", pady=10)

btn_pdf = tk.Button(
    aba_manual,
    text="🧾 Gerar PDF",
    command=gerar_pdf_manual,
    height=2,
    width=30
)
btn_pdf.pack()

rodape = tk.Label(
    root,
    text="Desenvolvido por Willian Wiggers | wwspider.com.br",
    fg="green",
    cursor="hand2"
)
rodape.pack(pady=10)

rodape.bind("<Button-1>", lambda e: os.system("start https://wwspider.com.br"))

root.mainloop()
