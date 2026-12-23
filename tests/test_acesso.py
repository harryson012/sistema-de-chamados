"""Login, contas, acesso pela rede, tarefas que se repetem, categorias e nota de quem pediu."""

import json
import sqlite3
from datetime import date, datetime, timedelta
from urllib.parse import unquote_plus

import pytest
from fastapi.testclient import TestClient

from app import banco, categorias, contas, copias, correio, pedidos, tarefas
from app.main import app, conexao
from app.programa import config
from app.programa.servidor import Programa, programa
from tests.smtp_falso import Servidor as Correio
from tests.test_andamento import con, pedir  # noqa: F401
from tests.test_api import abrir, cliente  # noqa: F401

BASE = "http://127.0.0.1:8000"
SENHA = "segredo-123"


@pytest.fixture
def limpo(tmp_path):
    """Sistema recém-instalado, sem conta. Devolve uma função que abre um navegador novo."""
    c = banco.conectar(str(tmp_path / "novo.db"))
    app.dependency_overrides[conexao] = lambda: c
    contas.tentativas.erros.clear()

    def navegador(ip="127.0.0.1", base=BASE):
        n = TestClient(app, base_url=base, client=(ip, 5000), follow_redirects=False)
        n.headers["accept"] = "text/html"
        n.con = c
        return n
    yield navegador
    app.dependency_overrides.clear()
    c.close()


def primeira(n, **mudancas):
    return n.post("/criar-conta", data={"nome": "Harry", "usuario": "Harry", "email": "Harry@Empresa.com.br", "senha": SENHA, "repetir": SENHA, **mudancas})


def test_nada_abre_sem_entrar(limpo):
    n = limpo()
    for caminho in ("/", "/tela/fechados", "/tela/maquinas", "/tela/ajustes", "/tela/tarefas", "/tela/relatorio.xlsx", "/chamados", "/maquinas", "/relatorio", "/docs", "/openapi.json", "/ui/anexos/1"):
        assert n.get(caminho).status_code == 303, caminho
        assert n.get(caminho, headers={"accept": "application/json"}).status_code == 401, caminho
    for caminho in ("/ui/chamados", "/ui/contas", "/ui/tarefas", "/chamados", "/programa/config", "/programa/rede", "/programa/trazer-banco", "/programa/copiar", "/ui/conta/senha"):
        assert n.post(caminho).status_code == 401, caminho
    assert n.get("/programa/identidade").status_code == 200
    assert n.put("/maquinas", json={"maquinas": []}).status_code == 200  # o inventário deste computador não tem conta


def test_primeira_conta_e_so_uma(limpo):
    n = limpo()
    assert "administrador" in n.get("/entrar").text
    assert "diferentes" in primeira(n, repetir="outra").text
    for ruim in ("curta", "12345678", "harry"):
        assert primeira(n, senha=ruim, repetir=ruim).status_code == 400
    assert "e-mail" in primeira(n, email="harry").text
    r = primeira(n)
    assert r.status_code == 303
    assert "HttpOnly" in r.headers["set-cookie"] and "samesite=lax" in r.headers["set-cookie"].lower()
    assert n.get("/").status_code == 200
    assert primeira(limpo(), usuario="invasor").status_code == 403
    guardado = dict(n.con.execute("SELECT * FROM contas").fetchone())
    assert SENHA not in json.dumps(guardado) and n.cookies[contas.COOKIE] not in json.dumps([tuple(l) for l in n.con.execute("SELECT * FROM sessoes")])


def test_entrar_sair_e_errar(limpo):
    primeira(limpo())
    n = limpo()
    errado = n.post("/entrar", data={"usuario": "harry", "senha": "errada-123"})
    ninguem = n.post("/entrar", data={"usuario": "ninguem", "senha": "errada-123"})
    assert errado.status_code == ninguem.status_code == 401 and "Usuário ou senha errados" in errado.text and "Usuário ou senha errados" in ninguem.text
    r = n.post("/entrar", data={"usuario": " HARRY ", "senha": SENHA, "ir": "/tela/fechados"})
    assert r.headers["location"] == "/tela/fechados" and n.get("/").status_code == 200
    velho = n.cookies[contas.COOKIE]
    n.post("/ui/conta/sair")
    n.cookies.set(contas.COOKIE, velho)
    assert n.get("/").status_code == 303  # a sessão acabou de verdade, não só o cookie
    for fora in ("https://mau.com", "//mau.com", "/\\mau.com"):
        assert limpo().post("/entrar", data={"usuario": "harry", "senha": SENHA, "ir": fora}).headers["location"] == "/"


