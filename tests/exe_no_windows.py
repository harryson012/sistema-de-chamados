"""Teste de ponta a ponta no Windows do GitHub (não roda com o pytest).

Usa o .exe de verdade: instala trazendo os chamados da versão antiga, registra problemas do
inventário, fica ao lado do relógio, inicia com o Windows, atualiza sozinho e desinstala.
"""

import hashlib
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import winreg
from ctypes import WinDLL, wintypes
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from app import __version__, banco  # noqa: E402
from app.programa import atualizar, bandeja, instalar, janelas  # noqa: E402

TEMP = Path(tempfile.mkdtemp())
AVISO = TEMP / "endereco.txt"
SEM_TESTE = {k: v for k, v in os.environ.items() if k not in ("CHAMADOS_DADOS", "INVENTARIO_DADOS", "CHAMADOS_DB")}
AMBIENTE = dict(SEM_TESTE, CHAMADOS_TESTE=str(AVISO))
DADOS = Path(os.environ["LOCALAPPDATA"], "SistemaDeChamados")
INVENTARIO = Path(os.environ["LOCALAPPDATA"], "InventarioDeMaquinas")
OPCOES = ["--onefile", "--noconsole", "--icon", str(RAIZ / "docs/icone.ico")]
usuario32 = WinDLL("user32")
usuario32.FindWindowW.restype, usuario32.FindWindowW.argtypes = wintypes.HWND, [wintypes.LPCWSTR, wintypes.LPCWSTR]
usuario32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]


def achar_relogio():
    return usuario32.FindWindowW("SistemaDeChamadosRelogio", None)


def clicar_relogio():
    usuario32.PostMessageW(achar_relogio(), bandeja.AVISO, 0, bandeja.CLIQUE)


def esperar(teste, segundos, oque):
    fim = time.monotonic() + segundos
    while time.monotonic() < fim:
        try:
            valor = teste()
            if valor:
                return valor
        except (OSError, ValueError):
            pass
        time.sleep(0.5)
    log = DADOS / "erro.log"
    raise SystemExit(f"FALHOU: {oque}\n{log.read_text(encoding='utf-8') if log.exists() else ''}")


def pedir(url, dados=None, formulario=False):
    corpo, tipo = None, {}
    if dados is not None:
        corpo = (urllib.parse.urlencode(dados) if formulario else json.dumps(dados)).encode()
        tipo = {"Content-Type": "application/x-www-form-urlencoded" if formulario else "application/json"}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, corpo, tipo), timeout=60) as resposta:
            texto = resposta.read().decode()
            return json.loads(texto) if "json" in resposta.headers["Content-Type"] else texto
    except urllib.error.HTTPError as erro:
        raise SystemExit(f"FALHOU: {url} {erro.code} {erro.read().decode()}") from None


def novo_endereco():
    return esperar(lambda: AVISO.is_file() and AVISO.read_text(), 60, "o programa não abriu")


def abrir(exe, *argumentos):
    AVISO.unlink(missing_ok=True)
    return subprocess.Popen([str(exe), *argumentos], env=AMBIENTE), novo_endereco()


def valor(chave, nome):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, chave) as k:
            return winreg.QueryValueEx(k, nome)[0]
    except OSError:
        return ""


def pasta_do_windows(nome):
    return Path(subprocess.run(["powershell", "-NoProfile", "-Command", f"[Environment]::GetFolderPath('{nome}')"],
                               capture_output=True, text=True).stdout.strip())


def rodando():
    return "SistemaDeChamados.exe" in subprocess.run(["tasklist", "/fi", "imagename eq SistemaDeChamados.exe"],
                                                     capture_output=True, text=True).stdout


def ok(texto):
    print("OK", texto.encode("ascii", "replace").decode(), flush=True)


detalhes = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Item dist/SistemaDeChamados.exe).VersionInfo | "
                           "ForEach-Object { $_.CompanyName + ' ' + $_.ProductVersion }"], cwd=RAIZ, capture_output=True, text=True).stdout.strip()
assert detalhes == f"harryson012 {__version__}", detalhes
ok("dados do exe: " + detalhes)

