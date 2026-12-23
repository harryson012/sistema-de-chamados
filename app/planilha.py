"""Relatório do mês em Excel: resumo, chamados e as máquinas que mais dão trabalho."""

from collections import Counter
from datetime import datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import prazos
from .programa import config
from .relatorio import minutos_entre

MESES = "Janeiro Fevereiro Março Abril Maio Junho Julho Agosto Setembro Outubro Novembro Dezembro".split()
SITUACAO = {"aberto": "Aberto", "em_atendimento": "Em atendimento", "fechado": "Fechado"}
PRIORIDADE = {"alta": "Alta", "media": "Média", "baixa": "Baixa"}
SEM_MAQUINA = "Sem máquina"


def nome_do_mes(mes):
    return f"{MESES[int(mes[5:]) - 1]} de {mes[:4]}"


def meses(chamados):
    """Meses com chamado aberto ou fechado, do mais novo para o mais antigo."""
    return sorted({d[:7] for c in chamados for d in (c["aberto_em"], c["fechado_em"]) if d}, reverse=True)


def _horas(c):
    return round(minutos_entre(c["aberto_em"], c["fechado_em"]) / 60, 1) if c["fechado_em"] else None


def _media(numeros):
    return round(sum(numeros) / len(numeros), 1) if numeros else None


def _escrever(aba, linhas, larguras, titulos=True):
    for n, linha in enumerate(linhas, 1):
        for k, valor in enumerate(linha, 1):
            celula = aba.cell(n, k)
            if isinstance(valor, str):
                celula.value = ILLEGAL_CHARACTERS_RE.sub("", valor)[:32000]
                celula.data_type = "s"  # texto começando com = não pode virar fórmula
            else:
                celula.value = valor
                if isinstance(valor, datetime):
                    celula.number_format = "dd/mm/yyyy hh:mm"
                elif isinstance(valor, float):
                    celula.number_format = "0.0"
            celula.alignment = Alignment(vertical="top", wrap_text=True, horizontal="left" if isinstance(valor, str) else None)
            if titulos and n == 1:
                celula.font, celula.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1D4ED8")
    for k, largura in enumerate(larguras, 1):
        aba.column_dimensions[get_column_letter(k)].width = largura
    if titulos:
        aba.freeze_panes = "A2"
        aba.auto_filter.ref = aba.dimensions


def gerar(chamados, nomes, mes=""):
    """Devolve o .xlsx em bytes. 'nomes' leva do código da máquina ao nome dela; sem 'mes', entra tudo."""
    def no_mes(data):
        return bool(data) and data.startswith(mes)
    ajustes = config.carregar()
    do_mes = [c for c in chamados if no_mes(c["aberto_em"]) or no_mes(c["fechado_em"])]
    abertos = [c for c in do_mes if no_mes(c["aberto_em"])]
    fechados = [c for c in do_mes if no_mes(c["fechado_em"])]

    def maquina(c):
        return nomes.get(c["maquina"], "Máquina removida") if c["maquina"] else SEM_MAQUINA

    livro = Workbook()
    resumo = livro.active
    resumo.title = "Resumo"
    linhas = [["Relatório de chamados", nome_do_mes(mes) if mes else "Todo o período"], [],
              ["Chamados abertos", len(abertos)], ["Chamados fechados", len(fechados)],
              ["Fechados no prazo", sum(prazos.situacao(c, ajustes) == "no prazo" for c in fechados)],
              ["Ainda sem fechar", sum(c["status"] != "fechado" for c in do_mes)],
              ["Tempo médio até resolver (horas)", _media([_horas(c) for c in fechados])], ["Nota média de quem pediu", _media([c["nota"] for c in fechados if c["nota"]])], [], ["Abertos por prioridade"]]
    por_prioridade = Counter(c["prioridade"] for c in abertos)
    linhas += [[nome, por_prioridade[chave]] for chave, nome in PRIORIDADE.items()] + [[], ["Abertos por categoria"]]
    linhas += [[nome, n] for nome, n in Counter(c["categoria"] for c in abertos).most_common()] + [[], ["Fechados por técnico"]]
    linhas += [[nome, n] for nome, n in Counter(c["tecnico"] or "Sem técnico" for c in fechados).most_common()]
    _escrever(resumo, linhas, (36, 24), titulos=False)
    for linha in resumo.iter_rows(max_col=1):
        if linha[0].value in ("Relatório de chamados", "Abertos por prioridade", "Abertos por categoria", "Fechados por técnico"):
            linha[0].font = Font(bold=True, size=14 if linha[0].row == 1 else 11)

    def quando(iso):
        return datetime.fromisoformat(iso) if iso else None
    _escrever(livro.create_sheet("Chamados"), [
        ["Número", "Título", "Situação", "Prioridade", "Categoria", "Solicitante", "Máquina", "Técnico", "Aberto em", "Fechado em", "Horas até resolver", "Prazo", "No prazo", "Nota", "Descrição", "O que foi feito"],
        *([c["id"], c["titulo"], SITUACAO[c["status"]], PRIORIDADE.get(c["prioridade"], c["prioridade"]), c["categoria"], c["solicitante"], maquina(c), c["tecnico"],
           quando(c["aberto_em"]), quando(c["fechado_em"]), _horas(c), prazos.vence(c, ajustes), {"atrasado": "Não", "": ""}.get(prazos.situacao(c, ajustes), "Sim"), c["nota"], c["descricao"], c["solucao"]] for c in sorted(do_mes, key=lambda c: c["id"]))],
        (10, 38, 16, 12, 20, 26, 30, 20, 18, 18, 18, 18, 10, 8, 60, 50))

    por_maquina = {}
    for c in do_mes:
        if c["maquina"]:
            por_maquina.setdefault(maquina(c), []).append(c)
    _escrever(livro.create_sheet("Máquinas"), [
        ["Máquina", "Chamados", "Prioridade alta", "Horas até resolver, média"],
        *([nome, len(dela), sum(c["prioridade"] == "alta" for c in dela), _media([_horas(c) for c in dela if c["fechado_em"]])]
          for nome, dela in sorted(por_maquina.items(), key=lambda par: (-len(par[1]), par[0])))], (40, 12, 16, 26))
    arquivo = BytesIO()
    livro.save(arquivo)
    return arquivo.getvalue()