def test_muitas_tentativas_fazem_esperar(limpo):
    primeira(limpo())
    n = limpo()
    for _ in range(5):
        n.post("/entrar", data={"usuario": "harry", "senha": "errada-123"})
    r = n.post("/entrar", data={"usuario": "harry", "senha": SENHA})
    assert r.status_code == 429 and "Espere" in r.text


def test_codigo_por_email(limpo):
    caixa, chefe = Correio(), limpo()
    primeira(chefe)
    n = limpo()
    assert "ainda não foi configurado" in n.post("/recuperar", data={"usuario": "harry"}).text
    caixa.aceita = False
    assert "recusou" in unquote_plus(chefe.post("/ui/correio", data=caixa.dados()).headers["location"]) and not correio.configurado()
    caixa.aceita = True
    chefe.post("/ui/correio", data=caixa.dados())
    assert caixa.caixa[-1][0] == ["harry@empresa.com.br"] and "senha-do-email" not in (config.pasta_dados() / correio.ARQUIVO).read_text() and "senha-do-email" not in chefe.get("/tela/ajustes").text
    ninguem, dele = (n.post("/recuperar", data={"usuario": u}) for u in ("ninguem", "harry@empresa.com.br"))
    assert ninguem.status_code == dele.status_code == 200 and ninguem.text.replace("ninguem", "x") == dele.text.replace("harry@empresa.com.br", "x")  # não conta se a conta existe
    assert len(caixa.caixa) == 2
    n.post("/recuperar", data={"usuario": "harry"})
    assert len(caixa.caixa) == 2  # um por minuto
    codigo = caixa.codigo()
    assert codigo not in json.dumps([tuple(l) for l in n.con.execute("SELECT * FROM codigos")])
    errado = f"{(int(codigo) + 1) % 10 ** 6:06d}"
    assert n.post("/redefinir", data={"usuario": "harry", "codigo": errado, "senha": "nova-senha-9"}).status_code == 401
    r = n.post("/redefinir", data={"usuario": "harry", "codigo": codigo, "senha": "nova-senha-9"})
    assert r.status_code == 303 and n.get("/").status_code == 200 and chefe.get("/").status_code == 303
    assert limpo().post("/redefinir", data={"usuario": "harry", "codigo": codigo, "senha": "outra-senha-9"}).status_code == 401  # vale uma vez
    n.con.execute("DELETE FROM codigos")
    assert "use o código" in unquote_plus(n.post("/ui/conta/senha", data={"atual": "nova-senha-9", "nova": "outra-senha-9"}).headers["location"])
    n.post("/ui/conta/codigo")
    assert "/ui/conta/redefinir" in n.get("/tela/ajustes?codigo=1").text
    n.post("/ui/conta/redefinir", data={"codigo": caixa.codigo(), "nova": "outra-senha-9"})
    assert n.get("/").status_code == 200 and contas.conferir_acesso(n.con, "harry", "outra-senha-9")


def test_codigo_vence_e_aguenta_poucos_erros(limpo):
    c = limpo().con
    conta = contas.criar(c, "Harry", "harry", SENHA, contas.ADMIN, "harry@empresa.com.br")
    for mudanca in ("vence_em = '2020-01-01'", "erros = 5"):
        codigo = contas.preparar_codigo(c, conta["id"])
        c.execute(f"UPDATE codigos SET {mudanca}")
        with pytest.raises(ValueError, match="errado ou vencido"):
            contas.usar_codigo(c, "harry", codigo, "nova-senha-9")
        c.execute("DELETE FROM codigos")
    for _ in range(contas.ENVIOS_POR_HORA):
        contas.preparar_codigo(c, conta["id"])
        c.execute("UPDATE codigos SET envios = REPLACE(envios, ?, ?)", (datetime.now().isoformat()[:16], (datetime.now() - timedelta(minutes=2)).isoformat()[:16]))
    with pytest.raises(contas.MuitosCodigos):
        contas.preparar_codigo(c, conta["id"])


