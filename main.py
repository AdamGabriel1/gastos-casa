import sys

from app.db import conectar
from app.servico import Servico
from app.web import criar_servidor

if __name__ == "__main__":
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    servico = Servico(conectar("gastos.db"))
    print(f"gastos-casa em http://127.0.0.1:{porta}")
    criar_servidor(servico, porta).serve_forever()
