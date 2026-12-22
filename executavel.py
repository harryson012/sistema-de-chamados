"""Ponto de entrada do .exe gerado pelo PyInstaller.

Para gerar o .exe no Windows:
    pip install pyinstaller
    pyinstaller --onefile --noconsole --icon docs/icone.ico --name SistemaDeChamados executavel.py
O arquivo fica em dist/SistemaDeChamados.exe
"""

import os

from app.programa.__main__ import rodar

if __name__ == "__main__":
    codigo = rodar()
    os._exit(codigo)  # o servidor roda em outra linha de execução e não deve segurar o programa