def test_banco_da_2_2_ganha_o_email_e_o_codigo_anotado_ainda_serve(tmp_path):
    velho = sqlite3.connect(tmp_path / "velho.db")
    velho.execute("CREATE TABLE contas (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL, usuario TEXT NOT NULL UNIQUE, senha TEXT NOT NULL, recuperacao TEXT NOT NULL DEFAULT '', papel TEXT NOT NULL, ativa INTEGER NOT NULL DEFAULT 1, criado_em TEXT NOT NULL)")
    velho.execute("INSERT INTO contas (nome, usuario, senha, recuperacao, papel, criado_em) VALUES ('Harry', 'harry', ?, ?, 'admin', '2026-12-22')", (contas.proteger(SENHA), contas.proteger("ABCDEFGHJKMNPQRSTUVW")))
    velho.commit()
    velho.close()
    c = banco.conectar(str(tmp_path / "velho.db"))
    assert contas.conferir_acesso(c, "harry", SENHA)["email"] == ""
    contas.usar_codigo(c, "harry", "abcde-fghjk-mnpqr-stuvw", "nova-senha-9")
    with pytest.raises(ValueError):
        contas.usar_codigo(c, "harry", "abcde-fghjk-mnpqr-stuvw", "outra-senha-9")
    c.close()


def test_excluir_conta(limpo):
    chefe = limpo()
    primeira(chefe)
    chefe.post("/ui/contas", data={"nome": "Bia", "usuario": "bia", "email": "bia@empresa.com.br", "senha": "senha-da-bia", "papel": "tecnico"})
    bia = limpo()
    bia.post("/entrar", data={"usuario": "bia@empresa.com.br", "senha": "senha-da-bia"})
    bia.post("/ui/chamados", data={"titulo": "Sem rede", "descricao": "abc", "solicitante": "Ana"})
    bia.post("/ui/chamados/1/atender")
    assert bia.get("/tela/contas/1/excluir").status_code == bia.post("/ui/contas/1/excluir").status_code == bia.post("/ui/correio").status_code == 403
    assert "Excluir a conta de Bia?" in chefe.get("/tela/contas/2/excluir").text
    chefe.post("/ui/contas/1/excluir")
    assert contas.buscar(chefe.con, 1)
    chefe.post("/ui/contas/2/excluir")
    assert not contas.buscar(chefe.con, 2) and bia.get("/").status_code == 303 and banco.buscar(chefe.con, 1)["tecnico"] == "Bia"


def test_tecnico_atende_mas_nao_administra(limpo):
    chefe = limpo()
    primeira(chefe)
    assert "erro=" in chefe.post("/ui/contas", data={"nome": "Bia", "usuario": "bia", "senha": "senha-da-bia"}).headers["location"]  # sem e-mail
    chefe.post("/ui/contas", data={"nome": "Bia", "usuario": "bia", "email": "bia@empresa.com.br", "senha": "senha-da-bia", "papel": "tecnico"})
    bia = limpo()
    bia.post("/entrar", data={"usuario": "bia", "senha": "senha-da-bia"})
    tela = bia.get("/tela/ajustes").text
    assert "Minha conta" in tela and "Contas da equipe" not in tela and "Cópia de segurança" not in tela
    for caminho in ("/ui/contas", "/ui/contas/1/mudar", "/ui/contas/1/senha", "/ui/tarefas", "/programa/rede", "/programa/copiar", "/programa/trazer-banco", "/programa/inicio"):
        assert bia.post(caminho, data={}).status_code == 403, caminho
    assert bia.get("/tela/tarefas").status_code == 403
    bia.post("/programa/config", json={"prazo_alta": "99", "cor": "verde"})
    assert config.carregar()["prazo_alta"] == "4" and config.carregar()["cor"] == "verde"
    bia.post("/ui/chamados", data={"titulo": "Sem rede", "descricao": "abc", "solicitante": "Ana"})
    bia.post("/ui/chamados/1/atender")
    chefe.post("/ui/chamados/1/atender")  # chegou depois
    assert banco.buscar(chefe.con, 1)["tecnico"] == "Bia"
    chefe.post("/ui/chamados/1/corrigir", data={"titulo": "Sem rede", "descricao": "abc", "solicitante": "Ana", "prioridade": "alta", "tecnico": "Harry"})
    assert banco.buscar(chefe.con, 1)["tecnico"] == "Harry"
    chefe.post("/ui/contas/2/mudar", data={"ativa": "nao"})
    assert bia.get("/").status_code == 303 and bia.post("/entrar", data={"usuario": "bia", "senha": "senha-da-bia"}).status_code == 401
    with pytest.raises(ValueError):
        contas.mudar(chefe.con, 1, papel="tecnico")  # sempre sobra um administrador


