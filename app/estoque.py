"""Peças em estoque, na pasta da equipe que o Inventário de Máquinas usa.

A quantidade é a soma dos movimentos. Cada movimento é um arquivo que ninguém muda depois de gravado, então dois
computadores podem dar baixa ao mesmo tempo sem um apagar o do outro. O Inventário grava no mesmo formato.
"""

import json
import os
import re
import threading
import time
import uuid
from datetime import date

from . import pedidos

PASTA = "estoque"
NOME = re.compile(r"^[0-9a-f]{32}\.json$")
MAXIMO_ARQUIVO = 5000  # bytes
VALE_POR = 60          # segundos até a tela ler a pasta de novo por conta própria

trava = threading.Lock()
_lidos, _guardado = {}, {"onde": None, "quando": 0.0, "pecas": []}


def _pasta():
    return pedidos.pasta().parent / PASTA


def _ler(arquivo):
    try:
        if arquivo.stat().st_size > MAXIMO_ARQUIVO:
            return {}
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def _numero(valor):
    return valor if isinstance(valor, (int, float)) and not isinstance(valor, bool) and abs(valor) < 1e9 else 0


def _arquivos(pasta):
    try:
        return [a for a in pasta.iterdir() if NOME.match(a.name)]
    except OSError:
        return []


def movimentos():
    """Todos os movimentos. Os já lidos ficam guardados, porque nunca mudam."""
    achados = []
    for a in _arquivos(_pasta() / "movimentos"):
        if str(a) not in _lidos:
            dados = _ler(a)
            if not dados:
                continue
            _lidos[str(a)] = dados
        achados.append(_lidos[str(a)])
    return achados


def atualizar():
    """Lê a pasta e guarda. Roda em segundo plano, porque a rede pode estar lenta."""
    onde, total = _pasta(), {}
    for m in movimentos():
        total[m.get("peca")] = total.get(m.get("peca"), 0) + int(_numero(m.get("quantidade")))
    pecas = []
    for a in _arquivos(onde / "pecas"):
        p = _ler(a)
        if p.get("nome") and not p.get("arquivada"):
            pecas.append({"id": a.stem, "nome": str(p["nome"])[:120], "minimo": int(_numero(p.get("minimo"))), "custo": float(_numero(p.get("custo"))), "quantidade": total.get(a.stem, 0)})
    pecas.sort(key=lambda p: p["nome"].lower())
    with trava:
        _guardado.update(onde=str(onde), quando=time.monotonic(), pecas=pecas)
    return pecas


def pecas():
    with trava:
        if _guardado["onde"] == str(_pasta()) and time.monotonic() - _guardado["quando"] < VALE_POR:
            return list(_guardado["pecas"])
    return atualizar()


def baixo():
    return [p for p in pecas() if p["quantidade"] <= p["minimo"] and p["minimo"] > 0]


def conferir(pedidas):
    """[(peça, quantidade)] do que o formulário mandou. Recusa o que não existe ou passa do estoque."""
    juntas = {}
    for codigo, quantidade in pedidas:
        if codigo:
            try:
                n = int(quantidade)
            except ValueError:
                n = 0
            if not 1 <= n <= 9999:
                raise ValueError("a quantidade de cada peça precisa ser 1 ou mais")
            juntas[codigo] = juntas.get(codigo, 0) + n
    if not juntas:
        return []
    conhecidas = {p["id"]: p for p in atualizar()}
    for codigo, n in juntas.items():
        p = conhecidas.get(codigo)
        if not p:
            raise ValueError("essa peça não está mais no estoque")
        if n > p["quantidade"]:
            raise ValueError(f"o estoque tem {p['quantidade']} de {p['nome']}. Se chegou mais, registre a entrada no Inventário")
    return [(conhecidas[c], n) for c, n in juntas.items()]


def usar(itens, chamado, quem):
    """Dá baixa das peças usadas em um chamado."""
    pasta = _pasta() / "movimentos"
    pasta.mkdir(parents=True, exist_ok=True)
    for p, n in itens:
        destino = pasta / f"{uuid.uuid4().hex}.json"
        provisorio = destino.with_suffix(f".{os.getpid()}.tmp")
        provisorio.write_text(json.dumps({"tipo": "saida", "peca": p["id"], "quantidade": -n, "custo": round(p["custo"] * n, 2), "maquina": chamado["maquina"] or "",
                                          "data": date.today().isoformat(), "quem": quem[:80], "chamado": chamado["id"], "descricao": chamado["titulo"][:200]}, ensure_ascii=False, indent=2), encoding="utf-8")
        provisorio.replace(destino)
    atualizar()


def custo_por_maquina(mes=""):
    """{máquina: reais} em peças e serviços no mês."""
    total = {}
    for m in movimentos():
        if m.get("maquina") and m.get("tipo") in ("saida", "servico") and str(m.get("data") or "").startswith(mes):
            total[m["maquina"]] = total.get(m["maquina"], 0) + _numero(m.get("custo"))
    return total
