"""Prazo parado, feriados, responsável, peças do estoque e criptografia da rede."""

import json
import socket
import ssl
import threading
import time
from datetime import date, datetime, timedelta

import pytest

from app import banco, contas, estoque, feriados, pedidos, prazos
from app.programa import config, seguro
from app.programa.servidor import Programa
from tests.test_acesso import SENHA, limpo, primeira  # noqa: F401
from tests.test_andamento import con  # noqa: F401
from tests.test_api import abrir, cliente  # noqa: F401


def chamado(aberto, prioridade="media", pausas=(), **outros):
    return {"prioridade": prioridade, "aberto_em": aberto, "reaberto_em": None, "fechado_em": None, "pausas": list(pausas), **outros}


def pausa(de, ate=""):
    return {"de": de, "ate": ate, "motivo": "Peça", "previsao": ""}


# ---------- feriados ----------

def test_feriados_nacionais_e_proprios():
    ajustes = dict(config.carregar(), feriados_proprios="25/01 Aniversário\n24/12/2026 - Véspera\n29/02")
    nome = lambda *d: feriados.nome(date(*d), ajustes)  # noqa: E731
    assert nome(2026, 12, 25) == "Natal" and nome(2026, 4, 3) == "Sexta-feira Santa" and nome(2027, 3, 26) == "Sexta-feira Santa"
    assert nome(2023, 11, 20) == "" and nome(2024, 11, 20) == "Consciência Negra"
    assert nome(2030, 1, 25) == "Aniversário" and nome(2026, 12, 24) == "Véspera" and nome(2027, 12, 24) == "" and nome(2028, 2, 29) == "Feriado"
    assert feriados.nome(date(2026, 12, 25), dict(ajustes, feriados="nao")) == ""
    for ruim in ("natal", "31/02", "10-12"):
        with pytest.raises(ValueError):
            feriados.conferir("25/01 Certo\n" + ruim)


def test_prazo_pula_o_natal():
    assert prazos.somar(datetime(2026, 12, 24, 16, 0), 4) == datetime(2026, 12, 28, 10, 0)
    config.salvar(feriados="nao")
    assert prazos.somar(datetime(2026, 12, 24, 16, 0), 4) == datetime(2026, 12, 25, 10, 0)


def test_feriado_escrito_errado_nao_salva(cliente):
    assert cliente.post("/programa/config", json={"feriados_proprios": "ontem"}).status_code == 500
    assert config.carregar()["feriados_proprios"] == ""
    assert cliente.post("/programa/config", json={"feriados_proprios": "25/01 Cidade"}).status_code == 200
    assert "25/01 Cidade" in cliente.get("/tela/ajustes").text


# ---------- prazo parado ----------

def test_tempo_parado_nao_conta():
    c = chamado("2026-12-21T08:00:00", "alta", [pausa("2026-12-21T10:00:00", "2026-12-22T15:00:00")])  # 4 h de prazo, 2 usadas
    assert prazos.vence(c) == datetime(2026, 12, 22, 17, 0)
    c["pausas"].append(pausa("2026-12-22T16:00:00", "2026-12-22T22:00:00"))  # depois das 18h não havia o que descontar
    assert prazos.vence(c) == datetime(2026, 12, 23, 9, 0)
    noite = chamado("2026-12-21T08:00:00", "alta", [pausa("2026-12-21T19:00:00", "2026-12-21T23:00:00")])
    assert prazos.vence(noite) == datetime(2026, 12, 21, 12, 0)


def test_parado_nao_atrasa_mas_quem_ja_atrasou_continua():
    agora = datetime(2026, 12, 30, 9, 0)
    a_tempo = chamado("2026-12-21T08:00:00", "alta", [pausa("2026-12-21T10:00:00")])
    assert prazos.situacao(a_tempo, agora=agora) == "parado" and prazos.vence(a_tempo, agora=agora) == datetime(2026, 12, 30, 11, 0)
    tarde = chamado("2026-12-21T08:00:00", "alta", [pausa("2026-12-21T14:00:00")])
    assert prazos.situacao(tarde, agora=agora) == "atrasado"


def test_reaberto_ignora_a_pausa_de_antes():
    c = chamado("2026-12-01T08:00:00", "alta", [pausa("2026-12-01T10:00:00", "2026-12-02T10:00:00")], )
    c["reaberto_em"] = "2026-12-21T08:00:00"
    assert prazos.vence(c) == datetime(2026, 12, 21, 12, 0)


