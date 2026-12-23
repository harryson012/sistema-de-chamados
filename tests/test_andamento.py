"""Anotações, prints, correção, reabertura, planilha, cópia de segurança, pedidos da equipe e avisos."""

import json
import os
import socket
import sqlite3
import time
from datetime import datetime
from io import BytesIO

import pytest
from openpyxl import load_workbook

from app import banco, copias, pedidos
from app.programa import config
from app.programa.servidor import Programa
from tests.test_api import abrir, cliente  # noqa: F401
from tests.test_problemas import PC, gravar

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 50
MES = datetime.now().strftime("%Y-%m")
ID = "a" * 32


@pytest.fixture
def con(tmp_path, monkeypatch):
    monkeypatch.setenv("CHAMADOS_DB", str(tmp_path / "teste.db"))
    c = banco.conectar()
    yield c
    c.close()


def pedir(tmp_path, nome=ID, imagem=None, **dados):
    pasta = tmp_path / "inventario" / "pedidos"
    pasta.mkdir(parents=True, exist_ok=True)
    if imagem:
        (pasta / f"{nome}.png").write_bytes(imagem)
    arquivo = pasta / f"{nome}.json"
    arquivo.write_text(json.dumps({"solicitante": "Maria", "setor": "RH", "descricao": "A impressora parou", **dados}), encoding="utf-8")
    return arquivo


def test_anotar_com_print(cliente):
    abrir(cliente)
    config.salvar(tecnico="Harry")
    cliente.post("/ui/chamados/1/anotar", data={"texto": "Peça <b>pedida</b>"}, files={"imagem": ("tela.png", PNG, "image/png")})
    tela = cliente.get("/?chamado=1").text
    assert "Peça &lt;b&gt;pedida&lt;/b&gt;" in tela and "Harry, Hoje" in tela and "/ui/anexos/1" in tela
    imagem = cliente.get("/ui/anexos/1")
    assert imagem.content == PNG and imagem.headers["content-type"] == "image/png" and imagem.headers["x-content-type-options"] == "nosniff"
    assert cliente.get("/ui/anexos/9").status_code == 404


def test_anexo_que_nao_e_imagem_e_recusado(cliente):
    abrir(cliente)
    resposta = cliente.post("/ui/chamados/1/anotar", data={"texto": "olha"}, files={"imagem": ("tela.png", b"<script>1</script>", "image/png")})
    assert "não foi salva" in resposta.text and cliente.get("/ui/anexos/1").status_code == 404
    assert "Escreva a anotação" in cliente.post("/ui/chamados/1/anotar", data={"texto": " "}).text


def test_corrigir(cliente, tmp_path):
    gravar(tmp_path, PC)
    cliente.post("/ui/maquinas/abrir", data={"maquina": "pc-abc123"})
    dados = {"titulo": "Título certo", "descricao": "Texto certo", "solicitante": "Ana", "prioridade": "baixa", "maquina": "pc-abc123"}
    assert "Corrigir chamado 1" in cliente.get("/?chamado=1&acao=corrigir").text
    cliente.post("/ui/chamados/1/corrigir", data=dados)
    c = cliente.get("/chamados/1").json()
    assert (c["titulo"], c["prioridade"], c["status"]) == ("Título certo", "baixa", "aberto") and c["problemas"]
    cliente.post("/ui/chamados/1/corrigir", data=dict(dados, maquina=""))
    c = cliente.get("/chamados/1").json()
    assert not c["maquina"] and not c["problemas"]
    assert "não foi salva" in cliente.post("/ui/chamados/1/corrigir", data=dict(dados, titulo="x")).text


def test_reabrir_guarda_a_solucao(cliente):
    abrir(cliente)
    cliente.post("/ui/chamados/1/fechar", data={"solucao": "Troquei o cabo"})
    cliente.post("/ui/chamados/1/corrigir", data={"titulo": "Sem rede", "descricao": "Cabo", "solicitante": "Ana", "prioridade": "alta", "solucao": "Troquei a tomada"})
    assert "Reabrir chamado" in cliente.get("/?chamado=1").text
    cliente.post("/ui/chamados/1/reabrir")
    c = cliente.get("/chamados/1").json()
    assert c["status"] == "aberto" and c["solucao"] is None and c["fechado_em"] is None
    assert "Solução anterior: Troquei a tomada" in cliente.get("/?chamado=1").text
    assert "não está fechado" in cliente.post("/ui/chamados/1/reabrir").text


