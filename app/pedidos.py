"""Pedidos de ajuda da equipe: arquivos que o Inventário de Máquinas de cada computador deixa na pasta da equipe.

Cada pedido é um .json, com um print opcional do mesmo nome. Este sistema transforma o pedido em chamado e
escreve a resposta no próprio arquivo, para a pessoa acompanhar sem sair do computador dela. Qualquer um da
equipe grava nessa pasta, então nada do que vem dela é aceito sem conferir tamanho e formato.
"""

import json
import os
import re
import socket
import time
from datetime import datetime, timedelta
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from . import banco, maquinas, prazos, problemas

PASTA = "pedidos"
NOME = re.compile(r"^[0-9a-f]{32}\.json$")
MAXIMO_JSON = 20_000       # bytes
MAXIMO_POR_VEZ = 50
DIAS_PRINT = 30            # depois de fechado, o print sai da pasta: ele já está no chamado
DIAS_GUARDADO = 365        # e o pedido, para a pessoa ainda ver e reabrir


class Pedido(BaseModel):
    solicitante: str = Field(min_length=1, max_length=120)
    setor: str = Field(default="", max_length=120)
    descricao: str = Field(min_length=3, max_length=5000)
    urgente: bool = False
    identidade: str = Field(default="", max_length=80)
    maquina: str = Field(default="", max_length=120)
    criado_em: str = Field(default="", max_length=40)
    conta: str = Field(default="", max_length=64)  # de quem pediu, no Inventário: é por ela que a pessoa acha o pedido em outro computador
    resposta: dict | None = None


def pasta():
    """Na pasta da equipe escolhida no Inventário, ou na pasta de dados dele quando só há este computador."""
    dados = maquinas.caminho_do_inventario().parent
    try:
        equipe = json.loads((dados / "config.json").read_text(encoding="utf-8")).get("pasta_equipe")
    except (OSError, ValueError, AttributeError):
        equipe = ""
    return (Path(equipe) if isinstance(equipe, str) and equipe else dados) / PASTA


def _arquivos():
    try:
        return sorted((a for a in pasta().iterdir() if NOME.match(a.name)), key=lambda a: a.stat().st_mtime)
    except OSError:
        return []  # sem pasta ainda, ou rede fora do ar: tenta de novo na próxima vez


def _ler(arquivo):
    if arquivo.stat().st_size > MAXIMO_JSON:
        raise ValueError("pedido grande demais")
    return Pedido.model_validate(json.loads(arquivo.read_text(encoding="utf-8")))


