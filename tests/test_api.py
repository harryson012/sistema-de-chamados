import pytest
from fastapi.testclient import TestClient

from app import banco, contas
from app.main import app, conexao


@pytest.fixture
def cliente(tmp_path):
    con = banco.conectar(str(tmp_path / "teste.db"))
    app.dependency_overrides[conexao] = lambda: con
    conta, _ = contas.criar(con, "Harry", "harry", "segredo-123", contas.ADMIN)
    c = TestClient(app, base_url="http://127.0.0.1:8000")
    c.cookies.set(contas.COOKIE, contas.abrir_sessao(con, conta["id"]))
    yield c
    app.dependency_overrides.clear()
    con.close()


def abrir(cliente, titulo="Impressora não imprime", prioridade="alta"):
    resposta = cliente.post("/chamados", json={
        "titulo": titulo, "descricao": "Erro de papel no 2º andar",
        "solicitante": "Maria", "prioridade": prioridade,
    })
    assert resposta.status_code == 201
    return resposta.json()


def test_abrir_chamado(cliente):
    chamado = abrir(cliente)
    assert chamado["id"] == 1
    assert chamado["status"] == "aberto"


def test_titulo_curto_e_recusado(cliente):
    resposta = cliente.post("/chamados", json={"titulo": "x", "descricao": "abc", "solicitante": "Ana"})
    assert resposta.status_code == 422


def test_fluxo_completo(cliente):
    chamado = abrir(cliente)
    atendido = cliente.post(f"/chamados/{chamado['id']}/atender", json={"tecnico": "Harry"}).json()
    assert atendido["status"] == "em_atendimento"
    fechado = cliente.post(f"/chamados/{chamado['id']}/fechar",
                           json={"solucao": "Bandeja ajustada"}).json()
    assert fechado["status"] == "fechado"
    assert fechado["fechado_em"] is not None


def test_nao_atende_chamado_fechado(cliente):
    chamado = abrir(cliente)
    cliente.post(f"/chamados/{chamado['id']}/fechar", json={"solucao": "Resolvido"})
    resposta = cliente.post(f"/chamados/{chamado['id']}/atender", json={"tecnico": "Harry"})
    assert resposta.status_code == 409


def test_chamado_inexistente(cliente):
    assert cliente.get("/chamados/999").status_code == 404


def test_filtrar_por_status(cliente):
    abrir(cliente, "Sem internet")
    segundo = abrir(cliente, "Mouse quebrado", "baixa")
    cliente.post(f"/chamados/{segundo['id']}/fechar", json={"solucao": "Mouse trocado"})
    abertos = cliente.get("/chamados", params={"status": "aberto"}).json()
    assert [c["titulo"] for c in abertos] == ["Sem internet"]


def test_relatorio(cliente):
    abrir(cliente, "Sem internet")
    segundo = abrir(cliente, "Mouse quebrado", "baixa")
    cliente.post(f"/chamados/{segundo['id']}/fechar", json={"solucao": "Mouse trocado"})
    dados = cliente.get("/relatorio").json()
    assert dados["total"] == 2
    assert dados["por_status"] == {"aberto": 1, "fechado": 1}
    assert dados["tempo_medio_resolucao_min"] is not None
