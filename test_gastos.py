import json
import threading
import unittest
import urllib.request

from app.db import conectar
from app.servico import Servico, ValidationError
from app.web import criar_servidor


def novo_servico():
    return Servico(conectar(":memory:"))


class ServicoTest(unittest.TestCase):
    def test_resumo_compara_com_meta(self):
        s = novo_servico()
        mercado = s.criar_categoria("mercado", 500)
        lazer = s.criar_categoria("lazer", 100)
        s.registrar_despesa(mercado["id"], "compras", 320.5, "2026-03-02")
        s.registrar_despesa(lazer["id"], "cinema", 150, "2026-03-10")
        s.registrar_despesa(lazer["id"], "outro mês", 10, "2026-04-01")

        r = s.resumo("2026-03")
        por_nome = {c["categoria"]: c for c in r["categorias"]}
        self.assertEqual(r["total"], 470.5)
        self.assertEqual(por_nome["mercado"]["saldo"], 179.5)
        self.assertFalse(por_nome["mercado"]["estourou"])
        self.assertTrue(por_nome["lazer"]["estourou"])

    def test_validacoes(self):
        s = novo_servico()
        cat = s.criar_categoria("casa")
        with self.assertRaises(ValidationError):
            s.criar_categoria("   ")
        with self.assertRaises(ValidationError):
            s.criar_categoria("casa")  # duplicada
        with self.assertRaises(ValidationError):
            s.registrar_despesa(cat["id"], "x", 0, "2026-01-01")
        with self.assertRaises(ValidationError):
            s.registrar_despesa(cat["id"], "x", 10, "2026-02-30")
        with self.assertRaises(ValidationError):
            s.despesas_do_mes("2026/01")
        with self.assertRaises(LookupError):
            s.registrar_despesa(999, "x", 10, "2026-01-01")


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(novo_servico(), porta=0)
        cls.url = f"http://127.0.0.1:{cls.servidor.server_address[1]}"
        threading.Thread(target=cls.servidor.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def _req(self, metodo, caminho, corpo=None):
        dados = json.dumps(corpo).encode() if corpo is not None else None
        req = urllib.request.Request(self.url + caminho, data=dados, method=metodo,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_fluxo_pela_api(self):
        st, cat = self._req("POST", "/api/categorias", {"nome": "água", "meta": 80})
        self.assertEqual(st, 201)
        st, _ = self._req("POST", "/api/despesas", {"categoria_id": cat["id"], "descricao": "conta",
                                                  "valor": 95, "data": "2026-05-05"})
        self.assertEqual(st, 201)
        st, r = self._req("GET", "/api/resumo?mes=2026-05")
        self.assertEqual(r["categorias"][0]["estourou"], True)
        st, r = self._req("POST", "/api/despesas", {"categoria_id": cat["id"], "descricao": "",
                                                  "valor": 1, "data": "2026-05-05"})
        self.assertEqual(st, 400)

    def test_frontend_e_protecao_de_caminho(self):
        with urllib.request.urlopen(self.url + "/") as r:
            self.assertIn(b"Gastos da casa", r.read())
        st, _ = self._req("GET", "/../app/db.py")
        self.assertEqual(st, 404)


if __name__ == "__main__":
    unittest.main()
