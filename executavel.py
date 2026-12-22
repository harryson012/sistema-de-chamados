"""Ponto de entrada do .exe gerado pelo PyInstaller.

Sobe a API em http://127.0.0.1:8000 e abre a documentação no navegador.
O banco chamados.db fica na mesma pasta do .exe.

Para gerar o .exe no Windows:
    pip install pyinstaller
    pyinstaller --onefile --name SistemaDeChamados executavel.py
"""

import os
import sys
import threading
import webbrowser
from pathlib import Path

ENDERECO = "127.0.0.1"
PORTA = 8000


def pasta_do_programa():
    if getattr(sys, "frozen", False):  # rodando como .exe
        return Path(sys.executable).parent
    return Path(__file__).parent


def main():
    os.environ.setdefault("CHAMADOS_DB", str(pasta_do_programa() / "chamados.db"))

    import uvicorn
    from app.main import app

    url = f"http://{ENDERECO}:{PORTA}/docs"
    print("Sistema de Chamados rodando.")
    print(f"Abra {url} no navegador. Para fechar, feche esta janela ou aperte Ctrl+C.")
    threading.Timer(1.5, webbrowser.open, args=[url]).start()
    uvicorn.run(app, host=ENDERECO, port=PORTA, log_config=None)


if __name__ == "__main__":
    main()
