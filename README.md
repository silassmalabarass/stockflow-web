# StockFlow Web — Sistema Web de Controle de Estoque para Microempresas

Projeto Integrador: Programação WEB — Curso Superior de Tecnologia em Análise e Desenvolvimento de Sistemas (UNISA).

- **Autor:** Silas Lima do Nascimento (RA: 5825202)
- **Orientadora:** Prof. Ingrid Batista
- **Tecnologias:** Python 3, Flask, SQLite3, HTML5, CSS3 e JavaScript.

## Funcionalidades
1. **Dashboard gerencial:** total de produtos, quantidade de itens, valor estimado do estoque, alertas de reposição e histórico recente.
2. **Gestão de Produtos (CRUD):** cadastro, listagem, busca por nome/SKU, filtro por categoria e exclusão.
3. **Movimentações de Estoque:** registro de entradas e saídas com atualização automática de saldo e bloqueio de saldo negativo.
4. **Exportação e API:** exportação de inventário em formato CSV (`/exportar/csv`) e consulta JSON (`/api/produtos`).

## Como executar localmente

1. Certifique-se de ter o **Python 3.10+** instalado.
2. Clone o repositório ou extraia a pasta do projeto no CMD.
3. No terminal, dentro da pasta `stockflow_web`, instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
4. Execute a aplicação:
   ```bash
   python app.py
   ```
5. Acesse no navegador:
   ```
   http://127.0.0.1:5000
   ```
O banco de dados `database.db` (SQLite) é criado e populado automaticamente com itens de demonstração na primeira execução.
