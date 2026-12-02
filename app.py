import csv
import io
import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, Response

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "stockflow-unisa-2026-chave-segura")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS produtos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT NOT NULL UNIQUE,
            nome TEXT NOT NULL,
            categoria TEXT NOT NULL,
            quantidade INTEGER NOT NULL DEFAULT 0 CHECK (quantidade >= 0),
            estoque_minimo INTEGER NOT NULL DEFAULT 5 CHECK (estoque_minimo >= 0),
            preco_unitario REAL NOT NULL DEFAULT 0.0 CHECK (preco_unitario >= 0),
            criado_em TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS movimentacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            produto_id INTEGER NOT NULL,
            tipo TEXT NOT NULL CHECK (tipo IN ('ENTRADA', 'SAIDA')),
            quantidade INTEGER NOT NULL CHECK (quantidade > 0),
            observacao TEXT,
            data_hora TEXT NOT NULL,
            FOREIGN KEY (produto_id) REFERENCES produtos (id) ON DELETE CASCADE
        )
    """)

    # Seed initial sample data only if table is empty
    total = cur.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
    if total == 0:
        agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        amostras = [
            ("INF-001", "Teclado Mecânico USB ABNT2", "Informática", 18, 5, 189.90, agora),
            ("INF-002", "Mouse Óptico Sem Fio 1600 DPI", "Informática", 4, 8, 64.50, agora),
            ("INF-003", "Cabo HDMI 2.0 2 Metros", "Acessórios", 32, 10, 29.90, agora),
            ("ESC-001", "Papel Sulfite A4 75g (Resma 500 fls)", "Escritório", 12, 6, 28.00, agora),
            ("ESC-002", "Toner Compatível Laser Preto", "Suprimentos", 2, 4, 95.00, agora),
            ("INF-004", "SSD NVMe 500GB M.2", "Armazenamento", 9, 4, 259.00, agora),
        ]
        cur.executemany(
            """
            INSERT INTO produtos (sku, nome, categoria, quantidade, estoque_minimo, preco_unitario, criado_em)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            amostras,
        )
        movs = [
            (1, "ENTRADA", 18, "Estoque inicial de cadastro", agora),
            (2, "ENTRADA", 10, "Compra fornecedor TechDistrib", agora),
            (2, "SAIDA", 6, "Venda balcão - Pedido #1042", agora),
            (5, "ENTRADA", 5, "Reposição mensal", agora),
            (5, "SAIDA", 3, "Venda corporativa - Pedido #1045", agora),
        ]
        cur.executemany(
            """
            INSERT INTO movimentacoes (produto_id, tipo, quantidade, observacao, data_hora)
            VALUES (?, ?, ?, ?, ?)
            """,
            movs,
        )

    conn.commit()
    conn.close()


@app.route("/")
def index():
    conn = get_db_connection()
    produtos = conn.execute("SELECT * FROM produtos ORDER BY nome ASC").fetchall()
    movimentacoes = conn.execute("""
        SELECT m.*, p.nome AS produto_nome, p.sku AS produto_sku
        FROM movimentacoes m
        JOIN produtos p ON m.produto_id = p.id
        ORDER BY m.id DESC
        LIMIT 8
    """).fetchall()
    conn.close()

    total_produtos = len(produtos)
    total_itens = sum(p["quantidade"] for p in produtos)
    valor_total = sum(p["quantidade"] * p["preco_unitario"] for p in produtos)
    alertas = [p for p in produtos if p["quantidade"] <= p["estoque_minimo"]]

    return render_template(
        "index.html",
        total_produtos=total_produtos,
        total_itens=total_itens,
        valor_total=valor_total,
        alertas=alertas,
        movimentacoes=movimentacoes,
    )


@app.route("/produtos")
def listar_produtos():
    busca = request.args.get("q", "").strip()
    categoria = request.args.get("categoria", "").strip()

    conn = get_db_connection()
    query = "SELECT * FROM produtos WHERE 1=1"
    params = []

    if busca:
        query += " AND (LOWER(nome) LIKE ? OR LOWER(sku) LIKE ?)"
        like_term = f"%{busca.lower()}%"
        params.extend([like_term, like_term])

    if categoria:
        query += " AND categoria = ?"
        params.append(categoria)

    query += " ORDER BY nome ASC"
    produtos = conn.execute(query, params).fetchall()
    categorias = [
        row["categoria"]
        for row in conn.execute("SELECT DISTINCT categoria FROM produtos ORDER BY categoria ASC").fetchall()
    ]
    conn.close()

    return render_template(
        "produtos.html",
        produtos=produtos,
        categorias=categorias,
        busca=busca,
        categoria_selecionada=categoria,
    )


@app.route("/produtos/novo", methods=["POST"])
def criar_produto():
    sku = request.form.get("sku", "").strip().upper()
    nome = request.form.get("nome", "").strip()
    categoria = request.form.get("categoria", "").strip()

    try:
        quantidade = int(request.form.get("quantidade", 0))
        estoque_minimo = int(request.form.get("estoque_minimo", 5))
        preco_unitario = float(request.form.get("preco_unitario", "0").replace(",", "."))
    except ValueError:
        flash("Valores numéricos inválidos. Verifique quantidade, mínimo e preço.", "danger")
        return redirect(url_for("listar_produtos"))

    if not sku or not nome or not categoria:
        flash("Preencha os campos obrigatórios: SKU, Nome e Categoria.", "danger")
        return redirect(url_for("listar_produtos"))

    if quantidade < 0 or estoque_minimo < 0 or preco_unitario < 0:
        flash("Quantidade, estoque mínimo e preço não podem ser negativos.", "danger")
        return redirect(url_for("listar_produtos"))

    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO produtos (sku, nome, categoria, quantidade, estoque_minimo, preco_unitario, criado_em)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (sku, nome, categoria, quantidade, estoque_minimo, preco_unitario, agora),
        )
        if quantidade > 0:
            cur.execute(
                """
                INSERT INTO movimentacoes (produto_id, tipo, quantidade, observacao, data_hora)
                VALUES (?, 'ENTRADA', ?, 'Saldo inicial no cadastro', ?)
                """,
                (cur.lastrowid, quantidade, agora),
            )
        conn.commit()
        flash(f"Produto '{nome}' cadastrado com sucesso.", "success")
    except sqlite3.IntegrityError:
        flash(f"Já existe um produto cadastrado com o código SKU '{sku}'.", "danger")
    finally:
        conn.close()

    return redirect(url_for("listar_produtos"))


