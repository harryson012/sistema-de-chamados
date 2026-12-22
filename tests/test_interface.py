from tests.test_api import cliente  # noqa: F401  (reaproveita o banco temporário)


def test_pagina_inicial_abre(cliente):
    resposta = cliente.get("/")
    assert resposta.status_code == 200
    assert "Sistema de Chamados" in resposta.text


def test_abrir_atender_e_fechar_pela_tela(cliente):
    cliente.post("/ui/chamados", data={"titulo": "Sem internet", "descricao": "Cabo solto",
                                       "solicitante": "Ana", "prioridade": "alta"})
    assert "Sem internet" in cliente.get("/").text
    cliente.post("/ui/chamados/1/atender", data={"tecnico": "Harry"})
    cliente.post("/ui/chamados/1/fechar", data={"solucao": "Cabo trocado"})
    assert cliente.get("/chamados/1").json()["status"] == "fechado"


def test_formulario_incompleto_mostra_erro(cliente):
    resposta = cliente.post("/ui/chamados", data={"titulo": "x"})
    assert "Preencha" in resposta.text


def test_texto_e_escapado(cliente):
    cliente.post("/ui/chamados", data={"titulo": "<b>teste</b>", "descricao": "abc",
                                       "solicitante": "Ana"})
    assert "&lt;b&gt;teste&lt;/b&gt;" in cliente.get("/").text
