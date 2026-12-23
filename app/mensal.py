"""Relatório do mês em uma página, para a chefia: o que entrou, o que foi resolvido, as máquinas críticas e o que comprar."""

import base64
import html
from calendar import monthrange
from collections import Counter
from datetime import date

from . import prazos
from .programa import config
from .programa.fonte import WOFF2
from .planilha import nome_do_mes
from .relatorio import minutos_entre

MAXIMO = 5  # linhas de cada lista: precisa caber em uma página

ESTILO = """
@font-face { font-family:"Public Sans"; src:url(data:font/woff2;base64,FONTE) format("woff2"); font-weight:100 900; }
@page { size:A4; margin:14mm 15mm 12mm; }
* { box-sizing:border-box; margin:0; } body { font:10pt/1.4 "Public Sans","Segoe UI",sans-serif; color:#152029; -webkit-print-color-adjust:exact; print-color-adjust:exact; }
header { display:flex; justify-content:space-between; align-items:flex-end; padding-bottom:9pt; border-bottom:2pt solid #152029; } h1 { font-size:21pt; line-height:1.1; font-weight:650; letter-spacing:-.02em; } header p { color:#52606d; text-align:right; }
h2 { margin-bottom:5pt; font-size:11.5pt; font-weight:650; } .suave { color:#52606d; } section { break-inside:avoid; }
.numeros { display:grid; grid-template-columns:repeat(5,1fr); margin:13pt 0 15pt; } .numeros div { padding-right:8pt; } .numeros b { display:block; font-size:25pt; line-height:1.15; font-weight:650; letter-spacing:-.03em; } .numeros small { display:block; font-size:8.5pt; color:#52606d; }
.dias { display:flex; align-items:flex-end; gap:2pt; height:62pt; border-bottom:1.2pt solid #152029; } .dias div { flex:1; display:flex; flex-direction:column; justify-content:flex-end; height:100%; } .dias i { display:block; background:#1d4ed8; } .dias i.tarde { background:#b42318; } .dias i:first-child { border-radius:2pt 2pt 0 0; } .eixo { display:flex; gap:2pt; margin:2pt 0 14pt; font-size:7.5pt; color:#52606d; } .eixo span { flex:1; text-align:center; }
.chave { float:right; font-size:8.5pt; color:#52606d; } .chave i { display:inline-block; width:7pt; height:7pt; margin:0 3pt 0 8pt; border-radius:1.5pt; background:#1d4ed8; } .chave i.tarde { background:#b42318; }
.duas { display:grid; grid-template-columns:1fr 1fr; gap:0 24pt; } .duas section { margin-bottom:13pt; } table { width:100%; border-collapse:collapse; } td { padding:3.5pt 0; border-top:.6pt solid #c5ced8; vertical-align:top; overflow-wrap:anywhere; } td + td { padding-left:8pt; text-align:right; white-space:nowrap; font-weight:600; } td small { display:block; font-size:8.5pt; line-height:1.3; color:#52606d; }
.comprar { padding:9pt 12pt 10pt; border:1.2pt solid #152029; border-radius:5pt; } .comprar ul { padding-left:13pt; columns:2; column-gap:26pt; } .comprar li { margin-bottom:2.5pt; break-inside:avoid; }
"""


def _e(texto):
    return html.escape(str(texto or ""))