@app.route("/produtos/<int:produto_id>/editar", methods=["POST"])
def editar_produto(produto_id):
    nome = request.form.get("nome", "").strip()
    categoria = request.form.get("categoria", "").strip()

    try:
        estoque_minimo = int(request.form.get("estoque_minimo", 5))
        preco_unitario = float(request.form.get("preco_unitario", "0").replace(",", "."))
    except ValueError:
        flash("Valores numéricos inválidos na edição.", "danger")
        return redirect(url_for("listar_produtos"))

    if not nome or not categoria or estoque_minimo < 0 or preco_unitario < 0:
        flash("Dados inválidos para atualização do produto.", "danger")
        return redirect(url_for("listar_produtos"))

    conn = get_db_connection()
    conn.execute(
        """
        UPDATE produtos
        SET nome = ?, categoria = ?, estoque_minimo = ?, preco_unitario = ?
        WHERE id = ?
        """,
        (nome, categoria, estoque_minimo, preco_unitario, produto_id),
    )
    conn.commit()
    conn.close()
    flash("Produto atualizado com sucesso.", "success")
    return redirect(url_for("listar_produtos"))


@app.route("/produtos/<int:produto_id>/excluir", methods=["POST"])
def excluir_produto(produto_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
    conn.commit()
    conn.close()
    flash("Produto removido do sistema.", "info")
    return redirect(url_for("listar_produtos"))


@app.route("/movimentacoes", methods=["GET", "POST"])
def movimentacoes():
    conn = get_db_connection()

    if request.method == "POST":
        try:
            produto_id = int(request.form.get("produto_id", 0))
            quantidade = int(request.form.get("quantidade", 0))
        except ValueError:
            conn.close()
            flash("Informe uma quantidade inteira válida.", "danger")
            return redirect(url_for("movimentacoes"))

        tipo = request.form.get("tipo", "").strip().upper()
        observacao = request.form.get("observacao", "").strip() or "Movimentação registrada via sistema"

        if tipo not in ("ENTRADA", "SAIDA") or quantidade <= 0:
            conn.close()
            flash("Tipo de movimentação inválido ou quantidade menor ou igual a zero.", "danger")
            return redirect(url_for("movimentacoes"))

        produto = conn.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
        if not produto:
            conn.close()
            flash("Produto não encontrado.", "danger")
            return redirect(url_for("movimentacoes"))

        if tipo == "SAIDA" and quantidade > produto["quantidade"]:
            conn.close()
            flash(
                f"Saldo insuficiente para '{produto['nome']}'. Disponível: {produto['quantidade']} unidade(s).",
                "danger",
            )
            return redirect(url_for("movimentacoes"))

        novo_saldo = produto["quantidade"] + quantidade if tipo == "ENTRADA" else produto["quantidade"] - quantidade
        agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn.execute("UPDATE produtos SET quantidade = ? WHERE id = ?", (novo_saldo, produto_id))
        conn.execute(
            """
            INSERT INTO movimentacoes (produto_id, tipo, quantidade, observacao, data_hora)
            VALUES (?, ?, ?, ?, ?)
            """,
            (produto_id, tipo, quantidade, observacao, agora),
        )
        conn.commit()
        conn.close()
        flash(f"{tipo.capitalize()} de {quantidade} unidade(s) registrada para '{produto['nome']}'.", "success")
        return redirect(url_for("movimentacoes"))

    produtos = conn.execute("SELECT * FROM produtos ORDER BY nome ASC").fetchall()
    historico = conn.execute("""
        SELECT m.*, p.nome AS produto_nome, p.sku AS produto_sku
        FROM movimentacoes m
        JOIN produtos p ON m.produto_id = p.id
        ORDER BY m.id DESC
    """).fetchall()
    conn.close()

    return render_template("movimentacoes.html", produtos=produtos, historico=historico)


@app.route("/exportar/csv")
def exportar_csv():
    conn = get_db_connection()
    produtos = conn.execute("SELECT * FROM produtos ORDER BY nome ASC").fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["ID", "SKU", "Nome", "Categoria", "Quantidade", "Estoque Minimo", "Preco Unitario (R$)", "Valor Total (R$)"])
    for p in produtos:
        total = p["quantidade"] * p["preco_unitario"]
        writer.writerow([
            p["id"], p["sku"], p["nome"], p["categoria"],
            p["quantidade"], p["estoque_minimo"],
            f"{p['preco_unitario']:.2f}", f"{total:.2f}"
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=relatorio_estoque_stockflow.csv"},
    )


@app.route("/api/produtos")
def api_produtos():
    conn = get_db_connection()
    produtos = [dict(row) for row in conn.execute("SELECT * FROM produtos ORDER BY nome ASC").fetchall()]
    conn.close()
    return jsonify({"total": len(produtos), "produtos": produtos})


init_db()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