def test_parar_e_voltar_pela_tela(cliente, con):
    abrir(cliente)
    assert "Aguardar peça ou resposta" in cliente.get("/?chamado=1").text and "O que o chamado está esperando" in cliente.get("/?chamado=1&acao=pausar").text
    assert "erro" in str(cliente.post("/ui/chamados/1/pausar", data={"motivo": "Outro"}, follow_redirects=False).headers["location"])
    cliente.post("/ui/chamados/1/pausar", data={"motivo": "Peça", "detalhe": "SSD", "previsao": date.today().isoformat()})
    c = banco.buscar(con, 1)
    assert c["status"] == "em_atendimento" and c["tecnico"] and prazos.pausa(c)["motivo"] == "Peça (SSD)"
    tela = cliente.get("/").text
    assert "Aguardando, com o prazo parado" in tela and "Prazo parado" in tela and "1 aguardando" in tela
    assert any("Chegou o dia" in t for t, _ in Programa._prazos(con)["avisos"].values())
    cliente.post("/ui/chamados/1/pausar", data={"motivo": "Peça"})  # já está parado
    assert len(banco.buscar(con, 1)["pausas"]) == 1
    cliente.post("/ui/chamados/1/retomar")
    assert not prazos.pausa(banco.buscar(con, 1)) and "O prazo voltou a contar" in cliente.get("/?chamado=1").text
    cliente.post("/ui/chamados/1/pausar", data={"motivo": "Fornecedor"})
    cliente.post("/ui/chamados/1/fechar", data={"solucao": "Peça trocada"})
    c = banco.buscar(con, 1)
    assert c["status"] == "fechado" and c["pausas"][-1]["ate"]


# ---------- responsável ----------

def test_passar_chamado_e_ver_so_os_meus(limpo):
    chefe = limpo()
    primeira(chefe)
    chefe.post("/ui/contas", data={"nome": "Bia", "usuario": "bia", "email": "bia@empresa.com.br", "senha": "senha-da-bia"})
    novo = {"descricao": "abc", "solicitante": "Ana"}
    for titulo, tecnico in (("Impressora", "Bia"), ("Monitor", ""), ("Teclado", "Inventado")):
        chefe.post("/ui/chamados", data=dict(novo, titulo=titulo, tecnico=tecnico))
    con = chefe.con
    assert [c["tecnico"] for c in banco.listar(con)] == ["Bia", None, None] and banco.buscar(con, 1)["status"] == "aberto"
    assert "Separado para Bia" in chefe.get("/?chamado=1").text
    chefe.post("/ui/chamados/2/atender")
    chefe.post("/ui/chamados/2/passar", data={"tecnico": "Bia", "recado": "Falta o cabo"})
    assert banco.buscar(con, 2)["tecnico"] == "Bia" and "Passado de Harry para Bia. Falta o cabo" in chefe.get("/?chamado=2").text
    chefe.post("/ui/chamados/2/passar", data={"tecnico": "Ninguém disso"})
    chefe.post("/ui/chamados/2/passar", data={"tecnico": ""})  # em atendimento precisa de alguém
    assert banco.buscar(con, 2)["tecnico"] == "Bia"
    bia = limpo()
    bia.post("/entrar", data={"usuario": "bia", "email": "bia@empresa.com.br", "senha": "senha-da-bia"})
    assert "Meus 2" in bia.get("/").text and "Sem responsável 1" in bia.get("/").text
    bia.get("/?de=meus")
    tela = bia.get("/").text
    assert "id='chamado-1'" in tela and "id='chamado-3'" not in tela and "id='chamado-3'" in chefe.get("/").text
    bia.get("/?de=livres")
    assert "id='chamado-3'" in bia.get("/").text and "id='chamado-1'" not in bia.get("/").text
    bia.get("/?de=qualquer")
    assert "id='chamado-1'" in bia.get("/").text
    chefe.post("/ui/chamados/1/fechar", data={"solucao": "Resolvido"})
    assert banco.buscar(con, 1)["tecnico"] == "Harry"  # quem fechou, e não para quem estava separado


# ---------- peças ----------

@pytest.fixture
def pecas():
    pasta = pedidos.pasta().parent / "estoque"
    (pasta / "pecas").mkdir(parents=True)
    (pasta / "movimentos").mkdir()
    ssd = "a" * 32
    (pasta / "pecas" / f"{ssd}.json").write_text(json.dumps({"nome": "SSD <480>", "minimo": 2, "custo": 210.5}), encoding="utf-8")
    (pasta / "pecas" / ("b" * 32 + ".json")).write_text("{ruim", encoding="utf-8")
    (pasta / "movimentos" / ("c" * 32 + ".json")).write_text(json.dumps({"tipo": "entrada", "peca": ssd, "quantidade": 3, "custo": 631.5}), encoding="utf-8")
    estoque._guardado["onde"] = None
    return ssd


