"""Abre o .exe de verdade no Windows do GitHub e envia uma máquina (não roda com o pytest)."""

import json
import shutil
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

pasta = Path(tempfile.mkdtemp())
exe = pasta / "SistemaDeChamados.exe"
shutil.copy(Path(__file__).resolve().parent.parent / "dist/SistemaDeChamados.exe", exe)
BASE = "http://127.0.0.1:8000"


def pedir(caminho, dados=None, metodo="GET"):
    corpo = json.dumps(dados).encode() if dados is not None else None
    pedido = urllib.request.Request(BASE + caminho, corpo, {"Content-Type": "application/json"}, method=metodo)
    return urllib.request.urlopen(pedido, timeout=10).read().decode()


p = subprocess.Popen([str(exe)])
try:
    for _ in range(60):
        try:
            pedir("/")
            break
        except OSError:
            time.sleep(1)
    pc = {"identidade": "pc-teste", "nome": "PC-1", "tipo": "Desktop", "fabricante": "Dell", "modelo": "OptiPlex"}
    assert json.loads(pedir("/maquinas", {"maquinas": [pc]}, "PUT"))["recebidas"] == 1
    chamado = {"titulo": "Teste", "descricao": "Teste", "solicitante": "Ana", "maquina": "pc-teste"}
    assert json.loads(pedir("/chamados", chamado, "POST"))["maquina"] == "pc-teste"
    assert "OptiPlex" in pedir("/tela/maquinas") and (pasta / "chamados.db").is_file()
    print("OK o .exe abriu, recebeu a maquina e abriu o chamado")
finally:
    subprocess.run(["taskkill", "/f", "/t", "/pid", str(p.pid)], capture_output=True)
