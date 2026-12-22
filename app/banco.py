"""Acesso ao banco SQLite. Usa só a biblioteca padrão (sqlite3)."""

import json
import os
import sqlite3
from datetime import datetime

CAMINHO_PADRAO = "chamados.db"

ESQUEMA = """
CREATE TABLE IF NOT EXISTS chamados (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo        TEXT NOT NULL,
    descricao     TEXT NOT NULL,
    solicitante   TEXT NOT NULL,
    prioridade    TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'aberto',
    tecnico       TEXT,
    solucao       TEXT,
    aberto_em     TEXT NOT NULL,
    atendido_em   TEXT,
    fechado_em    TEXT,
    maquina       TEXT
);
CREATE TABLE IF NOT EXISTS maquinas (
    identidade    TEXT PRIMARY KEY,
    nome          TEXT NOT NULL,
    tipo          TEXT NOT NULL,
    fabricante    TEXT NOT NULL,
    modelo        TEXT NOT NULL,
    serie         TEXT NOT NULL,
    responsavel   TEXT NOT NULL,
    setor         TEXT NOT NULL,
    patrimonio    TEXT NOT NULL,
    detalhes      TEXT NOT NULL,
    alertas       TEXT NOT NULL,
    atualizado    TEXT NOT NULL,
    recebido_em   TEXT NOT NULL
);
"""
CAMPOS_MAQUINA = ("identidade", "nome", "tipo", "fabricante", "modelo", "serie", "responsavel", "setor",
                  "patrimonio", "detalhes", "alertas", "atualizado", "recebido_em")


def agora():
    return datetime.now().isoformat(timespec="seconds")


def conectar(caminho=None):
    caminho = caminho or os.environ.get("CHAMADOS_DB", CAMINHO_PADRAO)
    conexao = sqlite3.connect(caminho, check_same_thread=False)
    conexao.row_factory = sqlite3.Row  # linhas viram algo parecido com dicionário
    conexao.executescript(ESQUEMA)
    # Banco criado por uma versão anterior: ganha a coluna nova sem perder os chamados.
    if "maquina" not in [c["name"] for c in conexao.execute("PRAGMA table_info(chamados)")]:
        conexao.execute("ALTER TABLE chamados ADD COLUMN maquina TEXT")
    conexao.commit()
    return conexao


def criar(conexao, titulo, descricao, solicitante, prioridade, maquina=None):
    cursor = conexao.execute(
        "INSERT INTO chamados (titulo, descricao, solicitante, prioridade, aberto_em, maquina) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (titulo, descricao, solicitante, prioridade, agora(), maquina or None),
    )
    conexao.commit()
    return buscar(conexao, cursor.lastrowid)


def buscar(conexao, chamado_id):
    linha = conexao.execute("SELECT * FROM chamados WHERE id = ?", (chamado_id,)).fetchone()
    return dict(linha) if linha else None


def listar(conexao, status=None):
    if status:
        linhas = conexao.execute(
            "SELECT * FROM chamados WHERE status = ? ORDER BY id", (status,)
        ).fetchall()
    else:
        linhas = conexao.execute("SELECT * FROM chamados ORDER BY id").fetchall()
    return [dict(l) for l in linhas]


def atender(conexao, chamado_id, tecnico):
    conexao.execute(
        "UPDATE chamados SET status = 'em_atendimento', tecnico = ?, atendido_em = ? WHERE id = ?",
        (tecnico, agora(), chamado_id),
    )
    conexao.commit()
    return buscar(conexao, chamado_id)


def fechar(conexao, chamado_id, solucao):
    conexao.execute(
        "UPDATE chamados SET status = 'fechado', solucao = ?, fechado_em = ? WHERE id = ?",
        (solucao, agora(), chamado_id),
    )
    conexao.commit()
    return buscar(conexao, chamado_id)


# ---------- máquinas, recebidas do Inventário de Máquinas ----------

def salvar_maquinas(conexao, maquinas):
    """Grava ou atualiza pelo código de identidade. Máquina que não veio na lista continua como estava."""
    marcas = ", ".join("?" * len(CAMPOS_MAQUINA))
    mudancas = ", ".join(f"{c} = excluded.{c}" for c in CAMPOS_MAQUINA[1:])
    momento = agora()
    with conexao:
        conexao.executemany(
            f"INSERT INTO maquinas ({', '.join(CAMPOS_MAQUINA)}) VALUES ({marcas}) "
            f"ON CONFLICT(identidade) DO UPDATE SET {mudancas}",
            [tuple(dict(m, alertas=json.dumps(m["alertas"], ensure_ascii=False), recebido_em=momento)[c]
                   for c in CAMPOS_MAQUINA) for m in maquinas])


def _maquina(linha):
    return dict(linha, alertas=json.loads(linha["alertas"]))


def listar_maquinas(conexao):
    """Todas as máquinas, com quantos chamados cada uma ainda tem abertos."""
    linhas = conexao.execute(
        "SELECT m.*, (SELECT COUNT(*) FROM chamados c WHERE c.maquina = m.identidade AND c.status != 'fechado') "
        "AS chamados_pendentes FROM maquinas m ORDER BY nome COLLATE NOCASE, modelo COLLATE NOCASE").fetchall()
    return [_maquina(l) for l in linhas]


def buscar_maquina(conexao, identidade):
    return next((m for m in listar_maquinas(conexao) if m["identidade"] == identidade), None)