def test_planilha_do_mes(cliente, tmp_path):
    gravar(tmp_path, PC)
    cliente.post("/ui/maquinas/abrir", data={"maquina": "pc-abc123"})
    abrir(cliente, "=1+1 fórmula")
    cliente.post("/ui/chamados/1/fechar", data={"solucao": "Disco limpo"})
    resposta = cliente.get(f"/tela/relatorio.xlsx?mes={MES}")
    assert f"chamados-{MES}.xlsx" in resposta.headers["content-disposition"]
    livro = load_workbook(BytesIO(resposta.content))
    assert livro.sheetnames == ["Resumo", "Chamados", "Máquinas"]
    resumo = {l[0]: l[1] for l in livro["Resumo"].iter_rows(values_only=True) if l[0]}
    assert (resumo["Chamados abertos"], resumo["Chamados fechados"], resumo["Ainda sem fechar"]) == (2, 1, 1)
    titulo = livro["Chamados"]["B3"]
    assert titulo.value == "=1+1 fórmula" and titulo.data_type == "s"
    assert livro["Máquinas"]["B2"].value == 1 and "PC-RH-01" in livro["Máquinas"]["A2"].value
    assert cliente.get("/tela/relatorio.xlsx").status_code == 200 and cliente.get("/tela/relatorio.xlsx?mes=1999-01").status_code == 404


def test_copia_diaria_e_restaurar(con, cliente, tmp_path):
    chamado = banco.criar(con, "Mouse", "quebrou", "Ana", "alta")
    banco.anexar(con, chamado["id"], "x", PNG)
    fora = tmp_path / "rede"
    fora.mkdir()
    copias.escolher(str(fora))
    assert copias.diaria(os.environ["CHAMADOS_DB"]) and not copias.diaria(os.environ["CHAMADOS_DB"])
    copia, = fora.iterdir()
    lida = banco.conectar(str(copia))
    assert banco.listar(lida)[0]["titulo"] == "Mouse" and banco.buscar_anexo(lida, 1)["dados"] == PNG
    lida.close()
    for dia in range(1, 32):
        (fora / copias._nome(f"2020-01-{dia:02}")).write_bytes(b"velha")
    (fora / "chamados-OUTRO-PC-2020-01-01.db").write_bytes(b"de outro")
    copias.copiar(os.environ["CHAMADOS_DB"])
    assert len(copias.existentes()) == copias.QUANTAS and copia.exists() and (fora / "chamados-OUTRO-PC-2020-01-01.db").exists()


def test_pasta_de_copia_ruim(con, tmp_path):
    with pytest.raises(ValueError):
        copias.escolher(str(tmp_path / "nao-existe"))
    config.salvar(pasta_copia=str(tmp_path / "sumiu"))
    banco.criar(con, "Mouse", "quebrou", "Ana", "alta")
    p = Programa()
    p.fazer_tarefas()
    assert "acessível" in p.erro_copia


def test_pedido_da_equipe_vira_chamado(con, tmp_path):
    gravar(tmp_path, PC)
    arquivo = pedir(tmp_path, imagem=PNG, identidade="pc-abc123", maquina="PC-RH-01", urgente=True)
    p = Programa()
    p.fazer_tarefas()
    p.fazer_tarefas()
    c, = banco.listar(con)
    assert c["solicitante"] == "Maria, RH" and c["prioridade"] == "alta" and c["maquina"] == "pc-abc123" and "Disco com 96%" in c["descricao"]
    assert banco.anexos(con, c["id"]) and p.mudancas == 1
    resposta = json.loads(arquivo.read_text(encoding="utf-8"))["resposta"]
    assert resposta["chamado"] == c["id"] and resposta["situacao"] == "aberto"
    banco.atender(con, c["id"], "Harry")
    banco.fechar(con, c["id"], "Papel trocado")
    pedidos.responder(con)
    resposta = json.loads(arquivo.read_text(encoding="utf-8"))["resposta"]
    assert (resposta["situacao"], resposta["tecnico"], resposta["solucao"]) == ("fechado", "Harry", "Papel trocado")
    velho = time.time() - 40 * 86400
    os.utime(arquivo, (velho, velho))
    pedidos.responder(con)
    assert arquivo.is_file() and not arquivo.with_suffix(".png").exists()  # o print já está no chamado; o pedido fica para a pessoa ver e reabrir
    velho -= 366 * 86400
    os.utime(arquivo, (velho, velho))
    pedidos.responder(con)
    assert not [a for a in arquivo.parent.iterdir() if not a.name.startswith(("contagem-", "chamados-"))]


