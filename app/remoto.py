"""Chamados cuidados pelo Inventário de Máquinas: a lista vai para a pasta da equipe, e as mudanças voltam como recados.

O técnico entra com a conta dele no Inventário, em qualquer computador, e fecha, edita ou reabre. Aqui cada pedido é
conferido de novo antes de valer, porque qualquer um da equipe grava nessa pasta.
"""

import json
import os
import re
import socket
import time
from datetime import datetime, timedelta

from pydantic import BaseModel, Field, ValidationError

from . import banco, categorias, pedidos, prazos

RECADOS = "recados"
MAXIMO = 20_000        # bytes de um recado
DIAS_NA_LISTA = 90     # depois de fechado
MAXIMO_FECHADOS = 300
NOMES = {"titulo": "título", "descricao": "descrição", "solicitante": "quem pediu", "prioridade": "prioridade", "categoria": "categoria", "solucao": "solução"}


class Campos(BaseModel):
    titulo: str | None = Field(default=None, min_length=3, max_length=120)
    descricao: str | None = Field(default=None, min_length=3, max_length=12000)
    solicitante: str | None = Field(default=None, min_length=1, max_length=250)
    prioridade: str | None = Field(default=None, pattern="^(alta|media|baixa)$")
    categoria: str | None = Field(default=None, max_length=60)
    solucao: str | None = Field(default=None, min_length=3, max_length=5000)
    motivo: str = Field(default="", max_length=1000)


class Recado(BaseModel):
    chamado: int
    acao: str = Field(pattern="^(fechar|editar|reabrir)$")
    por: str = Field(min_length=1, max_length=80)
    campos: Campos = Campos()


def _gravar(arquivo, texto):
    provisorio = arquivo.with_name(f"{arquivo.name}.{os.getpid()}.tmp")
    provisorio.write_text(texto, encoding="utf-8")
    provisorio.replace(arquivo)


def publicar(conexao, hoje=None):
    """Todos os que esperam e os fechados há pouco. Só grava quando algo mudou."""
    onde = pedidos.pasta()
    if not onde.parent.is_dir():
        return
    desde = ((hoje or datetime.now()) - timedelta(days=DIAS_NA_LISTA)).isoformat(timespec="seconds")
    todos = banco.listar(conexao)
    fechados = sorted((c for c in todos if c["status"] == "fechado" and (c["fechado_em"] or "") >= desde), key=lambda c: c["fechado_em"])[-MAXIMO_FECHADOS:]
    nomes = {m["identidade"]: m["nome"] or m["modelo"] for m in banco.listar_maquinas(conexao, todas=True)}
    lista = [dict({k: c[k] or "" for k in ("titulo", "descricao", "solicitante", "prioridade", "status", "tecnico", "categoria", "solucao", "aberto_em", "fechado_em")},
                  id=c["id"], maquina=nomes.get(c["maquina"], ""), aguardando=(prazos.pausa(c) or {}).get("motivo", "")) for c in [*(c for c in todos if c["status"] != "fechado"), *fechados]]
    arquivo = onde / f"chamados-{re.sub(r'[^A-Za-z0-9-]', '-', socket.gethostname())[:60]}.json"
    novo = json.dumps({"de": socket.gethostname(), "categorias": categorias.lista(), "lista": lista}, ensure_ascii=False)
    try:
        if not arquivo.is_file() or arquivo.read_text(encoding="utf-8") != novo:
            onde.mkdir(exist_ok=True)
            _gravar(arquivo, novo)
    except OSError:
        pass  # rede fora do ar: tenta de novo na próxima vez


def fazer(conexao, dados):
    """Aplica um recado, ou ValueError com o motivo. Devolve o aviso para mostrar."""
    try:
        r = Recado.model_validate(dados)
    except ValidationError as erro:
        raise ValueError("o pedido veio com um campo que não vale") from erro
    c, por, campos = banco.buscar(conexao, r.chamado), " ".join(r.por.split()), r.campos
    if not c:
        raise ValueError("esse chamado não existe mais")
    fechado = c["status"] == "fechado"
    if r.acao == "fechar":
        if fechado:
            raise ValueError("esse chamado já está fechado")
        if not campos.solucao or len(campos.solucao.strip()) < 3:
            raise ValueError("escreva o que foi feito")
        if c["status"] == "aberto":
            banco.assumir(conexao, c["id"], por)
        elif c["tecnico"] != por:
            banco.anotar(conexao, c["id"], por, "Fechado pelo Inventário.")
        banco.fechar(conexao, c["id"], campos.solucao.strip())
        return "Chamado fechado", f"{por} fechou pelo Inventário: {c['titulo']}"
    if r.acao == "reabrir":
        if not fechado:
            raise ValueError("esse chamado não está fechado")
        if campos.motivo.strip():
            banco.anotar(conexao, c["id"], por, campos.motivo.strip())
        banco.reabrir(conexao, c["id"], por)
        return "Chamado reaberto", f"{por} reabriu pelo Inventário: {c['titulo']}"
    novos = {k: v.strip() for k, v in campos.model_dump(exclude={"motivo"}, exclude_none=True).items() if k != "solucao" or fechado}
    if "categoria" in novos and novos["categoria"] not in categorias.lista():
        del novos["categoria"]
    novos = {k: v for k, v in novos.items() if v != (c[k] or "")}
    if any(not v for v in novos.values()):
        raise ValueError("um campo ficou vazio")
    if not novos:
        return None
    junto = {k: novos.get(k, c[k]) for k in NOMES}
    banco.corrigir(conexao, c["id"], junto["titulo"], junto["descricao"], junto["solicitante"], junto["prioridade"], c["maquina"], junto["solucao"], junto["categoria"])
    banco.anotar(conexao, c["id"], por, "Editado pelo Inventário: " + ", ".join(NOMES[k] for k in novos) + ".")
    return "Chamado editado", f"{por} editou pelo Inventário: {junto['titulo']}"


def receber(conexao, depois=lambda: None):
    """Faz os recados deste computador e responde cada um, com a lista já atualizada. Devolve os avisos."""
    onde, avisos = pedidos.pasta().with_name(RECADOS), []
    try:
        arquivos = sorted((a for a in onde.iterdir() if a.suffix == ".recado" and a.stat().st_size <= MAXIMO), key=lambda a: a.stat().st_mtime)
    except OSError:
        return []
    for a in arquivos:
        meu = a.with_suffix(f".{os.getpid()}.lendo")
        try:
            dados = json.loads(a.read_text(encoding="utf-8"))
            if not isinstance(dados, dict) or dados.get("tipo") != "chamado" or dados.get("para") != socket.gethostname():
                continue
            a.rename(meu)
        except (OSError, ValueError):
            continue
        try:
            avisos.append(fazer(conexao, dados))
            depois()
            erro = ""
        except ValueError as falha:
            erro = str(falha)
        try:
            _gravar(a.with_suffix(".feito"), json.dumps({"erro": erro}, ensure_ascii=False))
            meu.unlink(missing_ok=True)
        except OSError:
            pass
    return [x for x in avisos if x]


def limpar():
    """Respostas que ninguém buscou, de quem fechou o programa antes."""
    try:
        for a in pedidos.pasta().with_name(RECADOS).iterdir():
            if a.suffix in (".feito", ".lendo") and time.time() - a.stat().st_mtime > 86400:
                a.unlink(missing_ok=True)
    except OSError:
        pass
