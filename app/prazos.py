"""Prazo para resolver cada chamado, conforme a prioridade. Sábado e domingo não contam."""

from datetime import datetime, timedelta

from .programa import config

PERTO = timedelta(hours=1)  # quanto antes de vencer o programa avisa


def horas(prioridade, ajustes=None):
    return int((ajustes or config.carregar()).get(f"prazo_{prioridade}") or 0)


def _pular_fim_de_semana(quando):
    if quando.weekday() < 5:
        return quando
    return (quando + timedelta(days=7 - quando.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)


def somar(inicio, quantas):
    """Soma horas corridas de segunda a sexta."""
    quando, falta = _pular_fim_de_semana(inicio), timedelta(hours=quantas)
    while True:
        sabado = (quando + timedelta(days=5 - quando.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        if quando + falta <= sabado:
            return quando + falta
        falta -= sabado - quando
        quando = sabado + timedelta(days=2)


def vence(chamado, ajustes=None):
    """Quando o chamado vence, ou None se essa prioridade não tem prazo. Reaberto, o prazo recomeça."""
    quantas = horas(chamado["prioridade"], ajustes)
    try:
        return somar(datetime.fromisoformat(chamado.get("reaberto_em") or chamado["aberto_em"]), quantas) if quantas else None
    except (TypeError, ValueError):
        return None


def situacao(chamado, ajustes=None, agora=None):
    """'atrasado', 'perto', 'no prazo' ou '' (sem prazo). Chamado fechado compara com a hora em que fechou."""
    fim = vence(chamado, ajustes)
    if not fim:
        return ""
    if chamado["fechado_em"]:
        return "atrasado" if datetime.fromisoformat(chamado["fechado_em"]) > fim else "no prazo"
    agora = agora or datetime.now()
    return "atrasado" if agora > fim else "perto" if fim - agora <= PERTO else "no prazo"
