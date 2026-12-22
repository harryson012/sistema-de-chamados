"""Acesso ao banco SQLite. Usa só a biblioteca padrão (sqlite3)."""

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
    fechado_em    TEXT
);
"""


def agora():
    return datetime.now().isoformat(timespec="seconds")


def conectar(caminho=None):
    caminho = caminho or os.environ.get("CHAMADOS_DB", CAMINHO_PADRAO)
    conexao = sqlite3.connect(caminho, check_same_thread=False)
    conexao.row_factory = sqlite3.Row  # linhas viram algo parecido com dicionário
    conexao.execute(ESQUEMA)
    return conexao


def criar(conexao, titulo, descricao, solicitante, prioridade):
    cursor = conexao.execute(
        "INSERT INTO chamados (titulo, descricao, solicitante, prioridade, aberto_em) "
        "VALUES (?, ?, ?, ?, ?)",
        (titulo, descricao, solicitante, prioridade, agora()),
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
