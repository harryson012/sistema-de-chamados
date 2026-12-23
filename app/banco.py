"""Acesso ao banco SQLite. Usa só a biblioteca padrão (sqlite3)."""

import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

from . import categorias, contas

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
    maquina       TEXT,
    problemas     TEXT,
    pedido        TEXT,
    reaberto_em   TEXT,
    categoria     TEXT,
    tarefa        INTEGER,
    nota          INTEGER,
    avaliado_em   TEXT,
    pausas        TEXT
);
CREATE TABLE IF NOT EXISTS tarefas (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo        TEXT NOT NULL,
    descricao     TEXT NOT NULL,
    prioridade    TEXT NOT NULL,
    categoria     TEXT NOT NULL,
    cada          INTEGER NOT NULL,
    unidade       TEXT NOT NULL,
    dia           INTEGER NOT NULL,
    proxima       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS anotacoes (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    chamado       INTEGER NOT NULL,
    autor         TEXT NOT NULL,
    texto         TEXT NOT NULL,
    criado_em     TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS anexos (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    chamado       INTEGER NOT NULL,
    nome          TEXT NOT NULL,
    tipo          TEXT NOT NULL,
    dados         BLOB NOT NULL,
    criado_em     TEXT NOT NULL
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
    recebido_em   TEXT NOT NULL,
    automatica    INTEGER NOT NULL DEFAULT 0,
    na_lista      INTEGER NOT NULL DEFAULT 1
);
"""
CAMPOS_MAQUINA = ("identidade", "nome", "tipo", "fabricante", "modelo", "serie", "responsavel", "setor",
                  "patrimonio", "detalhes", "alertas", "atualizado", "recebido_em", "automatica", "na_lista")
MAXIMO_ANEXO = 10_000_000  # bytes
# Só imagens, reconhecidas pelo conteúdo e não pelo nome: é o que a tela pode mostrar sem risco.
IMAGENS = ((b"\x89PNG\r\n\x1a\n", "image/png"), (b"\xff\xd8\xff", "image/jpeg"), (b"GIF87a", "image/gif"), (b"GIF89a", "image/gif"))
# Colunas criadas depois da primeira versão: bancos antigos ganham sem perder os chamados.
COLUNAS_NOVAS = (("contas", "email", "TEXT NOT NULL DEFAULT ''"), ("chamados", "maquina", "TEXT"), ("chamados", "problemas", "TEXT"), ("chamados", "pedido", "TEXT"), ("chamados", "reaberto_em", "TEXT"),
                 ("chamados", "categoria", "TEXT"), ("chamados", "tarefa", "INTEGER"), ("chamados", "nota", "INTEGER"), ("chamados", "avaliado_em", "TEXT"), ("chamados", "pausas", "TEXT"),
                 ("maquinas", "automatica", "INTEGER NOT NULL DEFAULT 0"), ("maquinas", "na_lista", "INTEGER NOT NULL DEFAULT 1"))


def agora():
    return datetime.now().isoformat(timespec="seconds")


def conectar(caminho=None):
    caminho = caminho or os.environ.get("CHAMADOS_DB", CAMINHO_PADRAO)
    conexao = sqlite3.connect(caminho, check_same_thread=False)
    conexao.row_factory = sqlite3.Row  # linhas viram algo parecido com dicionário
    preparar(conexao)
    return conexao


def preparar(conexao):
    """Cria o que falta no banco, novo ou de uma versão anterior."""
    conexao.executescript(ESQUEMA + contas.ESQUEMA)
    if "aqui" not in [c["name"] for c in conexao.execute("PRAGMA table_info(sessoes)")]:
        conexao.executescript("DROP TABLE sessoes;" + contas.ESQUEMA)  # até a 2.1.0 todo mundo ficava conectado: agora entra uma vez
    for tabela, coluna, tipo in COLUNAS_NOVAS:
        if coluna not in [c["name"] for c in conexao.execute(f"PRAGMA table_info({tabela})")]:
            conexao.execute(f"ALTER TABLE {tabela} ADD COLUMN {coluna} {tipo}")
    for c in conexao.execute("SELECT id, titulo, descricao, problemas FROM chamados WHERE categoria IS NULL").fetchall():
        conexao.execute("UPDATE chamados SET categoria = ? WHERE id = ?", (categorias.adivinhar(c["titulo"], c["descricao"], json.loads(c["problemas"] or "[]")), c["id"]))
    conexao.commit()


def copiar(origem, conexao):
    """Troca o conteúdo do banco aberto pelo de outro arquivo chamados.db. O arquivo de origem não muda."""
    outro = sqlite3.connect(f"{Path(origem).resolve().as_uri()}?mode=ro", uri=True)
    try:
        if not outro.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'chamados'").fetchone():
            raise ValueError("esse arquivo não é um banco do Sistema de Chamados")
        outro.backup(conexao)
    except sqlite3.DatabaseError as erro:
        raise ValueError("esse arquivo não é um banco do Sistema de Chamados") from erro
    finally:
        outro.close()
    preparar(conexao)


def criar(conexao, titulo, descricao, solicitante, prioridade, maquina=None, problemas=(), pedido=None, categoria=None, tarefa=None, tecnico=None):
    """Com 'tecnico', o chamado já nasce separado para essa pessoa, que ainda não começou a atender."""
    cursor = conexao.execute(
        "INSERT INTO chamados (titulo, descricao, solicitante, prioridade, aberto_em, maquina, problemas, pedido, categoria, tarefa, tecnico) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (titulo, descricao, solicitante, prioridade, agora(), maquina or None, json.dumps(list(problemas)) if problemas else None, pedido,
         categorias.valida(categoria, titulo, descricao, problemas), tarefa, tecnico or None),
    )
    conexao.commit()
    return buscar(conexao, cursor.lastrowid)


def buscar(conexao, chamado_id):
    linha = conexao.execute("SELECT * FROM chamados WHERE id = ?", (chamado_id,)).fetchone()
    return _chamado(linha) if linha else None


def _chamado(linha):
    return dict(linha, problemas=json.loads(linha["problemas"] or "[]"), pausas=json.loads(linha["pausas"] or "[]"))


def listar(conexao, status=None):
    if status:
        linhas = conexao.execute(
            "SELECT * FROM chamados WHERE status = ? ORDER BY id", (status,)
        ).fetchall()
    else:
        linhas = conexao.execute("SELECT * FROM chamados ORDER BY id").fetchall()
    return [_chamado(l) for l in linhas]


def atender(conexao, chamado_id, tecnico):
    conexao.execute(
        "UPDATE chamados SET status = 'em_atendimento', tecnico = ?, atendido_em = ? WHERE id = ? AND status = 'aberto'",
        (tecnico, agora(), chamado_id),
    )
    conexao.commit()
    return buscar(conexao, chamado_id)


def _gravar_pausas(conexao, chamado_id, pausas):
    conexao.execute("UPDATE chamados SET pausas = ? WHERE id = ?", (json.dumps(pausas, ensure_ascii=False), chamado_id))


def pausar(conexao, chamado_id, motivo, autor, previsao=""):
    """O prazo para de correr. Quem pausa um chamado que ninguém atendia passa a cuidar dele."""
    c = buscar(conexao, chamado_id)
    if c["status"] == "aberto":
        conexao.execute("UPDATE chamados SET status = 'em_atendimento', tecnico = COALESCE(tecnico, ?), atendido_em = ? WHERE id = ?", (autor, agora(), chamado_id))
    _gravar_pausas(conexao, chamado_id, c["pausas"] + [{"de": agora(), "ate": "", "motivo": motivo, "previsao": previsao}])
    anotar(conexao, chamado_id, autor, f"Prazo parado, aguardando: {motivo}" + (f". Previsto para {'/'.join(reversed(previsao.split('-')))}" if previsao else ""))
    return buscar(conexao, chamado_id)


def _encerrar_pausa(conexao, c):
    if c["pausas"] and not c["pausas"][-1]["ate"]:
        c["pausas"][-1]["ate"] = agora()
        _gravar_pausas(conexao, c["id"], c["pausas"])
        return True
    return False


def retomar(conexao, chamado_id, autor):
    if _encerrar_pausa(conexao, buscar(conexao, chamado_id)):
        anotar(conexao, chamado_id, autor, "O prazo voltou a contar")
    return buscar(conexao, chamado_id)


def passar(conexao, chamado_id, tecnico, autor, recado=""):
    """Muda o responsável. Um chamado que ninguém começou continua esperando atendimento, agora separado para ele."""
    antes = buscar(conexao, chamado_id)["tecnico"]
    conexao.execute("UPDATE chamados SET tecnico = ? WHERE id = ?", (tecnico or None, chamado_id))
    anotar(conexao, chamado_id, autor, (f"Passado de {antes} para {tecnico}" if antes and tecnico else f"Passado para {tecnico}" if tecnico else f"{antes} deixou de ser responsável") + (f". {recado}" if recado else ""))
    return buscar(conexao, chamado_id)


def fechar(conexao, chamado_id, solucao):
    _encerrar_pausa(conexao, buscar(conexao, chamado_id))
    conexao.execute(
        "UPDATE chamados SET status = 'fechado', solucao = ?, fechado_em = ? WHERE id = ?",
        (solucao, agora(), chamado_id),
    )
    conexao.commit()
    return buscar(conexao, chamado_id)


def corrigir(conexao, chamado_id, titulo, descricao, solicitante, prioridade, maquina, solucao=None, categoria=None, tecnico=None):
    """Trocar a máquina solta os problemas da anterior, que voltam para a fila dela."""
    conexao.execute("UPDATE chamados SET titulo = ?, descricao = ?, solicitante = ?, prioridade = ?, solucao = COALESCE(?, solucao), "
                    "categoria = COALESCE(?, categoria), tecnico = COALESCE(?, tecnico), "
                    "problemas = CASE WHEN COALESCE(maquina, '') = ? THEN problemas END, maquina = ? WHERE id = ?",
                    (titulo, descricao, solicitante, prioridade, solucao, categoria, tecnico, maquina or "", maquina or None, chamado_id))
    conexao.commit()
    return buscar(conexao, chamado_id)


def reabrir(conexao, chamado_id, autor):
    """Volta para a fila de abertos. A solução anterior fica registrada nas anotações."""
    c = buscar(conexao, chamado_id)
    anotar(conexao, chamado_id, autor or "Sistema", f"Chamado reaberto. Solução anterior: {c['solucao']}")
    conexao.execute("UPDATE chamados SET status = 'aberto', tecnico = NULL, solucao = NULL, atendido_em = NULL, fechado_em = NULL, reaberto_em = ? WHERE id = ?", (agora(), chamado_id))
    conexao.commit()
    return buscar(conexao, chamado_id)


def assumir(conexao, chamado_id, tecnico):
    """Fechado direto da fila: fica registrado quem fechou."""
    conexao.execute("UPDATE chamados SET tecnico = ? WHERE id = ?", (tecnico, chamado_id))
    conexao.commit()


def avaliar(conexao, chamado_id, nota, quando):
    conexao.execute("UPDATE chamados SET nota = ?, avaliado_em = ? WHERE id = ?", (nota, quando, chamado_id))
    conexao.commit()


def anotar(conexao, chamado_id, autor, texto):
    conexao.execute("INSERT INTO anotacoes (chamado, autor, texto, criado_em) VALUES (?, ?, ?, ?)", (chamado_id, autor, texto, agora()))
    conexao.commit()


def anotacoes(conexao, chamado_id):
    return [dict(l) for l in conexao.execute("SELECT * FROM anotacoes WHERE chamado = ? ORDER BY id", (chamado_id,))]


def anexar(conexao, chamado_id, nome, dados):
    """Guarda a imagem dentro do banco, para ir junto na cópia de segurança."""
    tipo = next((t for inicio, t in IMAGENS if dados.startswith(inicio)), "image/webp" if dados[:4] == b"RIFF" and dados[8:12] == b"WEBP" else None)
    if not tipo:
        raise ValueError("o anexo precisa ser uma imagem PNG, JPG, GIF ou WebP")
    if len(dados) > MAXIMO_ANEXO:
        raise ValueError("a imagem passa de 10 MB")
    conexao.execute("INSERT INTO anexos (chamado, nome, tipo, dados, criado_em) VALUES (?, ?, ?, ?, ?)", (chamado_id, nome[:120], tipo, dados, agora()))
    conexao.commit()


def anexos(conexao, chamado_id):
    return [dict(l) for l in conexao.execute("SELECT id, nome, tipo, criado_em FROM anexos WHERE chamado = ? ORDER BY id", (chamado_id,))]


def buscar_anexo(conexao, anexo_id):
    linha = conexao.execute("SELECT * FROM anexos WHERE id = ?", (anexo_id,)).fetchone()
    return dict(linha) if linha else None


def pedidos_recebidos(conexao):
    return {l["pedido"] for l in conexao.execute("SELECT pedido FROM chamados WHERE pedido IS NOT NULL")}


def incluir_problemas(conexao, chamado_id, texto, prioridade, problemas):
    """Junta problemas novos da mesma máquina a um chamado que ainda não foi fechado."""
    atual = buscar(conexao, chamado_id)
    conexao.execute("UPDATE chamados SET descricao = ?, prioridade = ?, problemas = ? WHERE id = ?",
                    (f"{atual['descricao']}\n\n{texto}", prioridade, json.dumps(list(dict.fromkeys(atual["problemas"] + list(problemas)))), chamado_id))
    conexao.commit()
    return buscar(conexao, chamado_id)


# ---------- máquinas, recebidas do Inventário de Máquinas ----------

def salvar_maquinas(conexao, maquinas, lista_completa=False):
    """Grava ou atualiza pelo código de identidade.

    Máquina que não veio continua como estava, a não ser que a lista seja completa: aí ela sai
    da lista (foi baixada no inventário), mas os chamados dela continuam mostrando qual era.
    """
    marcas = ", ".join("?" * len(CAMPOS_MAQUINA))
    mudancas = ", ".join(f"{c} = excluded.{c}" for c in CAMPOS_MAQUINA[1:])
    momento = agora()
    with conexao:
        if lista_completa:
            conexao.execute("UPDATE maquinas SET na_lista = 0")
        conexao.executemany(
            f"INSERT INTO maquinas ({', '.join(CAMPOS_MAQUINA)}) VALUES ({marcas}) "
            f"ON CONFLICT(identidade) DO UPDATE SET {mudancas}",
            [tuple(dict(m, alertas=json.dumps(m["alertas"], ensure_ascii=False), recebido_em=momento,
                        automatica=int(m.get("automatica", False)), na_lista=1)[c] for c in CAMPOS_MAQUINA) for m in maquinas])


def listar_maquinas(conexao, todas=False):
    """As máquinas, cada uma com os chamados ainda abertos e os problemas que já estão neles."""
    # Chamado fechado depois da última leitura também conta: o alerta é velho até a máquina ser lida de novo.
    pendentes = {}
    for c in conexao.execute("SELECT c.id, c.maquina, c.problemas, c.status FROM chamados c JOIN maquinas m ON m.identidade = c.maquina "
                             "WHERE c.status != 'fechado' OR (m.atualizado != '' AND c.fechado_em > m.atualizado) ORDER BY c.id"):
        ids, problemas = pendentes.setdefault(c["maquina"], ([], {}))
        if c["status"] != "fechado":
            ids.append(c["id"])
        problemas.update(dict.fromkeys(json.loads(c["problemas"] or "[]"), c["id"]))
    linhas = conexao.execute(f"SELECT * FROM maquinas {'' if todas else 'WHERE na_lista = 1'} "
                             "ORDER BY nome COLLATE NOCASE, modelo COLLATE NOCASE").fetchall()
    lista = []
    for linha in linhas:
        ids, problemas = pendentes.get(linha["identidade"], ([], {}))
        lista.append(dict(linha, alertas=json.loads(linha["alertas"]), automatica=bool(linha["automatica"]), na_lista=bool(linha["na_lista"]),
                          chamados_pendentes=len(ids), chamado_pendente=ids[0] if ids else None, problemas_em_chamado=problemas))
    return lista


def buscar_maquina(conexao, identidade):
    return next((m for m in listar_maquinas(conexao, todas=True) if m["identidade"] == identidade), None)