def test_trocar_a_propria_senha(limpo):
    a, b = limpo(), limpo()
    primeira(a)
    b.post("/entrar", data={"usuario": "harry", "senha": SENHA})
    assert "atual+est%C3%A1+errada" in a.post("/ui/conta/senha", data={"atual": "errada-123", "nova": "nova-senha-9"}).headers["location"]
    a.post("/ui/conta/senha", data={"atual": SENHA, "nova": "nova-senha-9"})
    assert a.get("/").status_code == 200 and b.get("/").status_code == 303


def test_acesso_pela_rede(limpo, monkeypatch):
    fora = "https://192.168.0.10:8443"
    assert limpo("192.168.0.20", fora).get("/entrar").status_code == 403  # desligado, ninguém de fora entra
    config.salvar(rede="sim")
    aberto = limpo("192.168.0.20", "http://192.168.0.10:8000")
    assert aberto.get("/entrar").status_code == 403  # sem a porta segura, nada passa aberto
    monkeypatch.setattr(programa, "porta_segura", 8443)
    assert aberto.get("/tela/busca?q=a b").headers["location"] == "https://192.168.0.10:8443/tela/busca?q=a%20b"
    assert aberto.post("/entrar", data={"usuario": "harry", "senha": SENHA}).status_code == 403
    n = limpo("192.168.0.20", fora)
    assert n.get("/entrar").status_code == 403 and primeira(n).status_code == 403  # a primeira conta só nasce aqui
    primeira(limpo())
    assert n.get("/entrar").status_code == 200
    assert n.put("/maquinas", json={"maquinas": []}).status_code == 401 and n.post("/programa/sair").status_code == 403
    assert "secure" in n.post("/entrar", data={"usuario": "harry", "senha": SENHA}).headers["set-cookie"].lower()
    assert n.get("/").status_code == 200 and n.post("/programa/config", json={"cor": "rosa"}).status_code == 403
    tela = n.get("/tela/ajustes").text
    assert "Contas da equipe" in tela and "Outros técnicos na rede" not in tela and "Cópia de segurança" not in tela
    assert limpo("192.168.0.20", "http://site-mau.com").get("/entrar").status_code == 403
    assert n.post("/ui/chamados", data={}, headers={"origin": "http://site-mau.com"}).status_code == 403


def test_api_com_usuario_e_senha(limpo):
    primeira(limpo())
    n = limpo()
    assert n.get("/chamados", auth=("harry", SENHA)).json() == []
    assert n.get("/chamados", auth=("harry", "errada-123"), headers={"accept": "*/*"}).status_code == 401


