"""Máquinas do Inventário de Máquinas: o formato aceito e a leitura do arquivo que ele deixa neste computador."""

import json
import os
import sys
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from . import banco

ARQUIVO = "para-chamados.json"


class Maquina(BaseModel):
    """Uma máquina do Inventário de Máquinas."""
    identidade: str = Field(min_length=3, max_length=80, examples=["pc-1f2e3d4c5b6a79881234"])
    nome: str = Field(default="", max_length=120, examples=["PC-FINANCEIRO-07"])
    tipo: str = Field(default="Outro", max_length=40, examples=["Desktop"])
    fabricante: str = Field(default="", max_length=120, examples=["Dell"])
    modelo: str = Field(min_length=1, max_length=120, examples=["OptiPlex 3080"])
    serie: str = Field(default="", max_length=120)
    responsavel: str = Field(default="", max_length=120)
    setor: str = Field(default="", max_length=120)
    patrimonio: str = Field(default="", max_length=120)
    detalhes: str = Field(default="", max_length=300, examples=["Windows 11, Intel Core i5-10400, 8 GB"])
    alertas: list[str] = Field(default=[], max_length=50, examples=[["Disco C: com 94% de uso"]])
    atualizado: str = Field(default="", max_length=40)
    automatica: bool = Field(default=False, description="Roda o inventário sozinha. Só essas contam dias sem contato")


class LoteDeMaquinas(BaseModel):
    maquinas: list[Maquina] = Field(max_length=5000)


class Compra(BaseModel):
    """O que o Inventário acha que precisa ser comprado: licença que vence ou falta, computador para trocar."""
    codigo: str = Field(max_length=120)
    tipo: str = Field(max_length=40)
    texto: str = Field(max_length=300)


def compras():
    """A lista que vai no mesmo arquivo das máquinas (Inventário 2.1.0 ou mais novo)."""
    try:
        lista = json.loads(caminho_do_inventario().read_text(encoding="utf-8")).get("compras") or []
        return [Compra.model_validate(c) for c in lista[:200]]
    except (OSError, ValueError, AttributeError, TypeError, ValidationError):
        return []


def caminho_do_inventario():
    if os.environ.get("INVENTARIO_DADOS"):
        return Path(os.environ["INVENTARIO_DADOS"]) / ARQUIVO
    if sys.platform == "win32":
        return Path(os.environ["LOCALAPPDATA"]) / "InventarioDeMaquinas" / ARQUIVO
    return Path.home() / ".inventario-de-maquinas" / ARQUIVO


_lido = {}  # o que já foi lido para cada banco


def _banco(conexao):
    """O arquivo do banco. Duas conexões com o mesmo arquivo não precisam ler a lista duas vezes."""
    return conexao.execute("PRAGMA database_list").fetchone()[2] or id(conexao)


def sincronizar(conexao, de_novo=False):
    """Lê a lista do inventário se ela mudou desde a última vez. Devolve True se leu."""
    caminho = caminho_do_inventario()
    try:
        marca = (str(caminho), caminho.stat().st_mtime_ns)
        if _lido.get(_banco(conexao)) == marca and not de_novo:
            return False
        lote = LoteDeMaquinas.model_validate(json.loads(caminho.read_text(encoding="utf-8")))
    except (OSError, ValueError, ValidationError):
        return False  # sem inventário neste computador, ou arquivo estragado: fica com o que já tem
    _lido[_banco(conexao)] = marca
    if lote.maquinas:
        banco.salvar_maquinas(conexao, [m.model_dump() for m in lote.maquinas], lista_completa=True)
    return True