def _gravar(arquivo, pedido):
    provisorio = arquivo.with_suffix(f".{os.getpid()}.tmp")
    provisorio.write_text(json.dumps(pedido.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")
    provisorio.replace(arquivo)


def titulo(pedido):
    primeira = " ".join(pedido.descricao.strip().splitlines()[0].split())
    curto = primeira if len(primeira) <= 80 else primeira[:80].rsplit(" ", 1)[0] + "..."
    return curto if len(curto) >= 3 else f"Pedido de {pedido.solicitante}"[:120]


def receber(conexao, limite_dias=30):
    """Abre um chamado para cada pedido novo. Devolve os chamados abertos."""
    abertos, conhecidos = [], banco.pedidos_recebidos(conexao)
    for arquivo in _arquivos():
        if len(abertos) >= MAXIMO_POR_VEZ:
            break
        if arquivo.stem in conhecidos:
            continue
        try:
            pedido = _ler(arquivo)
        except (OSError, ValueError, ValidationError):
            continue
        if pedido.resposta:  # já foi recebido pelo sistema de chamados de outro computador
            continue
        m = banco.buscar_maquina(conexao, pedido.identidade) if pedido.identidade else None
        descricao, codigos = pedido.descricao.strip(), []
        if m and not m["chamado_pendente"]:
            # Quem pede ajuda está usando a máquina, então 'sem contato' não é problema dela.
            novos = [p for p in problemas.sem_chamado(problemas.da_maquina(m, limite_dias), m) if p["codigo"] != problemas.CONTATO]
            if novos:
                descricao += "\n\n" + problemas.montar_chamado(m, novos)[1]
                codigos = [p["codigo"] for p in novos]
        elif not m and pedido.maquina:
            descricao += f"\n\nEnviado do computador {pedido.maquina}."
        quem = ", ".join(x for x in (pedido.solicitante.strip(), pedido.setor.strip()) if x)
        c = banco.criar(conexao, titulo(pedido), descricao, quem, "alta" if pedido.urgente else "media", m and m["identidade"], codigos, arquivo.stem)
        for tipo in ("png", "jpg"):
            imagem = arquivo.with_suffix("." + tipo)
            try:
                if imagem.stat().st_size <= banco.MAXIMO_ANEXO:
                    banco.anexar(conexao, c["id"], "print enviado com o pedido", imagem.read_bytes())
            except (OSError, ValueError):
                pass  # sem print, ou não é uma imagem de verdade
        abertos.append(c)
    return abertos


class Avaliacao(BaseModel):
    resolvido: bool
    nota: int = Field(ge=0, le=5)
    comentario: str = Field(default="", max_length=1000)
    quando: str = Field(min_length=10, max_length=40)


def avaliacoes(conexao):
    """O que quem pediu achou do atendimento. Se não resolveu, o chamado reabre. Devolve os avisos para mostrar."""
    avisos, chamados = [], {c["pedido"]: c for c in banco.listar(conexao) if c["pedido"] and c["status"] == "fechado"}
    for arquivo in _arquivos():
        c, avaliacao = chamados.get(arquivo.stem), arquivo.with_suffix(".avaliacao")
        try:
            if not c or avaliacao.stat().st_size > MAXIMO_JSON:
                continue
            a = Avaliacao.model_validate(json.loads(avaliacao.read_text(encoding="utf-8")))
        except (OSError, ValueError, ValidationError):
            continue
        # A avaliação vale para o fechamento que a pessoa viu: a de antes de reabrir não conta de novo.
        if a.quando == c["avaliado_em"] or a.quando < c["fechado_em"]:
            continue
        banco.avaliar(conexao, c["id"], a.nota or None, a.quando)
        comentario = a.comentario.strip()
        if comentario:
            banco.anotar(conexao, c["id"], c["solicitante"], comentario)
        if not a.resolvido:
            banco.reabrir(conexao, c["id"], c["solicitante"])
            avisos.append(("Chamado reaberto", f"{c['solicitante']} disse que não foi resolvido: {c['titulo']}"))
    return avisos


def contar_por_maquina(conexao, hoje=None):
    """Deixa ao lado dos pedidos quantos chamados cada máquina teve em um ano. O Inventário usa para dizer quando trocar."""
    onde = pasta()
    if not onde.parent.is_dir():
        return
    desde = ((hoje or datetime.now()) - timedelta(days=365)).isoformat(timespec="seconds")
    contagem = {}
    for c in banco.listar(conexao):
        if c["maquina"] and not c["tarefa"] and c["aberto_em"] >= desde:
            contagem[c["maquina"]] = contagem.get(c["maquina"], 0) + 1
    arquivo = onde / f"contagem-{re.sub(r'[^A-Za-z0-9-]', '-', socket.gethostname())[:60]}.json"
    novo = json.dumps({"maquinas": contagem}, ensure_ascii=False, sort_keys=True)
    try:
        if not arquivo.is_file() and not contagem:
            return
        if not arquivo.is_file() or arquivo.read_text(encoding="utf-8") != novo:
            onde.mkdir(exist_ok=True)
            provisorio = arquivo.with_suffix(f".{os.getpid()}.tmp")
            provisorio.write_text(novo, encoding="utf-8")
            provisorio.replace(arquivo)
    except OSError:
        pass  # rede fora do ar: tenta de novo na próxima vez


def _resposta(c):
    return {"chamado": c["id"], "situacao": c["status"], "tecnico": c["tecnico"] or "", "solucao": c["solucao"] or "", "avaliado": c["avaliado_em"] or "", "aguardando": (prazos.pausa(c) or {}).get("motivo", ""),
            "atualizado": c["fechado_em"] or c["atendido_em"] or c["aberto_em"], "atendido_por": socket.gethostname()}


def responder(conexao):
    """Escreve em cada pedido como está o chamado dele. Só mexe nos que este computador recebeu."""
    chamados = {c["pedido"]: c for c in banco.listar(conexao) if c["pedido"]}
    for arquivo in _arquivos():
        c = chamados.get(arquivo.stem)
        if not c:
            continue
        try:
            idade = time.time() - arquivo.stat().st_mtime if c["status"] == "fechado" else 0
            if idade > DIAS_PRINT * 86400:
                for sobra in (arquivo.with_suffix(".png"), arquivo.with_suffix(".jpg"), *([arquivo, arquivo.with_suffix(".avaliacao")] if idade > DIAS_GUARDADO * 86400 else [])):
                    sobra.unlink(missing_ok=True)
                if idade > DIAS_GUARDADO * 86400:
                    continue
            pedido, resposta = _ler(arquivo), _resposta(c)
            if pedido.resposta and pedido.resposta.get("atendido_por") != resposta["atendido_por"]:
                continue  # outro computador recebeu primeiro: quem responde é ele
            if pedido.resposta != resposta:
                pedido.resposta = resposta
                _gravar(arquivo, pedido)
        except (OSError, ValueError, ValidationError):
            pass
