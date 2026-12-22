import sqlite3

from app import banco
from tests.test_api import abrir, cliente  # noqa: F401  (reaproveita o banco temporário)

PC = {"identidade": "pc-abc123", "nome": "PC-RH-01", "tipo": "Desktop", "fabricante": "Dell", "modelo": "OptiPlex 3080",
      "serie": "7XK2P93", "alertas": ["Disco C: com 94% de uso"]}


def enviar(cliente, *maquinas):
    return cliente.put("/maquinas", json={"maquinas": list(maquinas)})


def test_enviar_de_novo_atualiza_sem_duplicar(cliente):
    assert enviar(cliente, PC).json() == {"recebidas": 1, "total": 1}
    assert enviar(cliente, dict(PC, nome="PC-RH-NOVO", alertas=[]), dict(PC, identidade="pc-outra")).json()["total"] == 2
    lista = {m["identidade"]: m for m in cliente.get("/maquinas").json()}
    assert lista["pc-abc123"]["nome"] == "PC-RH-NOVO" and lista["pc-abc123"]["alertas"] == []


def test_maquina_sem_modelo_e_recusada(cliente):
    assert enviar(cliente, {"identidade": "pc-1"}).status_code == 422


def test_chamado_ligado_a_uma_maquina(cliente):
    enviar(cliente, PC)
    dados = {"titulo": "Disco cheio", "descricao": "Sem espaço", "solicitante": "Ana", "maquina": "pc-abc123"}
    assert cliente.post("/chamados", json=dados).json()["maquina"] == "pc-abc123"
    assert cliente.post("/chamados", json=dict(dados, maquina="nao-existe")).status_code == 404
    assert cliente.get("/maquinas").json()[0]["chamados_pendentes"] == 1
    assert "7XK2P93" in cliente.get("/?chamado=1").text
    cliente.post("/chamados/1/fechar", json={"solucao": "Limpeza feita"})
    assert cliente.get("/maquinas").json()[0]["chamados_pendentes"] == 0


def test_telas(cliente):
    assert "Nenhuma máquina ainda" in cliente.get("/tela/maquinas").text
    assert "Máquina (opcional)" not in cliente.get("/?abrir=1").text
    enviar(cliente, dict(PC, nome="<i>x</i>", alertas=[]))
    tela = cliente.get("/tela/maquinas").text
    assert "&lt;i&gt;x&lt;/i&gt;" in tela and "<i>x</i>" not in tela and "/?maquina=pc-abc123" in tela
    assert "value='pc-abc123' selected" in cliente.get("/?maquina=pc-abc123").text
    cliente.post("/ui/chamados", data={"titulo": "Lento", "descricao": "Muito lento", "solicitante": "Ana", "maquina": "pc-abc123"})
    assert cliente.get("/chamados/1").json()["maquina"] == "pc-abc123"


def test_banco_da_versao_anterior_nao_perde_chamados(tmp_path):
    caminho = str(tmp_path / "antigo.db")
    antigo = sqlite3.connect(caminho)
    antigo.execute("CREATE TABLE chamados (id INTEGER PRIMARY KEY AUTOINCREMENT, titulo TEXT NOT NULL, descricao TEXT NOT NULL, "
                   "solicitante TEXT NOT NULL, prioridade TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'aberto', tecnico TEXT, "
                   "solucao TEXT, aberto_em TEXT NOT NULL, atendido_em TEXT, fechado_em TEXT)")
    antigo.execute("INSERT INTO chamados (titulo, descricao, solicitante, prioridade, aberto_em) VALUES ('Velho', 'abc', 'Ana', 'alta', '2026-01-01T10:00:00')")
    antigo.commit()
    antigo.close()
    con = banco.conectar(caminho)
    assert [(c["titulo"], c["maquina"]) for c in banco.listar(con)] == [("Velho", None)]
    con.close()
    assert len(banco.listar(banco.conectar(caminho))) == 1
