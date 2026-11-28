"""Regras de negócio: validação, criação e resumo mensal."""

import datetime as dt
import re


class ValidationError(ValueError):
    pass


class Servico:
    def __init__(self, con):
        self.con = con

    def criar_categoria(self, nome: str, meta: float = 0) -> dict:
        nome = (nome or "").strip()
        if not nome:
            raise ValidationError("nome da categoria é obrigatório")
        if meta < 0:
            raise ValidationError("a meta não pode ser negativa")
        try:
            cur = self.con.execute("INSERT INTO categorias (nome, meta) VALUES (?, ?)", (nome, meta))
        except Exception as e:
            raise ValidationError("já existe uma categoria com esse nome") from e
        self.con.commit()
        return {"id": cur.lastrowid, "nome": nome, "meta": meta}

    def listar_categorias(self) -> list[dict]:
        return [dict(r) for r in self.con.execute("SELECT id, nome, meta FROM categorias ORDER BY nome")]

    def registrar_despesa(self, categoria_id: int, descricao: str, valor: float, data: str) -> dict:
        descricao = (descricao or "").strip()
        if not descricao:
            raise ValidationError("descrição é obrigatória")
        if not isinstance(valor, (int, float)) or valor <= 0:
            raise ValidationError("valor deve ser maior que zero")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data or ""):
            raise ValidationError("data deve estar no formato AAAA-MM-DD")
        try:
            dt.date.fromisoformat(data)
        except ValueError as e:
            raise ValidationError("data inexistente") from e
        existe = self.con.execute("SELECT 1 FROM categorias WHERE id = ?", (categoria_id,)).fetchone()
        if not existe:
            raise LookupError("categoria não encontrada")
        cur = self.con.execute(
            "INSERT INTO despesas (categoria_id, descricao, valor, data) VALUES (?, ?, ?, ?)",
            (categoria_id, descricao, valor, data),
        )
        self.con.commit()
        return {"id": cur.lastrowid, "categoria_id": categoria_id, "descricao": descricao,
                "valor": valor, "data": data}

    def despesas_do_mes(self, mes: str) -> list[dict]:
        if not re.fullmatch(r"\d{4}-\d{2}", mes or ""):
            raise ValidationError("mês deve estar no formato AAAA-MM")
        rows = self.con.execute(
            """SELECT d.id, d.descricao, d.valor, d.data, c.nome AS categoria
               FROM despesas d JOIN categorias c ON c.id = d.categoria_id
               WHERE substr(d.data, 1, 7) = ? ORDER BY d.data DESC, d.id DESC""",
            (mes,),
        )
        return [dict(r) for r in rows]

    def resumo(self, mes: str) -> dict:
        """Total gasto por categoria no mês comparado à meta."""
        if not re.fullmatch(r"\d{4}-\d{2}", mes or ""):
            raise ValidationError("mês deve estar no formato AAAA-MM")
        rows = self.con.execute(
            """SELECT c.id, c.nome, c.meta, COALESCE(SUM(d.valor), 0) AS gasto
               FROM categorias c
               LEFT JOIN despesas d ON d.categoria_id = c.id AND substr(d.data, 1, 7) = ?
               GROUP BY c.id ORDER BY c.nome""",
            (mes,),
        )
        itens = []
        for r in rows:
            gasto = round(r["gasto"], 2)
            itens.append({
                "categoria": r["nome"], "meta": r["meta"], "gasto": gasto,
                "saldo": round(r["meta"] - gasto, 2),
                "estourou": r["meta"] > 0 and gasto > r["meta"],
            })
        return {"mes": mes, "total": round(sum(i["gasto"] for i in itens), 2), "categorias": itens}
