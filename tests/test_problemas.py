import json
import os
import socket
from datetime import datetime, timedelta

from app import banco, problemas
from app.programa import config
from tests.test_api import cliente  # noqa: F401  (reaproveita o banco temporário)

HOJE = datetime.now().isoformat(timespec="seconds")
PC = {"identidade": "pc-abc123", "nome": "PC-RH-01", "tipo": "Desktop", "fabricante": "Dell", "modelo": "OptiPlex 3080", "responsavel": "Maria",
      "alertas": ["Disco com 96% de uso", "Memória de 4 GB", "Drivers com problema: 1. Controlador PCI (sem driver)"], "atualizado": HOJE, "automatica": True}


def gravar(tmp_path, *maquinas, momento=None):
    pasta = tmp_path / "inventario"
    pasta.mkdir(exist_ok=True)
    arquivo = pasta / "para-chamados.json"
    arquivo.write_text(json.dumps({"maquinas": maquinas}), encoding="utf-8")
    if momento:
        os.utime(arquivo, (momento, momento))


def abrir(cliente, maquina="pc-abc123"):
    return cliente.post("/ui/maquinas/abrir", data={"maquina": maquina})


def test_um_clique_registra_os_problemas(cliente, tmp_path):
    gravar(tmp_path, PC)
    assert "PC-RH-01" in cliente.get("/tela/maquinas").text
    abrir(cliente)
    c = cliente.get("/chamados/1").json()
    assert c["titulo"] == "PC-RH-01: disco cheio (96%) e mais 2 problemas" and c["prioridade"] == "alta" and c["solicitante"] == "Maria"
    assert "Memória de 4 GB" in c["descricao"] and "Controlador PCI" in c["descricao"] and c["maquina"] == "pc-abc123"
    assert "já estão em chamados" in abrir(cliente).text and len(cliente.get("/chamados").json()) == 1


def test_so_o_problema_novo_vira_outro_chamado(cliente, tmp_path):
    gravar(tmp_path, dict(PC, alertas=["Memória de 4 GB"]), momento=1000)
    abrir(cliente)
    gravar(tmp_path, dict(PC, alertas=["Memória de 4 GB", "Disco com 91,5% de uso"]), momento=2000)
    abrir(cliente)
    segundo = cliente.get("/chamados/2").json()
    assert segundo["titulo"] == "PC-RH-01: disco cheio (91,5%)" and segundo["prioridade"] == "media" and segundo["problemas"] == ["disco"]


def test_fechado_so_volta_depois_de_nova_leitura(cliente, tmp_path):
    antes = (datetime.now() - timedelta(hours=1)).isoformat(timespec="seconds")
    gravar(tmp_path, dict(PC, atualizado=antes), momento=1000)
    abrir(cliente)
    cliente.post("/chamados/1/fechar", json={"solucao": "Limpeza"})
    assert "já estão em chamados" in abrir(cliente).text
    depois = (datetime.now() + timedelta(minutes=1)).isoformat(timespec="seconds")
    gravar(tmp_path, dict(PC, atualizado=depois), momento=2000)
    abrir(cliente)
    assert len(cliente.get("/chamados").json()) == 2


def test_sem_contato_usa_os_dias_escolhidos(cliente, tmp_path):
    velho = (datetime.now() - timedelta(days=20)).isoformat(timespec="seconds")
    gravar(tmp_path, dict(PC, alertas=[], atualizado=velho), dict(PC, identidade="cel-1", nome="Celular", alertas=[], atualizado=velho, automatica=False))
    assert "Sem contato há" not in cliente.get("/tela/maquinas").text
    cliente.post("/programa/config", json={"dias_sem_contato": "15"})
    assert cliente.get("/tela/maquinas").text.count("Sem contato há 20 dias") == 1
    abrir(cliente)
    assert cliente.get("/chamados/1").json()["titulo"] == "PC-RH-01: sem contato há 20 dias"


def test_formulario_com_problemas_marcados(cliente, tmp_path):
    gravar(tmp_path, dict(PC, nome=socket.gethostname()))
    tela = cliente.get("/").text
    assert "Este computador tem 3 problemas sem chamado" in tela and "Este computador: " in tela
    cliente.post("/ui/chamados", data={"solicitante": "Ana", "descricao": "Está lento", "maquina": "pc-abc123", "problemas": ["memoria", "inventado"]})
    c = cliente.get("/chamados/1").json()
    assert "pouca memória (4 GB)" in c["titulo"] and c["descricao"].startswith("Está lento\n") and c["problemas"] == ["memoria"]
    assert "Este computador tem 2 problemas sem chamado" in cliente.get("/").text


def test_maquina_baixada_sai_da_lista_mas_fica_no_chamado(cliente, tmp_path):
    gravar(tmp_path, PC, momento=1000)
    abrir(cliente)
    gravar(tmp_path, dict(PC, identidade="pc-outra", nome="PC-02"), momento=2000)
    assert "PC-RH-01" not in cliente.get("/tela/maquinas").text
    assert "PC-RH-01 (Dell OptiPlex 3080)" in cliente.get("/").text


def test_arquivo_estragado_nao_apaga_nada(cliente, tmp_path):
    gravar(tmp_path, PC, momento=1000)
    assert "PC-RH-01" in cliente.get("/tela/maquinas").text
    (tmp_path / "inventario/para-chamados.json").write_text("{", encoding="utf-8")
    assert "PC-RH-01" in cliente.get("/tela/maquinas").text


def test_texto_da_maquina_nao_vira_codigo(cliente, tmp_path):
    gravar(tmp_path, dict(PC, alertas=["</script><img src=x>"]))
    assert "<img src=x>" not in cliente.get("/").text + cliente.get("/tela/maquinas").text


def test_titulo_nunca_passa_do_limite():
    m = dict(PC, nome="N" * 120)
    titulo, _, _ = problemas.montar_chamado(m, problemas.da_maquina(m))
    assert len(titulo) <= 120


def test_outro_site_nao_consegue_mandar(cliente):
    assert cliente.post("/programa/config", json={"cor": "azul"}, headers={"Origin": "http://site.com"}).status_code == 403
    assert cliente.get("/", headers={"Host": "site.com"}).status_code == 403
    assert config.carregar()["cor"] == "padrao"
    assert cliente.post("/programa/config", json={"cor": "azul"}, headers={"Origin": "http://127.0.0.1:8000"}).json()["cor"] == "azul"
    assert 'data-cor="azul"' in cliente.get("/").text


def test_ajustes_e_instalacao(cliente):
    from app.interface import pagina_instalacao
    assert "Escolher o chamados.db" in cliente.get("/tela/ajustes").text
    assert "Instalar no computador" in pagina_instalacao(False) and cliente.get("/programa/identidade").json()["programa"] == "sistema-de-chamados"
    assert cliente.post("/programa/inicio", json={"quando": "fundo"}).status_code == 500


def test_trazer_chamados_de_outra_pasta(cliente, tmp_path):
    velho = banco.conectar(str(tmp_path / "velho.db"))
    banco.criar(velho, "Mouse quebrado", "abc", "Ana", "alta")
    velho.close()
    assert cliente.post("/programa/trazer-banco", content=b"isto nao e um banco").status_code == 400
    assert cliente.post("/programa/trazer-banco", content=(tmp_path / "velho.db").read_bytes()).json() == {"chamados": 1}
    assert "Mouse quebrado" in cliente.get("/").text and "Escolher o chamados.db" not in cliente.get("/tela/ajustes").text
    assert cliente.post("/programa/trazer-banco", content=(tmp_path / "velho.db").read_bytes()).status_code == 409
