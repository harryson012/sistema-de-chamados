"""Procura, baixa, confere e instala uma versão nova do .exe, publicada no GitHub."""

import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from .. import __version__

REPOSITORIO = "harryson012/sistema-de-chamados"
ARQUIVO = "SistemaDeChamados.exe"
VARIAVEL = "CHAMADOS_ATUALIZADO_DE"  # avisa a versão nova de qual versão ela veio


def _numeros(versao):
    return tuple(int(n) for n in re.findall(r"\d+", versao))


def e_mais_nova(nova, atual=__version__):
    return _numeros(nova) > _numeros(atual)


def _abrir(url):
    pedido = urllib.request.Request(url, headers={"User-Agent": "SistemaDeChamados"})
    return urllib.request.urlopen(pedido, timeout=30)


def procurar():
    """Última versão publicada: {'versao', 'nova', 'url', 'sha256'}."""
    with _abrir(f"https://api.github.com/repos/{REPOSITORIO}/releases/latest") as resposta:
        dados = json.load(resposta)
    arquivo = next((a for a in dados["assets"] if a["name"] == ARQUIVO), {})
    versao = dados["tag_name"].lstrip("v")
    return {
        "versao": versao, "nova": e_mais_nova(versao),
        "url": arquivo.get("browser_download_url", ""),
        "sha256": (arquivo.get("digest") or "").removeprefix("sha256:"),
    }


def baixar(info, destino, progresso=lambda pct: None):
    """Baixa e confere o arquivo. Se não bater com o publicado, apaga e avisa."""
    if not info["url"] or not info["sha256"]:
        raise RuntimeError("a versão publicada está sem o arquivo ou sem o código de conferência")
    resumo = hashlib.sha256()
    try:
        with _abrir(info["url"]) as resposta, open(destino, "wb") as arquivo:
            total, lido = int(resposta.headers.get("Content-Length") or 0), 0
            while bloco := resposta.read(256 * 1024):
                arquivo.write(bloco)
                resumo.update(bloco)
                lido += len(bloco)
                progresso(lido * 100 // total if total else 0)
        if resumo.hexdigest() != info["sha256"]:
            raise RuntimeError("o arquivo baixado não confere com o publicado")
    except BaseException:
        Path(destino).unlink(missing_ok=True)
        raise


def trocar(atual, novo):
    """O Windows não deixa apagar um .exe aberto, mas deixa renomear."""
    antigo = atual.with_suffix(".antigo.exe")
    antigo.unlink(missing_ok=True)
    atual.rename(antigo)
    try:
        novo.rename(atual)
    except OSError:
        antigo.rename(atual)  # deu errado: volta como estava
        raise


def instalar(progresso=lambda pct: None):
    """Atualiza o .exe em uso. Devolve a versão instalada, ou None se já é a última."""
    info = procurar()
    if not info["nova"]:
        return None
    if not getattr(sys, "frozen", False):
        raise RuntimeError("a atualização automática só funciona no .exe; no código, use git pull")
    atual = Path(sys.executable)
    novo = atual.with_suffix(".novo.exe")
    baixar(info, novo, progresso)
    trocar(atual, novo)
    return info["versao"]


def reabrir(exe=None, veio_de=__version__, argumentos=()):
    """Abre o .exe já atualizado (ou recém-instalado)."""
    exe = Path(exe or sys.executable)
    ambiente = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1", **{VARIAVEL: veio_de})
    subprocess.Popen([str(exe), *argumentos], env=ambiente, cwd=exe.parent, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def limpar_antigo():
    """Apaga o .exe anterior, que pode demorar uns segundos para fechar."""
    if not getattr(sys, "frozen", False):
        return
    antigo = Path(sys.executable).with_suffix(".antigo.exe")
    for _ in range(20):
        try:
            antigo.unlink(missing_ok=True)
            return
        except OSError:
            time.sleep(0.5)
