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
    assert "data-chamado='1'" in abrir(cliente).text and len(cliente.get("/chamados").json()) == 1  # de novo: mostra o mesmo


def fila(cliente):
    return cliente.get("/").text.split("<h2>Fila de problemas</h2>")[1].split("<h2>Abertos</h2>")[0]


def test_ao_abrir_a_maquina_sai_da_fila(cliente, tmp_path):
    gravar(tmp_path, PC)
    assert "PC-RH-01" in fila(cliente) and ">Abrir chamado</button>" in cliente.get("/tela/maquinas").text
    abrir(cliente)
    assert "PC-RH-01" not in fila(cliente) and "PC-RH-01" in cliente.get("/").text
    tela = cliente.get("/tela/maquinas").text
    assert "href='/?chamado=1'>Ver chamado 1" in tela and ">Abrir chamado</button>" not in tela


def test_chamado_de_outro_assunto_tambem_tira_da_fila(cliente, tmp_path):
    gravar(tmp_path, PC)
    cliente.get("/")
    cliente.post("/ui/chamados", data={"titulo": "Mouse quebrado", "descricao": "abc", "solicitante": "Ana", "maquina": "pc-abc123"})
    assert "PC-RH-01" not in fila(cliente) and "3 problemas novos nesta máquina" in cliente.get("/").text
    cliente.post("/ui/chamados/1/incluir")
    c = cliente.get("/chamados/1").json()
    assert c["prioridade"] == "alta" and c["problemas"] == ["disco", "memoria", "drivers_problema"] and "Disco com 96%" in c["descricao"]
    cliente.post("/ui/chamados/1/atender", data={"tecnico": "Harry"})
    assert "Chamado 1 fechado" in cliente.post("/ui/chamados/1/fechar", data={"solucao": "Tudo feito"}).text
    assert "Mouse quebrado" in cliente.get("/tela/fechados").text and "Mouse quebrado" not in cliente.get("/").text


def test_problema_novo_entra_no_mesmo_chamado(cliente, tmp_path):
    gravar(tmp_path, dict(PC, alertas=["Memória de 4 GB"]), momento=1000)
    abrir(cliente)
    gravar(tmp_path, dict(PC, alertas=["Memória de 4 GB", "Disco com 91,5% de uso"]), momento=2000)
    abrir(cliente)
    assert "1 problema novo nesta máquina" in cliente.get("/").text
    cliente.post("/ui/chamados/1/incluir")
    assert cliente.get("/chamados/1").json()["problemas"] == ["memoria", "disco"] and len(cliente.get("/chamados").json()) == 1
    assert "problema novo" not in cliente.get("/").text


def test_fechado_so_volta_depois_de_nova_leitura(cliente, tmp_path):
    antes = (datetime.now() - timedelta(hours=1)).isoformat(timespec="seconds")
    gravar(tmp_path, dict(PC, atualizado=antes), momento=1000)
    abrir(cliente)
    cliente.post("/chamados/1/fechar", json={"solucao": "Limpeza"})
    assert "já foram resolvidos" in abrir(cliente).text and "PC-RH-01" not in fila(cliente)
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
    assert "Este computador, Maria" in fila(cliente) and "Este computador: " in cliente.get("/?abrir=1").text
    cliente.post("/ui/chamados", data={"solicitante": "Ana", "descricao": "Está lento", "maquina": "pc-abc123", "problemas": ["memoria", "inventado"]})
    c = cliente.get("/chamados/1").json()
    assert "pouca memória (4 GB)" in c["titulo"] and c["descricao"].startswith("Está lento\n") and c["problemas"] == ["memoria"]
    assert "2 problemas novos nesta máquina" in cliente.get("/").text


def test_maquina_baixada_sai_da_lista_mas_fica_no_chamado(cliente, tmp_path):
    gravar(tmp_path, PC, momento=1000)
    abrir(cliente)
    gravar(tmp_path, dict(PC, identidade="pc-outra", nome="PC-02"), momento=2000)
    assert "PC-RH-01" not in cliente.get("/tela/maquinas").text
    assert "PC-RH-01 (Dell OptiPlex 3080)" in cliente.get("/?chamado=1").text


def test_arquivo_estragado_nao_apaga_nada(cliente, tmp_path):
    gravar(tmp_path, PC, momento=1000)
    assert "PC-RH-01" in cliente.get("/tela/maquinas").text
    (tmp_path / "inventario/para-chamados.json").write_text("{", encoding="utf-8")
    assert "PC-RH-01" in cliente.get("/tela/maquinas").text


def test_texto_da_maquina_nao_vira_codigo(cliente, tmp_path):
    gravar(tmp_path, dict(PC, alertas=["</script><img src=x>"]))
    assert "<img src=x>" not in cliente.get("/").text + cliente.get("/?abrir=1").text + cliente.get("/tela/maquinas").text


def test_titulo_nunca_passa_do_limite():
    m = dict(PC, nome="N" * 120)
    titulo, _, _ = problemas.montar_chamado(m, problemas.da_maquina(m))
    assert len(titulo) <= 120