def test_copia_nao_leva_contas_e_trazer_mantem_as_daqui(limpo, tmp_path, monkeypatch):
    n = limpo()
    primeira(n)
    origem = tmp_path / "outro.db"
    outro = banco.conectar(str(origem))
    contas.criar(outro, "Alheio", "alheio", SENHA, contas.ADMIN)
    banco.criar(outro, "Mouse", "quebrou", "Ana", "alta")
    copias.copiar(str(origem))
    copia = sqlite3.connect(copias.existentes()[0])
    assert all(copia.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] == 0 for t in contas.TABELAS) and copia.execute("SELECT COUNT(*) FROM chamados").fetchone()[0] == 1
    copia.close()
    outro.close()
    assert n.post("/programa/trazer-banco", content=origem.read_bytes()).json()["chamados"] == 1
    assert n.get("/").status_code == 200 and [c["usuario"] for c in contas.listar(n.con)] == ["harry"]


def test_categorias(cliente):
    assert categorias.adivinhar("Impressora não imprime") == "Impressora"
    assert categorias.adivinhar("Esqueci minha senha") == "Senha e acesso"
    assert categorias.adivinhar("PC-01: disco cheio", "", ["disco"]) == "Computador"
    assert categorias.adivinhar("Cadeira quebrada") == "Outro"
    abrir(cliente, "Internet caiu")
    assert cliente.get("/chamados/1").json()["categoria"] == "Rede e internet"
    cliente.post("/programa/config", json={"categorias": "Câmeras\nImpressora\n\nImpressora"})
    assert categorias.lista() == ["Câmeras", "Impressora", "Outro"]
    cliente.post("/ui/chamados/1/corrigir", data={"titulo": "Internet caiu", "descricao": "abc", "solicitante": "Ana", "prioridade": "alta", "categoria": "Câmeras"})
    assert cliente.get("/chamados/1").json()["categoria"] == "Câmeras" and "Chamados por categoria" in cliente.get("/tela/fechados").text


def test_tarefa_que_se_repete(cliente, con):
    amanha = date.today() + timedelta(days=1)
    dados = {"titulo": "Limpeza dos PCs", "descricao": "Passar ar", "prioridade": "baixa", "cada": 3, "unidade": "mes", "comeca": amanha.isoformat()}
    assert "Limpeza dos PCs" in cliente.post("/ui/tarefas", data=dados).text and "A cada 3 meses" in cliente.get("/tela/tarefas").text
    assert "não foi criada" in cliente.post("/ui/tarefas", data=dict(dados, comeca="2020-01-01")).text
    assert tarefas.seguinte(date(2027, 1, 31), 1, "mes", 31) == date(2027, 2, 28) and tarefas.seguinte(date(2027, 2, 28), 1, "mes", 31) == date(2027, 3, 31)
    cliente.post(f"/ui/tarefas/{tarefas.listar(con)[0]['id']}/excluir")
    assert tarefas.listar(con) == []
    tarefas.criar(con, "Backup", "", "alta", "", 1, "semana", date.today().isoformat())
    p, avisos = Programa(), []
    p.bandeja.avisar = lambda titulo, texto: avisos.append(titulo)
    p.fim.wait = lambda *_: False
    p.fazer_tarefas()
    p.fazer_tarefas()
    c, = banco.listar(con)
    assert c["titulo"] == "Backup" and c["solicitante"] == "Tarefa programada" and avisos == ["Tarefa de hoje"]
    assert tarefas.abrir_as_de_hoje(con, date.today() + timedelta(days=40)) == []  # o anterior ainda está aberto
    assert date.fromisoformat(tarefas.listar(con)[0]["proxima"]) > date.today() + timedelta(days=40)
    banco.fechar(con, c["id"], "feito")
    assert len(tarefas.abrir_as_de_hoje(con, date.today() + timedelta(days=80))) == 1


