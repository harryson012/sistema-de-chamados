"""Tarefas que se repetem: abrem um chamado sozinhas no dia marcado."""

from calendar import monthrange
from datetime import date, timedelta

from . import banco, categorias

UNIDADES = {"dia": ("dia", "dias"), "semana": ("semana", "semanas"), "mes": ("mês", "meses")}
SOLICITANTE = "Tarefa programada"


def seguinte(data, cada, unidade, dia):
    """A próxima data. 'dia' é o dia do mês do começo: 31 vira 28 em fevereiro e volta a 31 em março."""
    if unidade == "dia":
        return data + timedelta(days=cada)
    if unidade == "semana":
        return data + timedelta(weeks=cada)
    meses = data.month - 1 + cada
    ano, mes = data.year + meses // 12, meses % 12 + 1
    return date(ano, mes, min(dia, monthrange(ano, mes)[1]))


def listar(conexao):
    return [dict(l) for l in conexao.execute("SELECT * FROM tarefas ORDER BY proxima, id")]


def criar(conexao, titulo, descricao, prioridade, categoria, cada, unidade, comeca):
    titulo, descricao = " ".join(titulo.split())[:120], descricao.strip()[:5000]
    if len(titulo) < 3:
        raise ValueError("escreva o título da tarefa")
    if unidade not in UNIDADES or not 1 <= cada <= 365:
        raise ValueError("escolha de quanto em quanto tempo ela se repete")
    try:
        inicio = date.fromisoformat(comeca)
    except ValueError as erro:
        raise ValueError("escolha a data da primeira vez") from erro
    if inicio < date.today():
        raise ValueError("a primeira vez não pode ser no passado")
    conexao.execute("INSERT INTO tarefas (titulo, descricao, prioridade, categoria, cada, unidade, dia, proxima) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (titulo, descricao or titulo, prioridade, categorias.valida(categoria, titulo, descricao), cada, unidade, inicio.day, inicio.isoformat()))
    conexao.commit()


def excluir(conexao, tarefa_id):
    conexao.execute("DELETE FROM tarefas WHERE id = ?", (tarefa_id,))
    conexao.commit()


def abrir_as_de_hoje(conexao, hoje=None):
    """Abre um chamado para cada tarefa vencida. Se o da vez anterior ainda está aberto, não abre outro."""
    hoje, abertos = hoje or date.today(), []
    for t in listar(conexao):
        proxima = date.fromisoformat(t["proxima"])
        if proxima > hoje:
            continue
        while proxima <= hoje:  # computador desligado por semanas: um chamado só, e não um por vez perdida
            proxima = seguinte(proxima, t["cada"], t["unidade"], t["dia"])
        conexao.execute("UPDATE tarefas SET proxima = ? WHERE id = ?", (proxima.isoformat(), t["id"]))
        conexao.commit()
        if not conexao.execute("SELECT 1 FROM chamados WHERE tarefa = ? AND status <> 'fechado'", (t["id"],)).fetchone():
            abertos.append(banco.criar(conexao, t["titulo"], t["descricao"], SOLICITANTE, t["prioridade"], categoria=t["categoria"], tarefa=t["id"]))
    return abertos


def frequencia(tarefa):
    um, varios = UNIDADES[tarefa["unidade"]]
    if tarefa["cada"] == 1:
        return {"dia": "Todo dia", "semana": "Toda semana", "mes": "Todo mês"}[tarefa["unidade"]]
    return f"A cada {tarefa['cada']} {varios}"
