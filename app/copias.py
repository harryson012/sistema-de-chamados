"""Cópia de segurança dos chamados: uma por dia, em outra pasta se a pessoa escolher. Guarda as últimas 30."""

import os
import re
import socket
import sqlite3
import threading
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

from . import contas
from .programa import config

QUANTAS = 30
trava = threading.Lock()


def _nome(dia="*"):
    """Leva o nome do computador, para duas pessoas poderem usar a mesma pasta de rede."""
    return f"chamados-{re.sub(r'[^A-Za-z0-9-]', '-', socket.gethostname())}-{dia}.db"


def pasta():
    escolhida = config.carregar()["pasta_copia"]
    return Path(escolhida) if escolhida else config.pasta_dados() / "copias"


def escolher(caminho):
    """Só aceita pasta que existe e onde dá para gravar. Vazio volta para a pasta do programa."""
    caminho = str(caminho or "").strip().strip('"')
    if caminho:
        if not Path(caminho).is_dir():
            raise ValueError("essa pasta não existe ou não está acessível")
        teste = Path(caminho) / f".teste-{os.getpid()}"
        try:
            teste.write_text("ok")
            teste.unlink()
        except OSError as erro:
            raise ValueError("não dá para gravar nessa pasta") from erro
    config.salvar(pasta_copia=caminho)


def existentes():
    try:
        return sorted(a for a in pasta().glob(_nome("[0-9]" * 4 + "-[0-9][0-9]-[0-9][0-9]")))
    except OSError:
        return []


def copiar(banco):
    """Copia o banco aberto por inteiro, mesmo em uso, e confere antes de trocar a cópia do dia."""
    destino = pasta()
    if not config.carregar()["pasta_copia"]:
        destino.mkdir(parents=True, exist_ok=True)
    if not destino.is_dir():
        raise OSError("a pasta das cópias não está acessível")
    final = destino / _nome(f"{date.today():%Y-%m-%d}")
    with trava:
        provisorio = final.with_suffix(".tmp")
        provisorio.unlink(missing_ok=True)
        try:
            with closing(sqlite3.connect(f"{Path(banco).resolve().as_uri()}?mode=ro", uri=True)) as origem, closing(sqlite3.connect(provisorio)) as copia:
                origem.backup(copia)
                for tabela in contas.TABELAS:  # a pasta das cópias pode ser aberta a mais gente: as contas não vão
                    if copia.execute("SELECT 1 FROM sqlite_master WHERE name = ?", (tabela,)).fetchone():
                        copia.execute(f"DELETE FROM {tabela}")
                copia.commit()
                copia.execute("VACUUM")
                if copia.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                    raise RuntimeError("a cópia saiu com erro")
            provisorio.replace(final)
        finally:
            provisorio.unlink(missing_ok=True)
    for velha in existentes()[:-QUANTAS]:
        velha.unlink(missing_ok=True)
    return final


def diaria(banco):
    """Faz a cópia de hoje, se ainda não existe. Devolve True se fez."""
    if any(a.stem.endswith(f"{date.today():%Y-%m-%d}") for a in existentes()):
        return False
    copiar(banco)
    return True


def ultima():
    """Data da cópia mais nova, ou None."""
    lista = existentes()
    return datetime.fromtimestamp(lista[-1].stat().st_mtime) if lista else None