# 1. Instalar, com um chamados.db da versão antiga ao lado do .exe baixado
baixado = TEMP / "Downloads" / "SistemaDeChamados.exe"
baixado.parent.mkdir()
shutil.copy(RAIZ / "dist/SistemaDeChamados.exe", baixado)
antigo = sqlite3.connect(baixado.with_name("chamados.db"))
antigo.executescript("CREATE TABLE chamados (id INTEGER PRIMARY KEY AUTOINCREMENT, titulo TEXT NOT NULL, descricao TEXT NOT NULL, solicitante TEXT NOT NULL, "
                     "prioridade TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'aberto', tecnico TEXT, solucao TEXT, aberto_em TEXT NOT NULL, atendido_em TEXT, "
                     "fechado_em TEXT); INSERT INTO chamados (titulo, descricao, solicitante, prioridade, aberto_em) "
                     "VALUES ('Chamado antigo', 'abc', 'Ana', 'alta', '2026-01-01T10:00:00');")
antigo.close()
p, url = abrir(baixado)
assert url == "http://127.0.0.1:8000/" and "Instalar no computador" in pedir(url)
AVISO.unlink()
pedir(url + "programa/instalar", {"area": True, "inicio": "fundo"})
url = novo_endereco()
p.wait(timeout=30)
exe = instalar.exe_instalado()
atalhos = [pasta_do_windows(n) / "Sistema de Chamados.lnk" for n in ("Programs", "Desktop")]
assert url == "http://127.0.0.1:8000/", url
assert exe.is_file() and all(a.is_file() for a in atalhos), atalhos
assert valor(instalar.CHAVE_INICIO, instalar.VALOR) == f'"{exe}" --segundo-plano'
assert valor(instalar.CHAVE_REMOVER, "DisplayName") == "Sistema de Chamados"
assert "Chamado antigo" in pedir(url) and (DADOS / "chamados.db").is_file()
ok("instalou, com atalhos, inicio com o Windows e os chamados da versao antiga")

# 2. Problemas do inventário. Usa o Inventário de Máquinas publicado, se ele já deixa a lista pronta
lista = INVENTARIO / "para-chamados.json"
try:
    with urllib.request.urlopen("https://github.com/harryson012/inventario-de-maquinas/releases/latest/download/InventarioDeMaquinas.exe", timeout=60) as r:
        (TEMP / "InventarioDeMaquinas.exe").write_bytes(r.read())
    onde = TEMP / "inventario.txt"
    com_teste = dict(SEM_TESTE, INVENTARIO_TESTE=str(onde))
    subprocess.Popen([str(TEMP / "InventarioDeMaquinas.exe")], env=com_teste)
    do_inventario = esperar(onde.is_file, 60, "o inventário não abriu") and onde.read_text()
    onde.unlink()
    urllib.request.urlopen(do_inventario + "instalar", json.dumps({"area": False, "inicio": "fundo"}).encode(), timeout=60)
    instalado = esperar(onde.is_file, 60, "o inventário instalado não abriu") and onde.read_text()
    esperar(lista.exists, 180, "o inventário instalado não deixou a lista")
    time.sleep(5)
    # Os dois programas de verdade: o pedido sai de um, vira chamado no outro, e a resposta volta
    def no_inventario(acao, dados=None):
        return json.load(urllib.request.urlopen(instalado + acao, json.dumps(dados or {}).encode(), timeout=60))
    no_inventario("pedir", {"descricao": "Pedido enviado pelo inventário", "nome": "Bia", "setor": "Vendas"})
    do_pedido = esperar(lambda: next((c for c in pedir(url + "chamados") if c["solicitante"] == "Bia, Vendas"), None), 60, "o pedido do inventário não virou chamado")
    esperar(lambda: "A equipe recebeu" in no_inventario("pedidos")["lista"], 60, "a confirmação não voltou para o inventário")
    pedir(url + f"chamados/{do_pedido['id']}/fechar", {"solucao": "Resolvido no teste"})
    esperar(lambda: "Resolvido no teste" in no_inventario("pedidos")["lista"], 60, "a solução não voltou para o inventário")
    ok("pedido de ajuda entre os dois programas publicados")
    subprocess.run(["taskkill", "/f", "/im", "InventarioDeMaquinas.exe"], capture_output=True)
except OSError as erro:
    print("sem o inventario publicado:", erro)
if lista.exists():
    maquinas = json.loads(lista.read_text(encoding="utf-8"))["maquinas"]
    print("INVENTARIO REAL", [(m["nome"], m["modelo"], m["alertas"]) for m in maquinas])
    assert socket.gethostname() in pedir(url + "tela/maquinas")
    real = next(m for m in maquinas if m["nome"].lower() == socket.gethostname().lower())
    if real["alertas"]:
        antes = len(pedir(url + "chamados"))
        pedir(url + "ui/maquinas/abrir", {"maquina": real["identidade"]}, formulario=True)
        feito = pedir(url + "chamados")[-1]
        print("CHAMADO REAL", feito["titulo"].encode("ascii", "replace").decode(), feito["problemas"], feito["prioridade"])
        assert len(pedir(url + "chamados")) == antes + 1 and feito["problemas"]
        pedir(url + f"chamados/{feito['id']}/fechar", {"solucao": "Teste"})  # para a próxima etapa abrir outro
    ok("os dois programas juntos: leu a lista do inventario instalado")
