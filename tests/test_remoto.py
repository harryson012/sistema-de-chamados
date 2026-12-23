"""Os chamados cuidados pelo Inventário: a lista na pasta da equipe e os recados dos técnicos."""

import json
import socket
from datetime import datetime, timedelta

import pytest

from app import banco, pedidos, remoto
from tests.test_andamento import con, pedir  # noqa: F401

EU = socket.gethostname()


@pytest.fixture
def pasta(con, tmp_path, monkeypatch):  # noqa: F811
    onde = tmp_path / "equipe"
    onde.mkdir()
    monkeypatch.setattr(pedidos, "pasta", lambda: onde / "pedidos")
    (onde / "recados").mkdir()
    return onde


def recado(pasta, nome, **dados):
    (pasta / "recados" / f"{nome}.recado").write_text(json.dumps({"tipo": "chamado", "para": EU, "chamado": 1, "por": "Bia", "campos": {}, **dados}), encoding="utf-8")


def resposta(pasta, nome):
    return json.loads((pasta / "recados" / f"{nome}.feito").read_text(encoding="utf-8"))["erro"]


def lista(pasta):
    arquivo, = (pasta / "pedidos").glob("chamados-*.json")
    return json.loads(arquivo.read_text(encoding="utf-8"))


def test_lista_vai_para_a_pasta(con, pasta):  # noqa: F811
    for n in range(3):
        banco.criar(con, f"Chamado {n}", "descrição", "Ana", "media")
    banco.fechar(con, 2, "feito")
    banco.fechar(con, 3, "feito")
    con.execute("UPDATE chamados SET fechado_em = ? WHERE id = 3", ((datetime.now() - timedelta(days=100)).isoformat(),))
    remoto.publicar(con)
    dados = lista(pasta)
    assert dados["de"] == EU and "Impressora" in dados["categorias"] and [(c["id"], c["status"]) for c in dados["lista"]] == [(1, "aberto"), (2, "fechado")]


def test_fechar_editar_e_reabrir(con, pasta):  # noqa: F811
    banco.criar(con, "Sem rede", "descrição", "Ana", "media")
    recado(pasta, "a", acao="editar", campos={"titulo": "Sem rede na sala 2", "prioridade": "alta", "categoria": "Inventada"})
    avisos = remoto.receber(con, depois=lambda: remoto.publicar(con))
    c = banco.buscar(con, 1)
    assert (c["titulo"], c["prioridade"], c["descricao"]) == ("Sem rede na sala 2", "alta", "descrição") and c["categoria"] != "Inventada"
    assert avisos[0][0] == "Chamado editado" and resposta(pasta, "a") == "" and lista(pasta)["lista"][0]["prioridade"] == "alta"
    recado(pasta, "b", acao="fechar", campos={"solucao": "Cabo trocado"})
    remoto.receber(con)
    c = banco.buscar(con, 1)
    assert (c["status"], c["tecnico"], c["solucao"]) == ("fechado", "Bia", "Cabo trocado")
    recado(pasta, "c", acao="fechar", campos={"solucao": "De novo"})
    remoto.receber(con)
    assert "já está fechado" in resposta(pasta, "c") and banco.buscar(con, 1)["solucao"] == "Cabo trocado"
    recado(pasta, "d", acao="reabrir", campos={"motivo": "voltou a cair"})
    remoto.receber(con)
    assert banco.buscar(con, 1)["status"] == "aberto"
    notas = " ".join(n["texto"] for n in banco.anotacoes(con, 1))
    assert "Editado pelo Inventário: título, prioridade." in notas and "voltou a cair" in notas and "Cabo trocado" in notas


def test_so_faz_o_que_e_para_este_computador_e_vale(con, pasta):  # noqa: F811
    banco.criar(con, "Sem rede", "descrição", "Ana", "media")
    recado(pasta, "outro", acao="fechar", para="OUTRO-PC", campos={"solucao": "abc"})
    recado(pasta, "senha", tipo="senha")
    (pasta / "recados" / "lixo.recado").write_text("[1, 2", encoding="utf-8")
    recado(pasta, "apagar", acao="apagar")
    recado(pasta, "curto", acao="fechar", campos={"solucao": "x"})
    recado(pasta, "sumiu", acao="reabrir", chamado=99)
    recado(pasta, "longo", acao="editar", campos={"titulo": "x" * 500})
    assert remoto.receber(con) == []
    assert banco.buscar(con, 1)["status"] == "aberto" and banco.buscar(con, 1)["titulo"] == "Sem rede"
    assert all(resposta(pasta, n) for n in ("apagar", "curto", "sumiu", "longo"))
    assert {a.name for a in (pasta / "recados").glob("*.recado")} == {"outro.recado", "senha.recado", "lixo.recado"}


def test_a_conta_de_quem_pediu_continua_no_pedido(con, pasta):  # noqa: F811
    (pasta / "pedidos").mkdir()
    arquivo = pasta / "pedidos" / f"{'c' * 32}.json"
    arquivo.write_text(json.dumps({"solicitante": "Ana", "descricao": "Sem rede", "conta": "abc123"}), encoding="utf-8")
    pedidos.receber(con)
    pedidos.responder(con)
    guardado = json.loads(arquivo.read_text(encoding="utf-8"))
    assert guardado["conta"] == "abc123" and guardado["resposta"]["situacao"] == "aberto"
