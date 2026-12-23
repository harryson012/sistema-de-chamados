import json
from datetime import datetime, timedelta

from app import banco, prazos
from app.programa import config
from app.programa.servidor import Programa
from tests.test_andamento import con  # noqa: F401
from tests.test_api import abrir, cliente  # noqa: F401


def envelhecer(con, chamado_id, horas):
    con.execute("UPDATE chamados SET aberto_em = ? WHERE id = ?", ((datetime.now() - timedelta(hours=horas)).isoformat(timespec="seconds"), chamado_id))
    con.commit()


def test_fim_de_semana_nao_conta():
    config.salvar(expediente="nao")
    sexta = datetime(2026, 12, 18, 16, 0)
    assert prazos.somar(sexta, 4) == datetime(2026, 12, 18, 20, 0)
    assert prazos.somar(sexta, 24) == datetime(2026, 12, 21, 16, 0)
    assert prazos.somar(datetime(2026, 12, 19, 10, 0), 4) == datetime(2026, 12, 21, 4, 0)
    assert prazos.somar(sexta, 24 * 7) == datetime(2026, 12, 30, 16, 0)  # o Natal também não conta


def test_so_conta_o_horario_de_trabalho():
    assert prazos.somar(datetime(2026, 12, 22, 17, 0), 4) == datetime(2026, 12, 23, 11, 0)
    assert prazos.somar(datetime(2026, 12, 22, 23, 0), 4) == datetime(2026, 12, 23, 12, 0)
    assert prazos.somar(datetime(2026, 12, 18, 9, 0), 10) == datetime(2026, 12, 21, 9, 0)
    assert prazos.somar(datetime(2026, 12, 21, 8, 0), 10) == datetime(2026, 12, 21, 18, 0)
    config.salvar(expediente_inicio="19:00", expediente_fim="09:00")  # invertido: volta ao padrão
    assert config.carregar()["expediente_inicio"] == "08:00"


def test_prazo_padrao_antigo_vira_dias_de_trabalho():
    config.gravar_json(config.pasta_dados() / "config.json", {"prazo_media": "24", "prazo_baixa": "48"})
    assert (config.carregar()["prazo_media"], config.carregar()["prazo_baixa"]) == ("10", "48")
    config.salvar(prazo_media="24")
    assert config.carregar()["prazo_media"] == "24"


def test_atrasado_perto_e_reaberto():
    c = {"prioridade": "alta", "aberto_em": "2026-12-16T10:00:00", "fechado_em": None, "reaberto_em": None}
    for hora, esperado in ((11, "no prazo"), (13, "perto"), (15, "atrasado")):
        assert prazos.situacao(c, agora=datetime(2026, 12, 16, hora, 30)) == esperado
    assert prazos.situacao(dict(c, fechado_em="2026-12-16T13:00:00")) == "no prazo"
    assert prazos.situacao(dict(c, reaberto_em="2026-12-17T10:00:00"), agora=datetime(2026, 12, 17, 11, 0)) == "no prazo"
    config.salvar(prazo_alta="0")
    assert prazos.situacao(c) == ""
    config.salvar(prazo_alta="abc")
    assert config.carregar()["prazo_alta"] == "4"


def test_tela_mostra_o_prazo(cliente):
    abrir(cliente)
    assert "Vence " in cliente.get("/").text and "Prazo para resolver" in cliente.get("/tela/ajustes").text
    cliente.post("/programa/config", json={"prazo_alta": "8"})
    assert config.carregar()["prazo_alta"] == "8"
    cliente.post("/ui/chamados/1/fechar", data={"solucao": "Papel trocado"})
    assert "Fechado no prazo" in cliente.get("/?chamado=1").text and "Fechados no prazo" in cliente.get("/tela/fechados").text


def test_avisa_uma_vez_antes_de_vencer_e_quando_atrasa(con):
    p, avisos = Programa(), []
    p.bandeja.avisar = lambda titulo, texto: avisos.append(titulo)
    p.fim.wait = lambda *_: False
    velho = banco.criar(con, "Antigo", "abc", "Ana", "alta")
    envelhecer(con, velho["id"], 500)
    p.fazer_tarefas()
    assert avisos == []  # já estava atrasado antes de o programa saber de prazos
    novo = banco.criar(con, "Novo", "abc", "Ana", "alta")
    p.fazer_tarefas()
    assert avisos == []
    fim = prazos.vence(banco.buscar(con, novo["id"]))
    for quando, inicio in ((fim - timedelta(minutes=30), "Chamado vence às"), (fim + timedelta(minutes=5), "Chamado atrasado")):
        class Relogio(datetime):
            @classmethod
            def now(cls, tz=None):
                return quando
        prazos.datetime = Relogio
        try:
            p.fazer_tarefas()
            p.fazer_tarefas()
        finally:
            prazos.datetime = datetime
        assert avisos[-1].startswith(inicio)
    assert len(avisos) == 2


def test_solucoes_de_chamados_parecidos(cliente):
    for titulo, solucao in (("Impressora não imprime", "Papel atolado removido"), ("Impressora da sala parou de imprimir", "papel atolado removido."), ("Sem internet", "Cabo trocado")):
        n = abrir(cliente, titulo)["id"]
        cliente.post(f"/ui/chamados/{n}/fechar", data={"solucao": solucao})
    novo = abrir(cliente, "A impressora do RH não está imprimindo")["id"]
    tela = cliente.get(f"/?chamado={novo}&acao=fechar").text
    assert tela.count("class='solucao'") == 1 and "apel atolado removido" in tela and "data-solucao='Cabo trocado'" not in tela
    assert "class='solucao'" not in cliente.get(f"/?chamado={abrir(cliente, 'Trocar senha')['id']}&acao=fechar").text