else:
    print("INVENTARIO REAL ainda nao deixa a lista")
    maquinas = [{"identidade": "pc-teste", "nome": socket.gethostname(), "tipo": "Desktop", "modelo": "OptiPlex", "atualizado": banco.agora(), "automatica": True}]
    lista.parent.mkdir(exist_ok=True)
eu = next(m for m in maquinas if m["nome"].lower() == socket.gethostname().lower())
eu["alertas"] = ["Disco com 97% de uso", "Memória de 4 GB"]
lista.write_text(json.dumps({"maquinas": maquinas}), encoding="utf-8")
assert "Este computador" in pedir(url)
pedir(url + "ui/maquinas/abrir", {"maquina": eu["identidade"]}, formulario=True)
chamado = pedir(url + "chamados")[-1]
print(chamado["titulo"].encode("ascii", "replace").decode(), chamado["prioridade"])
assert "disco cheio (97%) e pouca memória (4 GB)" in chamado["titulo"] and chamado["prioridade"] == "alta"
assert "Este computador" not in pedir(url)  # saiu da fila
assert "data-chamado='1'" in pedir(url)  # os dois são de prioridade alta, e o antigo espera há mais tempo
assert f"data-chamado='{chamado['id']}'" in pedir(url + f"?chamado={chamado['id']}")
assert urllib.request.urlopen(url + "programa/fonte.woff2").read(4) == b"wOF2"
pedir(url + "programa/config", {"cor": "verde"})
assert 'data-cor="verde"' in pedir(url)
ok("um clique registrou o chamado com os problemas da maquina")

# Pedido de ajuda da equipe, resposta no arquivo, planilha e cópia de segurança
arquivo = INVENTARIO / "pedidos" / f"{'a' * 32}.json"
arquivo.parent.mkdir(exist_ok=True)
arquivo.with_suffix(".png").write_bytes((RAIZ / "docs/tela.png").read_bytes())
arquivo.write_text(json.dumps({"solicitante": "Maria", "setor": "RH", "descricao": "A impressora não imprime", "urgente": True}), encoding="utf-8")
resposta = esperar(lambda: json.loads(arquivo.read_text(encoding="utf-8")).get("resposta"), 60, "o pedido de ajuda não virou chamado")
pedido = pedir(url + f"chamados/{resposta['chamado']}")
assert pedido["solicitante"] == "Maria, RH" and pedido["prioridade"] == "alta" and "/ui/anexos/" in pedir(url + f"?chamado={pedido['id']}")
pedir(url + f"chamados/{pedido['id']}/fechar", {"solucao": "Papel trocado"})
esperar(lambda: json.loads(arquivo.read_text(encoding="utf-8"))["resposta"]["solucao"] == "Papel trocado", 60, "a solução não voltou para quem pediu")
ok("pedido de ajuda virou chamado com o print, e a resposta voltou")
planilha = urllib.request.urlopen(url + "tela/relatorio.xlsx").read()
assert planilha[:2] == b"PK" and len(planilha) > 5000
copia = esperar(lambda: list((DADOS / "copias").glob("chamados-*.db")), 40, "não fez a cópia do dia")
pasta_fora = TEMP / "cópias da equipe"
pasta_fora.mkdir()
pedir(url + "programa/copiar", {"pasta": str(pasta_fora)})
lida = sqlite3.connect(next(pasta_fora.glob("chamados-*.db")))
assert lida.execute("SELECT COUNT(*) FROM chamados").fetchone()[0] == len(pedir(url + "chamados")) and lida.execute("SELECT COUNT(*) FROM anexos").fetchone()[0] == 1
lida.close()
ok("planilha do Excel e copia de seguranca, tambem em outra pasta")

