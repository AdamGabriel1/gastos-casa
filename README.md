# gastos-casa

Controle de gastos da casa: categorias com meta mensal, lançamento de despesas e resumo do mês mostrando o que estourou.

Fullstack sem dependências externas:

- **Backend:** Python com `http.server` e `sqlite3` (biblioteca padrão). Camadas: `app/db.py` (banco), `app/servico.py` (regras), `app/web.py` (HTTP).
- **Frontend:** `public/index.html`, em JavaScript puro.

## Como rodar

```sh
python3 main.py 8000         # abre em http://127.0.0.1:8000, banco em gastos.db
python3 -m unittest -v       # testes
```

## API

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/categorias` | Lista categorias e metas |
| POST | `/api/categorias` | `{"nome": "...", "meta": 500}` |
| GET | `/api/despesas?mes=AAAA-MM` | Despesas do mês |
| POST | `/api/despesas` | `{"categoria_id", "descricao", "valor", "data": "AAAA-MM-DD"}` |
| GET | `/api/resumo?mes=AAAA-MM` | Total por categoria, meta, saldo e alerta de estouro |

Só escuta em `127.0.0.1`. Não há login: não exponha na rede sem autenticação.