def test_nota_de_quem_pediu(con, tmp_path):
    arquivo = pedir(tmp_path)
    c, = pedidos.receber(con)
    avaliacao = arquivo.with_suffix(".avaliacao")

    def avaliar(**dados):
        avaliacao.write_text(json.dumps({"resolvido": True, "nota": 5, "quando": (datetime.now() + timedelta(seconds=1)).isoformat(), **dados}), encoding="utf-8")
    avaliar()
    assert pedidos.avaliacoes(con) == [] and banco.buscar(con, c["id"])["nota"] is None  # ainda não foi fechado
    banco.fechar(con, c["id"], "Papel trocado")
    avaliar(resolvido=False, nota=1, comentario="Parou de novo")
    aviso, = pedidos.avaliacoes(con)
    reaberto = banco.buscar(con, c["id"])
    assert aviso[0] == "Chamado reaberto" and reaberto["status"] == "aberto"
    assert [a["texto"] for a in banco.anotacoes(con, c["id"])][0] == "Parou de novo"
    con.execute("UPDATE chamados SET status = 'fechado', solucao = 'x', fechado_em = ? WHERE id = ?", ((datetime.now() + timedelta(seconds=5)).isoformat(), c["id"]))
    assert pedidos.avaliacoes(con) == []  # a avaliação antiga não reabre outra vez
    avaliar(quando=(datetime.now() + timedelta(seconds=9)).isoformat())
    pedidos.avaliacoes(con)
    assert banco.buscar(con, c["id"])["nota"] == 5 and banco.buscar(con, c["id"])["status"] == "fechado"
    avaliar(nota=99)
    pedidos.avaliacoes(con)
    assert banco.buscar(con, c["id"])["nota"] == 5


def test_conta_chamados_por_maquina(con, tmp_path):
    pedir(tmp_path)
    for _ in range(2):
        banco.criar(con, "Mouse", "quebrou", "Ana", "alta", maquina="pc-1")
    banco.criar(con, "Velho", "x", "Ana", "alta", maquina="pc-1")
    con.execute("UPDATE chamados SET aberto_em = '2020-01-01T10:00:00' WHERE titulo = 'Velho'")
    pedidos.contar_por_maquina(con)
    arquivo, = pedidos.pasta().glob("contagem-*.json")
    assert json.loads(arquivo.read_text(encoding="utf-8")) == {"maquinas": {"pc-1": 2}}


def test_ano_da_tarefa_marca_cada_data():
    from datetime import date

    from app.acesso import _ano_da_tarefa
    tarefa = {"proxima": "2027-01-31", "cada": 1, "unidade": "mes", "dia": 31}
    ano = _ano_da_tarefa(tarefa, date(2026, 12, 23))
    assert ano.count("<i ") == 11 and "28/02/2027" in ano and "31/03/2027" in ano  # fevereiro não tem dia 31
    assert "Repete o ano todo" in _ano_da_tarefa({"proxima": "2026-12-24", "cada": 1, "unidade": "dia", "dia": 24}, date(2026, 12, 23))


def test_porta_pede_login_a_cada_abertura(limpo):
    n = limpo()
    assert "Crie a conta do administrador" in primeira(n, repetir="outra").text
    primeira(n)
    assert n.get("/").status_code == 200
    contas.esquecer_daqui(n.con)  # a janela fechou
    r = n.get("/", follow_redirects=True).text
    assert "Entre na sua conta" in r and "name='lembrar' value='sim'>" in r and "trilho'" not in r
    n.post("/entrar", data={"usuario": "harry", "senha": SENHA, "lembrar": "sim"})
    contas.esquecer_daqui(n.con)
    assert n.get("/").status_code == 200
    config.salvar(rede="sim")
    fora = limpo("192.168.0.20", "https://192.168.0.10:8443")
    fora.post("/entrar", data={"usuario": "harry", "senha": SENHA})
    contas.esquecer_daqui(n.con)  # a janela daqui não derruba quem está em outro computador
    assert fora.get("/").status_code == 200


def test_sessao_da_versao_antiga_nao_vale(tmp_path):
    caminho = str(tmp_path / "antigo.db")
    c = sqlite3.connect(caminho)
    c.executescript("CREATE TABLE sessoes (codigo TEXT PRIMARY KEY, conta INTEGER NOT NULL, vence_em TEXT NOT NULL); INSERT INTO sessoes VALUES ('x', 1, '2099-01-01');")
    c.close()
    c = banco.conectar(caminho)
    assert c.execute("SELECT COUNT(*) FROM sessoes").fetchone()[0] == 0 and contas.abrir_sessao(c, 1)
    c.close()
