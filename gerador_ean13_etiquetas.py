import tkinter as tk
from tkinter import filedialog, messagebox
import barcode
from barcode.writer import ImageWriter
from PIL import ImageFont
import os
import sys
import tempfile
import threading
import time

from reportlab.platypus import SimpleDocTemplate, Image as RLImage, Spacer, Table, TableStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


# ================= CORREÇÃO PYINSTALLER =================

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


ImageFont.load_default()


# ================= SPLASH SCREEN =================

class Splash(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.overrideredirect(True)
        self.configure(bg="white")

        largura = 400
        altura = 200
        x = (self.winfo_screenwidth() // 2) - (largura // 2)
        y = (self.winfo_screenheight() // 2) - (altura // 2)
        self.geometry(f"{largura}x{altura}+{x}+{y}")

        label = tk.Label(self, text="Gerador de EAN-13\nCarregando...", font=("Arial", 16, "bold"), bg="white")
        label.pack(expand=True)


# ================= FUNÇÕES =================

def carregar_txt():
    caminho = filedialog.askopenfilename(
        title="Selecionar arquivo .txt",
        filetypes=[("Arquivo de Texto", "*.txt")]
    )

    if not caminho:
        return

    try:
        with open(caminho, "r", encoding="utf-8") as f:
            conteudo = f.read()

        text_numeros.delete("1.0", tk.END)
        text_numeros.insert(tk.END, conteudo)

    except Exception as e:
        messagebox.showerror("Erro", f"Não foi possível ler o arquivo:\n{e}")


def gerar_barcodes_pdf():
    texto = text_numeros.get("1.0", tk.END).strip()

    if not texto:
        messagebox.showerror("Erro", "Cole os números ou carregue um .txt antes de gerar o PDF.")
        return

    try:
        linhas = [linha.strip() for linha in texto.splitlines() if linha.strip()]

        if not linhas:
            messagebox.showerror("Erro", "Nenhum número válido encontrado.")
            return

        temp_dir = tempfile.mkdtemp()

        # fonte para ReportLab
        fonte_path = resource_path("arial.ttf")
        pdfmetrics.registerFont(TTFont("Arial", fonte_path))

        dados_tabela = []

        for i, numero in enumerate(linhas):
            if not numero.isdigit():
                continue

            if len(numero) < 12:
                continue

            if len(numero) == 13:
                numero = numero[:12]

            ean = barcode.get("ean13", numero, writer=ImageWriter())
            caminho_base = os.path.join(temp_dir, f"barcode_{i}")
            caminho_img = ean.save(caminho_base)

            img = RLImage(caminho_img)

            # 6cm sem distorção
            largura_desejada = 60 * mm
            proporcao = img.imageHeight / img.imageWidth
            altura_calculada = largura_desejada * proporcao

            img.drawWidth = largura_desejada
            img.drawHeight = altura_calculada

            dados_tabela.append([img])

        if not dados_tabela:
            messagebox.showerror("Erro", "Nenhum número válido foi processado.")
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
        messagebox.showerror("Erro", f"Ocorreu um erro:\n{e}")


# ================= INTERFACE =================

def iniciar_app():
    splash = Splash(root)
    root.withdraw()

    def carregar():
        time.sleep(1.5)
        splash.destroy()
        root.deiconify()

    threading.Thread(target=carregar).start()


root = tk.Tk()
root.title("Gerador de EAN-13 (Etiquetas)")
root.minsize(500, 420)

root.rowconfigure(0, weight=1)
root.columnconfigure(0, weight=1)

frame = tk.Frame(root, padx=20, pady=20)
frame.grid(row=0, column=0, sticky="nsew")

frame.rowconfigure(2, weight=1)
frame.columnconfigure(0, weight=1)

titulo = tk.Label(frame, text="Gerador de Códigos de Barras EAN-13", font=("Arial", 14, "bold"))
titulo.grid(row=0, column=0, pady=(0, 10), sticky="n")

label = tk.Label(
    frame,
    text="Cole os números abaixo ou carregue um arquivo .txt (um por linha):",
    justify="center"
)
label.grid(row=1, column=0, pady=(0, 5), sticky="n")

text_numeros = tk.Text(frame)
text_numeros.grid(row=2, column=0, pady=10, sticky="nsew")

btn_frame = tk.Frame(frame)
btn_frame.grid(row=3, column=0, pady=5, sticky="ew")
btn_frame.columnconfigure(0, weight=1)
btn_frame.columnconfigure(1, weight=1)

btn_txt = tk.Button(btn_frame, text="Carregar .TXT", command=carregar_txt, height=2)
btn_txt.grid(row=0, column=0, padx=5, sticky="ew")

btn_pdf = tk.Button(btn_frame, text="Gerar PDF", command=gerar_barcodes_pdf, height=2)
btn_pdf.grid(row=0, column=1, padx=5, sticky="ew")

rodape_ui = tk.Label(
    frame,
    text="Desenvolvido por Willian Wiggers | wwspider.com.br",
    fg="green",
    cursor="hand2"
)
rodape_ui.grid(row=4, column=0, pady=(10, 0), sticky="s")

rodape_ui.bind("<Button-1>", lambda e: os.system("start https://wwspider.com.br"))

iniciar_app()
root.mainloop()