# 3. Janela e relógio
esperar(achar_relogio, 20, "o ícone não apareceu ao lado do relógio")
clicar_relogio()
esperar(lambda: len(janelas.abertas()) == 1, 40, "o clique no ícone não abriu a janela")
clicar_relogio()
assert subprocess.run([str(exe)], env=SEM_TESTE, timeout=60).returncode == 0  # abrir de novo pelo atalho
time.sleep(4)
assert len(janelas.abertas()) == 1, "deveria só trazer a mesma janela"
AINDA = "O Sistema de Chamados ainda está aberto"
assert pedir(url + "programa/identidade")["aviso"] != AINDA, "avisou com a janela aberta"
pedir(url + "programa/config", {"avisar": "nao"})  # só o aviso de fechar, para a conferência
janelas.fechar_anteriores()
esperar(lambda: not janelas.abertas(), 20, "a janela não fechou")
esperar(lambda: pedir(url + "programa/identidade")["aviso"] == AINDA, 8, "não avisou que continua aberto")
time.sleep(14)
print("depois de fechar: icone", bool(achar_relogio()), "rodando", rodando(), "janelas", janelas.abertas())
assert achar_relogio(), (DADOS / "erro.log").read_text(encoding="utf-8") if (DADOS / "erro.log").exists() else "sem erro.log"
tela = pedir(url)
assert "Chamado antigo" in tela, tela[tela.find("<main"):][:3000]
ok("fechou a janela e continuou ao lado do relogio")
clicar_relogio()
esperar(lambda: len(janelas.abertas()) == 1, 40, "a janela não abriu de novo")
pedir(url + "programa/config", {"relogio": "nao"})
esperar(lambda: not achar_relogio(), 10, "o ícone continuou depois de desligar a opção")
time.sleep(4)
janelas.fechar_anteriores()
esperar(lambda: not rodando(), 40, "o programa continuou aberto com o relógio desligado")
ok("com a opcao desligada, fecha junto com a janela")

# 4. Início com o Windows, e porta ocupada por outro programa
ajustes = DADOS / "config.json"
ajustes.write_text(json.dumps(dict(json.loads(ajustes.read_text(encoding="utf-8")), relogio="sim")), encoding="utf-8")
outro = socket.socket()
outro.bind(("127.0.0.1", 8000))
outro.listen()
p, url = abrir(exe, "--segundo-plano")
assert url == "http://127.0.0.1:8001/", url
esperar(achar_relogio, 20, "não ficou ao lado do relógio ao iniciar com o Windows")
assert not janelas.abertas() and "Chamado antigo" in pedir(url)
outro.close()
ok("inicia com o Windows sem abrir janela, mesmo com a porta 8000 ocupada")

# 5. Desinstalar com o programa aberto
subprocess.run([str(exe), "--desinstalar", "--sem-perguntar"], env=AMBIENTE, timeout=90, check=True)
p.wait(timeout=30)
esperar(lambda: not exe.exists(), 40, "o programa não foi apagado")
assert not any(a.exists() for a in atalhos)
assert not valor(instalar.CHAVE_INICIO, instalar.VALOR) and not valor(instalar.CHAVE_REMOVER, "DisplayName")
assert (DADOS / "chamados.db").is_file()
ok("desinstalou sem apagar os chamados")

# 6. Atualizar: uma cópia marcada como 0.0.1 vira a última versão publicada
init = RAIZ / "app/__init__.py"
original = init.read_text(encoding="utf-8")
try:
    init.write_text(re.sub(r'__version__ = "[^"]+"', '__version__ = "0.0.1"', original), encoding="utf-8")
    subprocess.run(["pyinstaller", *OPCOES, "--name", "Velho", "--distpath", str(TEMP / "velho"),
                    str(RAIZ / "executavel.py")], check=True, capture_output=True, cwd=RAIZ)
finally:
    init.write_text(original, encoding="utf-8")
alvo = TEMP / "teste atualização" / "SistemaDeChamados.exe"
alvo.parent.mkdir()
shutil.copy(TEMP / "velho/Velho.exe", alvo)
ultima = atualizar.procurar()
p, url = abrir(alvo)
pedir(url + "programa/so-abrir", {})
pedir(url + "programa/atualizar", {})
estado = esperar(lambda: (e := pedir(url + "programa/progresso", {}))["fase"] != "baixando" and e, 120, "a atualização não terminou")
assert estado["fase"] == "pronto" and estado["mensagem"] == ultima["versao"], estado
assert hashlib.sha256(alvo.read_bytes()).hexdigest() == ultima["sha256"]
p.wait(timeout=30)
esperar(rodando, 60, "a versão nova não abriu")
subprocess.run(["taskkill", "/f", "/im", "SistemaDeChamados.exe"], capture_output=True)
ok(f"atualizou da 0.0.1 para a {ultima['versao']} e reabriu")