def test_outro_site_nao_consegue_mandar(cliente):
    assert cliente.post("/programa/config", json={"cor": "verde"}, headers={"Origin": "http://site.com"}).status_code == 403
    assert cliente.get("/", headers={"Host": "site.com"}).status_code == 403
    assert config.carregar()["cor"] == "padrao"
    assert cliente.post("/programa/config", json={"cor": "verde"}, headers={"Origin": "http://127.0.0.1:8000"}).json()["cor"] == "verde"
    assert 'data-cor="verde"' in cliente.get("/").text


def test_ajustes_e_instalacao(cliente):
    from app.interface import pagina_instalacao
    assert "Escolher o chamados.db" in cliente.get("/tela/ajustes").text
    assert "Instalar no computador" in pagina_instalacao(False) and cliente.get("/programa/identidade").json()["programa"] == "sistema-de-chamados"
    assert cliente.post("/programa/inicio", json={"quando": "fundo"}).status_code == 500


def novo(cliente, titulo, prioridade, **mais):
    return cliente.post("/chamados", json={"titulo": titulo, "descricao": "abc", "solicitante": "José, Estoque", "prioridade": prioridade, **mais}).json()["id"]


def em_destaque(cliente, endereco="/"):
    return cliente.get(endereco).text.split("data-chamado='")[1].split("'")[0]


def test_o_mais_urgente_fica_em_destaque(cliente):
    assert "Nenhum chamado aberto" in cliente.get("/").text
    novo(cliente, "Mouse", "baixa"), novo(cliente, "Monitor", "media"), novo(cliente, "Outro monitor", "media")
    assert em_destaque(cliente) == "2"  # mesma prioridade: quem espera há mais tempo
    novo(cliente, "Servidor parado", "alta")
    assert em_destaque(cliente) == "4" and em_destaque(cliente, "/?chamado=1") == "1"
    assert "Voltar ao mais urgente" in cliente.get("/?chamado=1").text and "Voltar ao mais urgente" not in cliente.get("/").text
    assert "O que foi feito" not in cliente.get("/").text and "O que foi feito" in cliente.get("/?chamado=4&acao=fechar").text


def test_nome_de_quem_atende_e_pedido_uma_vez(cliente):
    novo(cliente, "Mouse", "baixa"), novo(cliente, "Monitor", "media")
    assert "Quem vai atender" in cliente.post("/ui/chamados/1/atender").text and cliente.get("/chamados/1").json()["status"] == "aberto"
    assert "Harry está atendendo" in cliente.post("/ui/chamados/1/atender", data={"tecnico": " Harry "}).text
    assert "Quem vai atender" not in cliente.get("/").text and "value='Harry'" in cliente.get("/tela/ajustes").text
    cliente.post("/ui/chamados/2/atender")
    assert cliente.get("/chamados/2").json()["tecnico"] == "Harry"


def test_busca_em_tudo(cliente, tmp_path):
    gravar(tmp_path, PC)
    novo(cliente, "Impressora não imprime", "media"), novo(cliente, "Sem internet", "alta", maquina=None)
    cliente.post("/chamados/2/fechar", json={"solucao": "Cabo trocado"})

    def achar(termo):
        tela = cliente.get("/tela/busca", params={"q": termo}).text
        return [t for t in ("Impressora não imprime", "Sem internet", "PC-RH-01") if t in tela]
    assert achar("NAO imprime") == ["Impressora não imprime"] and achar("cabo") == ["Sem internet"] and achar("optiplex") == ["PC-RH-01"]
    assert achar("jose") == ["Impressora não imprime", "Sem internet"] and achar("nada disso") == [] and achar("") == []
    assert "&lt;i&gt;" in cliente.get("/tela/busca", params={"q": "<i>"}).text and "“<i>”" not in cliente.get("/tela/busca", params={"q": "<i>"}).text


def test_descricao_com_problemas_vira_lista(cliente, tmp_path):
    from app.interface import _o_que_fazer
    gravar(tmp_path, PC)
    cliente.get("/")
    cliente.post("/ui/chamados", data={"solicitante": "Ana", "descricao": "Está lento", "maquina": "pc-abc123", "problemas": ["disco", "memoria"]})
    escrito, lista = _o_que_fazer(cliente.get("/chamados/1").json()["descricao"])
    assert escrito == "Está lento" and [p for p, _ in lista] == ["Disco com 96% de uso", "Memória de 4 GB"]
    assert _o_que_fazer("Só um texto\n\n\n\ncom linhas") == ("Só um texto\n\n\n\ncom linhas", [])


def test_letra_vai_junto_com_o_programa(cliente):
    resposta = cliente.get("/programa/fonte.woff2")
    assert resposta.content[:4] == b"wOF2" and "/programa/fonte.woff2" in cliente.get("/").text


def test_trazer_chamados_de_outra_pasta(cliente, tmp_path):
    velho = banco.conectar(str(tmp_path / "velho.db"))
    banco.criar(velho, "Mouse quebrado", "abc", "Ana", "alta")
    velho.close()
    assert cliente.post("/programa/trazer-banco", content=b"isto nao e um banco").status_code == 400
    assert cliente.post("/programa/trazer-banco", content=(tmp_path / "velho.db").read_bytes()).json() == {"chamados": 1}
    assert "Mouse quebrado" in cliente.get("/").text and "Escolher o chamados.db" not in cliente.get("/tela/ajustes").text
    assert cliente.post("/programa/trazer-banco", content=(tmp_path / "velho.db").read_bytes()).status_code == 409