def _quantos(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


def _reais(valor):
    return "R$ " + f"{valor:,.2f}".replace(",", "x").replace(".", ",").replace("x", ".")


def _antes(mes):
    ano, numero = int(mes[:4]), int(mes[5:])
    return f"{ano - (numero == 1)}-{(numero - 2) % 12 + 1:02d}"


def _curto(texto, maximo=80):
    return texto if len(texto) <= maximo else texto[:maximo].rsplit(" ", 1)[0] + "..."


def numeros(chamados, mes, ajustes=None):
    ajustes = ajustes or config.carregar()
    fechados = [c for c in chamados if (c["fechado_em"] or "").startswith(mes)]
    com_prazo = [s for s in (prazos.situacao(c, ajustes) for c in fechados) if s]
    horas = [minutos_entre(c["aberto_em"], c["fechado_em"]) / 60 for c in fechados]
    notas = [c["nota"] for c in fechados if c["nota"]]
    return {"abertos": [c for c in chamados if c["aberto_em"].startswith(mes)], "fechados": fechados,
            "no_prazo": round(100 * com_prazo.count("no prazo") / len(com_prazo)) if com_prazo else None,
            "horas": sum(horas) / len(horas) if horas else None, "nota": sum(notas) / len(notas) if notas else None, "avaliacoes": len(notas)}


def _numero(valor, casas=1):
    return f"{valor:.{casas}f}".replace(".", ",").removesuffix(",0") if valor is not None else "-"


def _tabela(linhas, vazio):
    if not linhas:
        return f"<p class='suave'>{vazio}</p>"
    return "<table>" + "".join(f"<tr><td>{_e(nome)}{f'<small>{_e(embaixo)}</small>' if embaixo else ''}</td><td>{_e(valor)}</td></tr>" for nome, embaixo, valor in linhas[:MAXIMO]) + "</table>"


def _por_dia(fechados, mes, ajustes):
    dias = monthrange(int(mes[:4]), int(mes[5:]))[1]
    contagem = {n: [0, 0] for n in range(1, dias + 1)}
    for c in fechados:
        contagem[int(c["fechado_em"][8:10])][prazos.situacao(c, ajustes) == "atrasado"] += 1
    topo = max(map(sum, contagem.values())) or 1
    colunas = "".join("<div>" + "".join(f"<i class='{classe}' style='height:{100 * n / topo:.1f}%'></i>" for classe, n in (("tarde", tarde), ("", bem)) if n) + "</div>" for bem, tarde in contagem.values())
    return (f"<section><h2><span class='chave'><i></i>no prazo<i class='tarde'></i>depois do prazo</span>Fechados por dia <span class='suave' style='font-weight:400'>(mais alto: {topo if fechados else 0})</span></h2>"
            f"<div class='dias'>{colunas}</div><div class='eixo'>{''.join(f'<span>{n}</span>' for n in contagem)}</div></section>")


def pagina(chamados, maquinas, mes, compras=(), baixo=(), custos=None, hoje=None):
    """'maquinas' já vem com os problemas de cada uma. As listas do rodapé mostram a situação de hoje, não a do mês."""
    hoje, ajustes, custos = hoje or date.today(), config.carregar(), custos or {}
    agora, antes = numeros(chamados, mes, ajustes), numeros(chamados, _antes(mes), ajustes)
    nomes = {m["identidade"]: m["nome"] or m["modelo"] for m in maquinas}
    corrente = mes == hoje.isoformat()[:7]
    nome_antes = nome_do_mes(_antes(mes)).split(" ")[0].lower()

    def comparado(valor, sufixo=""):
        return f"{nome_antes}: {valor}{sufixo}" if antes["abertos"] or antes["fechados"] else ""
    abertos = [c for c in chamados if c["status"] != "fechado"]
    atrasados, parados = (sum(prazos.situacao(c, ajustes) == s for c in abertos) for s in ("atrasado", "parado"))
    caixas = "".join(f"<div><b>{valor}</b>{nome}<small>{embaixo}</small></div>" for valor, nome, embaixo in (
        (len(agora["abertos"]), "abertos", comparado(len(antes["abertos"]))), (len(agora["fechados"]), "fechados", comparado(len(antes["fechados"]))),
        (f"{agora['no_prazo']}%" if agora["no_prazo"] is not None else "-", "no prazo", comparado(antes["no_prazo"] if antes["no_prazo"] is not None else "-", "%" if antes["no_prazo"] is not None else "")),
        (_numero(agora["horas"]) + (" h" if agora["horas"] is not None else ""), "até resolver", comparado(_numero(antes["horas"]), " h" if antes["horas"] is not None else "")),
        (_numero(agora["nota"]), "nota média", f"{_quantos(agora['avaliacoes'], 'avaliação', 'avaliações')} de 1 a 5")))

    por_maquina = Counter(c["maquina"] for c in agora["abertos"] if c["maquina"])
    trabalho = [(nomes.get(i, "Máquina removida"), f"Peças e serviços: {_reais(custos[i])}" if custos.get(i) else "", _quantos(por_maquina[i], "chamado", "chamados"))
                for i in sorted({*por_maquina, *custos}, key=lambda i: (-por_maquina[i], -custos.get(i, 0), nomes.get(i, "")))]
    trabalho = [t if not t[2].startswith("0 ") else (t[0], t[1], "sem chamado") for t in trabalho]
    criticas = sorted((m for m in maquinas if any(p["prioridade"] == "alta" for p in m["problemas"])), key=lambda m: (-len(m["problemas"]), m["nome"].lower()))
    criticas = [(m["nome"] or m["modelo"], _curto("; ".join(p["texto"].split(". ")[0] for p in m["problemas"] if p["prioridade"] == "alta")), m["setor"]) for m in criticas]
    categorias = [(n, "", q) for n, q in Counter(c["categoria"] for c in agora["abertos"]).most_common()]
    tecnicos = [(n, "", _quantos(q, "chamado", "chamados")) for n, q in Counter(c["tecnico"] or "Sem técnico" for c in agora["fechados"]).most_common()]
    itens = [f"{p['nome']}: {p['quantidade']} no estoque, o mínimo é {p['minimo']}" for p in baixo] + [c.texto for c in compras]
    comprar = "".join(f"<li>{_e(t)}</li>" for t in itens[:10]) + (f"<li>E mais {len(itens) - 10}</li>" if len(itens) > 10 else "")
    gasto = sum(custos.values())
    pendentes = _quantos(len(abertos), "chamado em aberto", "chamados em aberto") + (f", {_quantos(atrasados, 'atrasado', 'atrasados')}" if atrasados else "") + (f", {parados} aguardando peça ou resposta" if parados else "")

    def lista(titulo, linhas, vazio):
        return f"<section><h2>{titulo}{f' <span class=suave style=font-weight:400>({MAXIMO} de {len(linhas)})</span>' if len(linhas) > MAXIMO else ''}</h2>{_tabela(linhas, vazio)}</section>"
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Suporte de TI, {nome_do_mes(mes)}</title><style>{ESTILO.replace('FONTE', base64.b64encode(WOFF2).decode())}</style></head><body>
<header><h1>Suporte de TI<br>{nome_do_mes(mes)}</h1><p>{f'Mês em andamento, até {hoje:%d/%m/%Y}' if corrente else f'Gerado em {hoje:%d/%m/%Y}'}</p></header>
<div class="numeros">{caixas}</div>{_por_dia(agora['fechados'], mes, ajustes)}
<div class="duas">{lista('Do que as pessoas pediram ajuda', categorias, 'Nenhum chamado aberto no mês.')}{lista('Quem fechou', tecnicos, 'Nenhum chamado fechado no mês.')}
{lista('Máquinas que deram mais trabalho', trabalho, 'Nenhum chamado ligado a uma máquina no mês.')}{lista(f'Máquinas críticas em {hoje:%d/%m}', criticas, 'Nenhuma máquina com problema grave.')}</div>
<section class="comprar"><h2>O que precisa ser comprado</h2>{f'<ul>{comprar}</ul>' if comprar else '<p class=suave>Nada na lista hoje.</p>'}</section>
<p style="margin-top:9pt">Hoje: {pendentes}.{f" Gasto do mês em peças e serviços: <b>{_reais(gasto)}</b>." if gasto else ''}</p></body></html>"""
