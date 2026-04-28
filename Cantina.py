import sqlite3
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv

DB_NAME = "cantina_maranata.db"


CORES = {
    "fundo": "#f4f6f8",
    "card": "#ffffff",
    "primaria": "#1f6feb",
    "primaria_escura": "#174ea6",
    "texto": "#1f2937",
    "muted": "#6b7280",
    "sucesso": "#16a34a",
    "erro": "#dc2626",
    "borda": "#d1d5db",
}


def conectar():
    return sqlite3.connect(DB_NAME)


def dinheiro(valor):
    return f"R$ {valor:.2f}".replace(".", ",")


def criar_banco():
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pessoas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cidade TEXT,
            telefone TEXT,
            pago INTEGER DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS produtos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            preco REAL NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS consumos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pessoa_id INTEGER NOT NULL,
            produto_id INTEGER NOT NULL,
            quantidade INTEGER NOT NULL,
            preco_unitario REAL NOT NULL,
            data_hora TEXT NOT NULL,
            FOREIGN KEY (pessoa_id) REFERENCES pessoas(id),
            FOREIGN KEY (produto_id) REFERENCES produtos(id)
        )
    """)

    conn.commit()
    conn.close()


class CantinaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Cantina Maranata")
        self.root.geometry("1180x720")
        self.root.minsize(1050, 640)
        self.root.configure(bg=CORES["fundo"])

        criar_banco()
        self.configurar_estilo()
        self.criar_interface()

        self.carregar_pessoas()
        self.carregar_produtos()
        self.carregar_consumos_recentes()
        self.carregar_relatorio()

    def configurar_estilo(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("TFrame", background=CORES["fundo"])
        style.configure("Card.TFrame", background=CORES["card"])
        style.configure("TLabel", background=CORES["fundo"], foreground=CORES["texto"], font=("Segoe UI", 10))
        style.configure("Card.TLabel", background=CORES["card"], foreground=CORES["texto"], font=("Segoe UI", 10))
        style.configure("Title.TLabel", background=CORES["fundo"], foreground=CORES["texto"], font=("Segoe UI", 22, "bold"))
        style.configure("Subtitle.TLabel", background=CORES["fundo"], foreground=CORES["muted"], font=("Segoe UI", 10))
        style.configure("Metric.TLabel", background=CORES["card"], foreground=CORES["texto"], font=("Segoe UI", 17, "bold"))
        style.configure("MetricTitle.TLabel", background=CORES["card"], foreground=CORES["muted"], font=("Segoe UI", 9))

        style.configure("TButton", font=("Segoe UI", 10), padding=(12, 7))
        style.configure("Primary.TButton", background=CORES["primaria"], foreground="white")
        style.configure("Success.TButton", background=CORES["sucesso"], foreground="white")
        style.configure("Danger.TButton", background=CORES["erro"], foreground="white")

        style.configure("TNotebook", background=CORES["fundo"], borderwidth=0)
        style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=(16, 9))

        style.configure("Treeview", font=("Segoe UI", 10), rowheight=30)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    def criar_interface(self):
        topo = ttk.Frame(self.root)
        topo.pack(fill="x", padx=18, pady=(16, 6))

        ttk.Label(topo, text="Cantina Maranata", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            topo,
            text="Sistema offline para controle de consumo, pagamentos e relatório final.",
            style="Subtitle.TLabel"
        ).pack(anchor="w")

        self.criar_cards_resumo()

        self.abas = ttk.Notebook(self.root)
        self.abas.pack(fill="both", expand=True, padx=18, pady=12)

        self.aba_consumo = ttk.Frame(self.abas)
        self.aba_relatorio = ttk.Frame(self.abas)
        self.aba_pessoas = ttk.Frame(self.abas)
        self.aba_produtos = ttk.Frame(self.abas)

        self.abas.add(self.aba_consumo, text="🛒 Lançar consumo")
        self.abas.add(self.aba_relatorio, text="💰 Pagamentos")
        self.abas.add(self.aba_pessoas, text="👥 Pessoas")
        self.abas.add(self.aba_produtos, text="📦 Produtos")

        self.criar_aba_consumo()
        self.criar_aba_relatorio()
        self.criar_aba_pessoas()
        self.criar_aba_produtos()

    def criar_cards_resumo(self):
        cards = ttk.Frame(self.root)
        cards.pack(fill="x", padx=18, pady=8)

        self.card_total = self.criar_card(cards, "Total consumido", "R$ 0,00")
        self.card_pendente = self.criar_card(cards, "Pendente", "R$ 0,00")
        self.card_pago = self.criar_card(cards, "Pago", "R$ 0,00")
        self.card_pessoas = self.criar_card(cards, "Pessoas cadastradas", "0")

    def criar_card(self, parent, titulo, valor):
        frame = ttk.Frame(parent, style="Card.TFrame", padding=16)
        frame.pack(side="left", fill="x", expand=True, padx=6)

        ttk.Label(frame, text=titulo, style="MetricTitle.TLabel").pack(anchor="w")
        label = ttk.Label(frame, text=valor, style="Metric.TLabel")
        label.pack(anchor="w", pady=(6, 0))
        return label

    def card_form(self, parent, titulo):
        frame = ttk.LabelFrame(parent, text=titulo, padding=12)
        frame.pack(fill="x", padx=10, pady=10)
        return frame

    def configurar_coluna(self, tabela, coluna, titulo, largura):
        tabela.heading(coluna, text=titulo)
        tabela.column(coluna, width=largura, anchor="w")

    def criar_aba_consumo(self):
        frame = self.card_form(self.aba_consumo, "Registrar consumo")

        ttk.Label(frame, text="Buscar pessoa").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        self.busca_pessoa = ttk.Entry(frame, width=38)
        self.busca_pessoa.grid(row=1, column=0, sticky="we", padx=5, pady=3)
        self.busca_pessoa.bind("<KeyRelease>", lambda e: self.atualizar_combo_pessoas())

        ttk.Label(frame, text="Pessoa").grid(row=0, column=1, sticky="w", padx=5, pady=3)
        self.combo_pessoas = ttk.Combobox(frame, width=45, state="readonly")
        self.combo_pessoas.grid(row=1, column=1, sticky="we", padx=5, pady=3)

        ttk.Label(frame, text="Produto").grid(row=0, column=2, sticky="w", padx=5, pady=3)
        self.combo_produtos = ttk.Combobox(frame, width=35, state="readonly")
        self.combo_produtos.grid(row=1, column=2, sticky="we", padx=5, pady=3)

        ttk.Label(frame, text="Qtd").grid(row=0, column=3, sticky="w", padx=5, pady=3)
        self.quantidade_consumo = ttk.Entry(frame, width=8)
        self.quantidade_consumo.insert(0, "1")
        self.quantidade_consumo.grid(row=1, column=3, sticky="we", padx=5, pady=3)

        ttk.Button(
            frame,
            text="Adicionar consumo",
            style="Primary.TButton",
            command=self.adicionar_consumo
        ).grid(row=1, column=4, padx=5, pady=3)

        for i in range(3):
            frame.columnconfigure(i, weight=1)

        ttk.Label(
            self.aba_consumo,
            text="Últimos consumos lançados",
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", padx=12, pady=(8, 0))

        self.tabela_consumos = ttk.Treeview(
            self.aba_consumo,
            columns=("data", "pessoa", "produto", "quantidade", "valor"),
            show="headings"
        )
        self.configurar_coluna(self.tabela_consumos, "data", "Data/Hora", 150)
        self.configurar_coluna(self.tabela_consumos, "pessoa", "Pessoa", 330)
        self.configurar_coluna(self.tabela_consumos, "produto", "Produto", 240)
        self.configurar_coluna(self.tabela_consumos, "quantidade", "Qtd", 70)
        self.configurar_coluna(self.tabela_consumos, "valor", "Valor", 120)
        self.tabela_consumos.pack(fill="both", expand=True, padx=10, pady=10)

    def criar_aba_relatorio(self):
        barra = ttk.Frame(self.aba_relatorio)
        barra.pack(fill="x", padx=10, pady=10)

        ttk.Label(barra, text="Buscar").pack(side="left", padx=(0, 5))
        self.busca_relatorio = ttk.Entry(barra, width=36)
        self.busca_relatorio.pack(side="left", padx=5)
        self.busca_relatorio.bind("<KeyRelease>", lambda e: self.carregar_relatorio())

        ttk.Button(barra, text="Atualizar", command=self.carregar_relatorio).pack(side="left", padx=5)
        ttk.Button(barra, text="Marcar como pago", style="Success.TButton", command=self.marcar_pago).pack(side="left", padx=5)
        ttk.Button(barra, text="Voltar para pendente", style="Danger.TButton", command=self.marcar_pendente).pack(side="left", padx=5)
        ttk.Button(barra, text="Exportar CSV", command=self.exportar_relatorio_csv).pack(side="right", padx=5)

        self.tabela_relatorio = ttk.Treeview(
            self.aba_relatorio,
            columns=("id", "nome", "cidade", "telefone", "total", "status"),
            show="headings"
        )
        self.configurar_coluna(self.tabela_relatorio, "id", "ID", 50)
        self.configurar_coluna(self.tabela_relatorio, "nome", "Nome", 330)
        self.configurar_coluna(self.tabela_relatorio, "cidade", "Cidade", 170)
        self.configurar_coluna(self.tabela_relatorio, "telefone", "Telefone", 150)
        self.configurar_coluna(self.tabela_relatorio, "total", "Total a pagar", 140)
        self.configurar_coluna(self.tabela_relatorio, "status", "Status", 120)

        self.tabela_relatorio.tag_configure("pago", foreground=CORES["sucesso"])
        self.tabela_relatorio.tag_configure("pendente", foreground=CORES["erro"])

        self.tabela_relatorio.pack(fill="both", expand=True, padx=10, pady=10)

    def criar_aba_pessoas(self):
        frame = self.card_form(self.aba_pessoas, "Cadastrar pessoa ou importar lista")

        ttk.Label(frame, text="Nome completo").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        self.nome_pessoa = ttk.Entry(frame, width=40)
        self.nome_pessoa.grid(row=1, column=0, sticky="we", padx=5, pady=3)

        ttk.Label(frame, text="Cidade").grid(row=0, column=1, sticky="w", padx=5, pady=3)
        self.cidade_pessoa = ttk.Entry(frame, width=25)
        self.cidade_pessoa.grid(row=1, column=1, sticky="we", padx=5, pady=3)

        ttk.Label(frame, text="Telefone").grid(row=0, column=2, sticky="w", padx=5, pady=3)
        self.telefone_pessoa = ttk.Entry(frame, width=20)
        self.telefone_pessoa.grid(row=1, column=2, sticky="we", padx=5, pady=3)

        ttk.Button(frame, text="Salvar pessoa", style="Primary.TButton", command=self.salvar_pessoa).grid(row=1, column=3, padx=5, pady=3)
        ttk.Button(frame, text="Importar CSV", command=self.importar_pessoas_csv).grid(row=1, column=4, padx=5, pady=3)

        for i in range(3):
            frame.columnconfigure(i, weight=1)

        ttk.Label(
            self.aba_pessoas,
            text="Pessoas cadastradas",
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", padx=12, pady=(8, 0))

        self.tabela_pessoas = ttk.Treeview(
            self.aba_pessoas,
            columns=("id", "nome", "cidade", "telefone", "pago"),
            show="headings"
        )
        self.configurar_coluna(self.tabela_pessoas, "id", "ID", 50)
        self.configurar_coluna(self.tabela_pessoas, "nome", "Nome", 360)
        self.configurar_coluna(self.tabela_pessoas, "cidade", "Cidade", 180)
        self.configurar_coluna(self.tabela_pessoas, "telefone", "Telefone", 150)
        self.configurar_coluna(self.tabela_pessoas, "pago", "Pago", 80)
        self.tabela_pessoas.pack(fill="both", expand=True, padx=10, pady=10)

    def criar_aba_produtos(self):
        frame = self.card_form(self.aba_produtos, "Cadastrar produtos da cantina")

        ttk.Label(frame, text="Produto").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        self.nome_produto = ttk.Entry(frame, width=42)
        self.nome_produto.grid(row=1, column=0, sticky="we", padx=5, pady=3)

        ttk.Label(frame, text="Preço").grid(row=0, column=1, sticky="w", padx=5, pady=3)
        self.preco_produto = ttk.Entry(frame, width=16)
        self.preco_produto.grid(row=1, column=1, sticky="we", padx=5, pady=3)

        ttk.Button(frame, text="Salvar produto", style="Primary.TButton", command=self.salvar_produto).grid(row=1, column=2, padx=5, pady=3)

        frame.columnconfigure(0, weight=1)

        ttk.Label(
            self.aba_produtos,
            text="Produtos cadastrados",
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", padx=12, pady=(8, 0))

        self.tabela_produtos = ttk.Treeview(
            self.aba_produtos,
            columns=("id", "nome", "preco"),
            show="headings"
        )
        self.configurar_coluna(self.tabela_produtos, "id", "ID", 50)
        self.configurar_coluna(self.tabela_produtos, "nome", "Produto", 430)
        self.configurar_coluna(self.tabela_produtos, "preco", "Preço", 130)
        self.tabela_produtos.pack(fill="both", expand=True, padx=10, pady=10)

    def atualizar_cards(self):
        conn = conectar()
        cursor = conn.cursor()

        cursor.execute("SELECT COALESCE(SUM(quantidade * preco_unitario), 0) FROM consumos")
        total = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COALESCE(SUM(total), 0)
            FROM (
                SELECT p.id, p.pago, COALESCE(SUM(c.quantidade * c.preco_unitario), 0) AS total
                FROM pessoas p
                LEFT JOIN consumos c ON c.pessoa_id = p.id
                GROUP BY p.id
            )
            WHERE pago = 0
        """)
        pendente = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COALESCE(SUM(total), 0)
            FROM (
                SELECT p.id, p.pago, COALESCE(SUM(c.quantidade * c.preco_unitario), 0) AS total
                FROM pessoas p
                LEFT JOIN consumos c ON c.pessoa_id = p.id
                GROUP BY p.id
            )
            WHERE pago = 1
        """)
        pago = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM pessoas")
        pessoas = cursor.fetchone()[0]

        conn.close()

        self.card_total.config(text=dinheiro(total))
        self.card_pendente.config(text=dinheiro(pendente))
        self.card_pago.config(text=dinheiro(pago))
        self.card_pessoas.config(text=str(pessoas))

    def salvar_pessoa(self):
        nome = self.nome_pessoa.get().strip()
        cidade = self.cidade_pessoa.get().strip()
        telefone = self.telefone_pessoa.get().strip()

        if not nome:
            messagebox.showwarning("Atenção", "Informe o nome da pessoa.")
            return

        conn = conectar()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO pessoas (nome, cidade, telefone) VALUES (?, ?, ?)",
            (nome, cidade, telefone)
        )
        conn.commit()
        conn.close()

        self.nome_pessoa.delete(0, tk.END)
        self.cidade_pessoa.delete(0, tk.END)
        self.telefone_pessoa.delete(0, tk.END)

        self.carregar_pessoas()
        self.carregar_relatorio()
        messagebox.showinfo("Salvo", "Pessoa cadastrada com sucesso.")

    def importar_pessoas_csv(self):
        caminho = filedialog.askopenfilename(
            title="Selecionar CSV",
            filetypes=[("Arquivos CSV", "*.csv")]
        )

        if not caminho:
            return

        try:
            conn = conectar()
            cursor = conn.cursor()
            total = 0

            with open(caminho, newline="", encoding="utf-8-sig") as arquivo:
                leitor = csv.DictReader(arquivo)

                for linha in leitor:
                    nome = linha.get("nome") or linha.get("Nome") or linha.get("NOME")
                    cidade = linha.get("cidade") or linha.get("Cidade") or linha.get("CIDADE") or ""
                    telefone = linha.get("telefone") or linha.get("Telefone") or linha.get("TELEFONE") or ""

                    if nome:
                        cursor.execute(
                            "INSERT INTO pessoas (nome, cidade, telefone) VALUES (?, ?, ?)",
                            (nome.strip(), cidade.strip(), telefone.strip())
                        )
                        total += 1

            conn.commit()
            conn.close()

            self.carregar_pessoas()
            self.carregar_relatorio()
            messagebox.showinfo("Sucesso", f"{total} pessoas importadas com sucesso.")

        except Exception as erro:
            messagebox.showerror("Erro", f"Erro ao importar CSV: {erro}")

    def salvar_produto(self):
        nome = self.nome_produto.get().strip()
        preco_texto = self.preco_produto.get().strip().replace(",", ".")

        if not nome or not preco_texto:
            messagebox.showwarning("Atenção", "Informe o nome e o preço do produto.")
            return

        try:
            preco = float(preco_texto)
        except ValueError:
            messagebox.showwarning("Atenção", "Preço inválido. Exemplo: 5,00")
            return

        conn = conectar()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO produtos (nome, preco) VALUES (?, ?)",
            (nome, preco)
        )
        conn.commit()
        conn.close()

        self.nome_produto.delete(0, tk.END)
        self.preco_produto.delete(0, tk.END)

        self.carregar_produtos()
        messagebox.showinfo("Salvo", "Produto cadastrado com sucesso.")

    def carregar_pessoas(self):
        for item in self.tabela_pessoas.get_children():
            self.tabela_pessoas.delete(item)

        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("SELECT id, nome, cidade, telefone, pago FROM pessoas ORDER BY nome")
        pessoas = cursor.fetchall()
        conn.close()

        self.pessoas = pessoas

        for pessoa in pessoas:
            status = "Sim" if pessoa[4] else "Não"
            self.tabela_pessoas.insert(
                "",
                tk.END,
                values=(pessoa[0], pessoa[1], pessoa[2], pessoa[3], status)
            )

        self.atualizar_combo_pessoas()
        self.atualizar_cards()

    def carregar_produtos(self):
        for item in self.tabela_produtos.get_children():
            self.tabela_produtos.delete(item)

        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("SELECT id, nome, preco FROM produtos ORDER BY nome")
        produtos = cursor.fetchall()
        conn.close()

        self.produtos = produtos

        for produto in produtos:
            self.tabela_produtos.insert(
                "",
                tk.END,
                values=(produto[0], produto[1], dinheiro(produto[2]))
            )

        self.combo_produtos["values"] = [
            f"{p[0]} - {p[1]} - {dinheiro(p[2])}" for p in produtos
        ]

        if produtos:
            self.combo_produtos.current(0)

    def atualizar_combo_pessoas(self):
        busca = self.busca_pessoa.get().strip().lower() if hasattr(self, "busca_pessoa") else ""
        opcoes = []

        for pessoa in getattr(self, "pessoas", []):
            texto = f"{pessoa[1]} {pessoa[2]} {pessoa[3]}".lower()

            if busca in texto:
                opcoes.append(f"{pessoa[0]} - {pessoa[1]} - {pessoa[2]}")

        self.combo_pessoas["values"] = opcoes

        if opcoes:
            self.combo_pessoas.current(0)

    def adicionar_consumo(self):
        pessoa_valor = self.combo_pessoas.get()
        produto_valor = self.combo_produtos.get()
        quantidade_texto = self.quantidade_consumo.get().strip()

        if not pessoa_valor or not produto_valor:
            messagebox.showwarning("Atenção", "Selecione a pessoa e o produto.")
            return

        try:
            pessoa_id = int(pessoa_valor.split(" - ")[0])
            produto_id = int(produto_valor.split(" - ")[0])
            quantidade = int(quantidade_texto)

            if quantidade <= 0:
                raise ValueError

        except ValueError:
            messagebox.showwarning("Atenção", "Quantidade inválida.")
            return

        produto = next((p for p in self.produtos if p[0] == produto_id), None)

        if not produto:
            messagebox.showerror("Erro", "Produto não encontrado.")
            return

        preco = produto[2]
        agora = datetime.now().strftime("%d/%m/%Y %H:%M")

        conn = conectar()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO consumos 
            (pessoa_id, produto_id, quantidade, preco_unitario, data_hora) 
            VALUES (?, ?, ?, ?, ?)
            """,
            (pessoa_id, produto_id, quantidade, preco, agora)
        )
        conn.commit()
        conn.close()

        self.quantidade_consumo.delete(0, tk.END)
        self.quantidade_consumo.insert(0, "1")
        self.busca_pessoa.delete(0, tk.END)
        self.busca_pessoa.focus_set()

        self.carregar_consumos_recentes()
        self.carregar_relatorio()

        messagebox.showinfo("Adicionado", f"Consumo lançado: {quantidade}x {produto[1]}.")

    def carregar_consumos_recentes(self):
        for item in self.tabela_consumos.get_children():
            self.tabela_consumos.delete(item)

        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                c.data_hora,
                p.nome,
                pr.nome,
                c.quantidade,
                c.quantidade * c.preco_unitario
            FROM consumos c
            JOIN pessoas p ON p.id = c.pessoa_id
            JOIN produtos pr ON pr.id = c.produto_id
            ORDER BY c.id DESC
            LIMIT 100
        """)

        consumos = cursor.fetchall()
        conn.close()

        for consumo in consumos:
            self.tabela_consumos.insert(
                "",
                tk.END,
                values=(
                    consumo[0],
                    consumo[1],
                    consumo[2],
                    consumo[3],
                    dinheiro(consumo[4])
                )
            )

    def carregar_relatorio(self):
        for item in self.tabela_relatorio.get_children():
            self.tabela_relatorio.delete(item)

        busca = self.busca_relatorio.get().strip().lower() if hasattr(self, "busca_relatorio") else ""

        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                p.id,
                p.nome,
                p.cidade,
                p.telefone,
                COALESCE(SUM(c.quantidade * c.preco_unitario), 0) AS total,
                p.pago
            FROM pessoas p
            LEFT JOIN consumos c ON c.pessoa_id = p.id
            GROUP BY p.id, p.nome, p.cidade, p.telefone, p.pago
            ORDER BY p.nome
        """)

        linhas = cursor.fetchall()
        conn.close()

        for linha in linhas:
            texto_busca = f"{linha[1]} {linha[2]} {linha[3]}".lower()

            if busca and busca not in texto_busca:
                continue

            status = "Pago" if linha[5] else "Pendente"
            tag = "pago" if linha[5] else "pendente"

            self.tabela_relatorio.insert(
                "",
                tk.END,
                values=(
                    linha[0],
                    linha[1],
                    linha[2],
                    linha[3],
                    dinheiro(linha[4]),
                    status
                ),
                tags=(tag,)
            )

        self.atualizar_cards()

    def marcar_pago(self):
        self.alterar_status_pagamento(1)

    def marcar_pendente(self):
        self.alterar_status_pagamento(0)

    def alterar_status_pagamento(self, pago):
        selecionado = self.tabela_relatorio.selection()

        if not selecionado:
            messagebox.showwarning("Atenção", "Selecione uma pessoa no relatório.")
            return

        valores = self.tabela_relatorio.item(selecionado[0], "values")
        pessoa_id = valores[0]
        nome = valores[1]

        conn = conectar()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE pessoas SET pago = ? WHERE id = ?",
            (pago, pessoa_id)
        )
        conn.commit()
        conn.close()

        self.carregar_pessoas()
        self.carregar_relatorio()

        status = "pago" if pago else "pendente"
        messagebox.showinfo("Atualizado", f"{nome} foi marcado como {status}.")

    def exportar_relatorio_csv(self):
        caminho = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("Arquivos CSV", "*.csv")],
            title="Salvar relatório"
        )

        if not caminho:
            return

        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                p.nome,
                p.cidade,
                p.telefone,
                COALESCE(SUM(c.quantidade * c.preco_unitario), 0) AS total,
                CASE WHEN p.pago = 1 THEN 'Pago' ELSE 'Pendente' END AS status
            FROM pessoas p
            LEFT JOIN consumos c ON c.pessoa_id = p.id
            GROUP BY p.id, p.nome, p.cidade, p.telefone, p.pago
            ORDER BY p.nome
        """)

        linhas = cursor.fetchall()
        conn.close()

        with open(caminho, "w", newline="", encoding="utf-8-sig") as arquivo:
            escritor = csv.writer(arquivo, delimiter=";")
            escritor.writerow(["Nome", "Cidade", "Telefone", "Total", "Status"])

            for linha in linhas:
                escritor.writerow([
                    linha[0],
                    linha[1],
                    linha[2],
                    dinheiro(linha[3]),
                    linha[4]
                ])

        messagebox.showinfo("Sucesso", "Relatório exportado com sucesso.")


if __name__ == "__main__":
    root = tk.Tk()
    app = CantinaApp(root)
    root.mainloop()