def test_pedido_ruim_ou_de_outro_computador_e_ignorado(con, tmp_path):
    pedir(tmp_path, "b" * 32, descricao="x")
    pedir(tmp_path, "c" * 32, descricao="y" * 30000)
    pedir(tmp_path, "nome-errado")
    (tmp_path / "inventario/pedidos" / ("d" * 32 + ".json")).write_text("[1, 2")
    pedir(tmp_path, "e" * 32, resposta={"chamado": 7, "atendido_por": "OUTRO-PC"})
    assert pedidos.receber(con) == []
    pedir(tmp_path, imagem=b"nao e imagem", maquina="PC-NOVO")
    c, = pedidos.receber(con)
    assert "Enviado do computador PC-NOVO" in c["descricao"] and not banco.anexos(con, c["id"])


def test_pedidos_na_pasta_da_equipe(tmp_path):
    inventario = tmp_path / "inventario"
    inventario.mkdir()
    (inventario / "config.json").write_text(json.dumps({"pasta_equipe": str(tmp_path / "rede")}), encoding="utf-8")
    assert pedidos.pasta() == tmp_path / "rede" / "pedidos"


def test_aviso_so_do_que_e_novo(con, tmp_path):
    p, avisos = Programa(), []
    p.bandeja.avisar = lambda titulo, texto: avisos.append((titulo, texto))
    p.fim.wait = lambda *_: False
    gravar(tmp_path, dict(PC, alertas=["Memória de 4 GB"]), momento=1000)
    p.fazer_tarefas()
    assert avisos == []  # o que já estava lá não é novidade
    gravar(tmp_path, PC, momento=2000)
    p.fazer_tarefas()
    p.fazer_tarefas()
    assert len(avisos) == 1 and avisos[0][0] == "Problema em PC-RH-01" and "Disco" in avisos[0][1]
    pedir(tmp_path)
    p.fazer_tarefas()
    assert avisos[1][0] == "Novo pedido de ajuda" and "Maria" in avisos[1][1]
    config.salvar(avisar="nao")
    pedir(tmp_path, "f" * 32)
    p.fazer_tarefas()
    assert len(avisos) == 2 and len(banco.listar(con)) == 2


def test_banco_da_versao_1_5_ganha_as_tabelas_novas(tmp_path):
    velho = sqlite3.connect(tmp_path / "v.db")
    velho.executescript("CREATE TABLE chamados (id INTEGER PRIMARY KEY AUTOINCREMENT, titulo TEXT NOT NULL, descricao TEXT NOT NULL, solicitante TEXT NOT NULL, prioridade TEXT NOT NULL,"
                        "status TEXT NOT NULL DEFAULT 'aberto', tecnico TEXT, solucao TEXT, aberto_em TEXT NOT NULL, atendido_em TEXT, fechado_em TEXT, maquina TEXT, problemas TEXT);"
                        "INSERT INTO chamados (titulo, descricao, solicitante, prioridade, aberto_em) VALUES ('Velho', 'abc', 'Ana', 'alta', '2026-01-01T10:00:00');")
    velho.close()
    c = banco.conectar(str(tmp_path / "v.db"))
    banco.anotar(c, 1, "Harry", "ok")
    assert banco.listar(c)[0]["pedido"] is None and banco.anotacoes(c, 1)
    c.close()


def test_avisa_toda_vez_que_a_janela_fecha(monkeypatch):
    p, avisos, abertas = Programa(), [], []
    p.bandeja.visivel = True
    p.bandeja.avisar = lambda titulo, texto: avisos.append(titulo)
    monkeypatch.setattr("app.programa.janelas.abertas", lambda: abertas)
    monkeypatch.setattr("app.programa.servidor.ESPERA_AVISO", -1)
    p._avisar_que_continua()
    assert not avisos  # iniciou com o Windows, sem janela: não incomoda
    for vez in (1, 2):
        p.janela_abriu()
        p._avisar_que_continua()
        p.janela_fechou()
        abertas.append(1)  # só trocou de tela
        p._avisar_que_continua()
        assert len(avisos) == vez - 1
        abertas.clear()
        p._avisar_que_continua()
        p._avisar_que_continua()
        assert len(avisos) == vez and "ainda está aberto" in avisos[-1]


def test_problemas_novos_do_inventario(cliente, tmp_path):
    gravar(tmp_path, dict(PC, alertas=["Saúde do disco: Samsung SSD 870 EVO com sinal de falha", "Antivírus desligado", "Windows sem atualizar há 74 dias"]))
    cliente.post("/ui/maquinas/abrir", data={"maquina": "pc-abc123"})
    c = cliente.get("/chamados/1").json()
    assert set(c["problemas"]) == {"disco_falha", "antivirus", "windows"} and c["prioridade"] == "alta" and "trocar o disco" in c["descricao"]
