"""Feriados que não contam no prazo: os nacionais, calculados, e os da cidade ou da empresa, escritos em Ajustes."""

import re
from datetime import date, timedelta
from functools import lru_cache

FIXOS = ((1, 1, "Ano-Novo"), (21, 4, "Tiradentes"), (1, 5, "Dia do Trabalho"), (7, 9, "Independência"), (12, 10, "Nossa Senhora Aparecida"),
         (2, 11, "Finados"), (15, 11, "Proclamação da República"), (20, 11, "Consciência Negra"), (25, 12, "Natal"))
LINHA = re.compile(r"^(\d{1,2})/(\d{1,2})(?:/(\d{4}))?(?:\s*[-:,]?\s+(.*))?$")


def _pascoa(ano):
    """Domingo de Páscoa no calendário gregoriano (Meeus, Jones e Butcher)."""
    a, b, c = ano % 19, ano // 100, ano % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    return date(ano, (h + k - 7 * m + 114) // 31, (h + k - 7 * m + 114) % 31 + 1)


@lru_cache(maxsize=64)
def nacionais(ano):
    dias = {date(ano, mes, dia): nome for dia, mes, nome in FIXOS if nome != "Consciência Negra" or ano >= 2024}
    dias[_pascoa(ano) - timedelta(days=2)] = "Sexta-feira Santa"
    return dias


@lru_cache(maxsize=8)
def _proprios(texto):
    """({(mês, dia): nome} de todo ano, {data: nome} de um ano só, [linhas que não deu para entender])."""
    todo_ano, uma_vez, erradas = {}, {}, []
    for linha in filter(None, map(str.strip, texto.splitlines())):
        partes = LINHA.match(linha)
        try:
            dia, mes, ano, nome = partes.groups()
            data = date(int(ano or 2024), int(mes), int(dia))  # 2024 teve 29 de fevereiro
        except (AttributeError, ValueError):
            erradas.append(linha)
            continue
        nome = (nome or "Feriado").strip()[:60]
        if ano:
            uma_vez[data] = nome
        else:
            todo_ano[data.month, data.day] = nome
    return todo_ano, uma_vez, erradas


def conferir(texto):
    erradas = _proprios(texto)[2]
    if erradas:
        raise ValueError(f"não entendi “{erradas[0][:40]}”. Escreva como 25/01 Aniversário da cidade, ou 24/12/2026 para um ano só")


def nome(dia, ajustes):
    """O nome do feriado, ou ''."""
    todo_ano, uma_vez, _ = _proprios(ajustes["feriados_proprios"])
    return (ajustes["feriados"] == "sim" and nacionais(dia.year).get(dia)) or uma_vez.get(dia) or todo_ano.get((dia.month, dia.day)) or ""


def proximos(ajustes, quantos=4, hoje=None):
    dia, achados = hoje or date.today(), []
    for n in range(400):
        if len(achados) == quantos:
            break
        titulo = nome(dia + timedelta(days=n), ajustes)
        if titulo:
            achados.append((dia + timedelta(days=n), titulo))
    return achados