def test_fechar_da_baixa_na_peca(cliente, con, pecas):
    abrir(cliente)
    assert "SSD &lt;480&gt; (3 no estoque)" in cliente.get("/?chamado=1&acao=fechar").text and not estoque.baixo()
    r = cliente.post("/ui/chamados/1/fechar", data={"solucao": "SSD trocado", "peca": [pecas, pecas], "quantidade": ["2", "2"]}, follow_redirects=False)
    assert "erro" in r.headers["location"] and banco.buscar(con, 1)["status"] == "aberto"  # quatro, e só há três
    cliente.post("/ui/chamados/1/fechar", data={"solucao": "SSD trocado", "peca": [pecas, ""], "quantidade": ["2", "1"]})
    assert banco.buscar(con, 1)["status"] == "fechado" and "Peças usadas: 2 SSD" in cliente.get("/?chamado=1").text
    assert estoque.pecas()[0]["quantidade"] == 1 and [p["id"] for p in estoque.baixo()] == [pecas]
    saida = next(m for m in estoque.movimentos() if m["tipo"] == "saida")
    assert (saida["quantidade"], saida["custo"], saida["chamado"]) == (-2, 421.0, 1)
    assert any(t == "Estoque baixo" for t, _ in Programa._prazos(con)["avisos"].values())


def test_sem_pecas_o_campo_nao_aparece(cliente):
    abrir(cliente)
    assert "Peças usadas" not in cliente.get("/?chamado=1&acao=fechar").text


# ---------- criptografia ----------

def test_certificado_e_reaproveitado():
    primeiro = seguro.preparar()
    codigo = seguro.impressao()
    assert seguro.preparar() == primeiro and seguro.impressao() == codigo and len(codigo) == 95 and seguro.para_instalar()[:1] == b"\x30"
    (config.pasta_dados() / seguro.CHAVE).write_text("estragada")
    seguro.preparar()
    assert seguro.impressao() not in ("", codigo)


def test_a_rede_atende_com_criptografia(limpo, monkeypatch):
    """Servidor de verdade: o certificado criado aqui precisa ser aceito por quem o instalou."""
    from app.main import app
    from app.programa import __main__ as principal, servidor
    config.salvar(rede="sim")
    monkeypatch.setattr(servidor.programa, "porta_segura", 0)
    monkeypatch.setattr(principal, "PORTAS_REDE", range(18443, 18460))
    principal.abrir_para_a_rede(app, servidor.programa)
    porta = servidor.programa.porta_segura
    assert porta, servidor.programa.erro_rede
    confia = ssl.create_default_context(cafile=str(config.pasta_dados() / seguro.CERTIFICADO))
    for _ in range(50):
        try:
            with socket.create_connection(("127.0.0.1", porta), 5) as s, confia.wrap_socket(s, server_hostname="localhost") as t:
                t.sendall(f"GET /programa/identidade HTTP/1.1\r\nHost: localhost:{porta}\r\nConnection: close\r\n\r\n".encode())
                assert b"sistema-de-chamados" in b"".join(iter(lambda: t.recv(4096), b"")) and t.version() in ("TLSv1.2", "TLSv1.3")
                return
        except ConnectionRefusedError:
            time.sleep(0.1)
    raise AssertionError("não abriu")


# ---------- relatório do mês ----------

def test_resumo_do_mes(cliente, con, monkeypatch, pecas):
    from app import interface, mensal
    abrir(cliente)
    cliente.post("/ui/chamados/1/fechar", data={"solucao": "Resolvido"})
    con.execute("UPDATE chamados SET aberto_em = '2026-01-05T09:00:00', fechado_em = '2026-01-05T11:00:00', nota = 4, titulo = '<b>x</b>'")
    con.commit()
    texto = mensal.pagina(banco.listar(con), [], "2026-01", baixo=[{"nome": "SSD <1>", "quantidade": 0, "minimo": 2}], custos={"pc-x": 1234.5}, hoje=date(2026, 2, 3))
    assert "Janeiro de 2026" in texto and "100%" in texto and "<b>2 h</b>" in texto and "SSD &lt;1&gt;: 0 no estoque" in texto and "R$ 1.234,50" in texto and "Gerado em 03/02/2026" in texto
    assert mensal._antes("2026-01") == "2025-12" and mensal._antes("2026-11") == "2026-10"
    visto = []
    monkeypatch.setattr(interface.pdf, "gerar", lambda pagina: visto.append(pagina) or b"%PDF")
    r = cliente.get("/tela/relatorio.pdf?mes=2026-01")
    assert r.content == b"%PDF" and "suporte-2026-01.pdf" in r.headers["content-disposition"] and visto
    assert cliente.get("/tela/relatorio.pdf?mes=2020-01").status_code == 404
