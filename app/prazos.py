"""Prazo para resolver cada chamado, conforme a prioridade. Só conta o horário de trabalho, de segunda a sexta, fora dos feriados.

Enquanto o chamado espera uma peça ou uma resposta, o prazo fica parado.
"""

from datetime import datetime, timedelta

from . import feriados

from .programa import config

PERTO = timedelta(hours=1)  # quanto antes de vencer o programa avisa


def horas(prioridade, ajustes=None):
    return int((ajustes or config.carregar()).get(f"prazo_{prioridade}") or 0)


def _expediente(ajustes):
    """(começo, fim) do dia em minutos. Sem horário de trabalho, o dia inteiro."""
    if ajustes["expediente"] != "sim":
        return 0, 24 * 60
    return tuple(int(ajustes[k][:2]) * 60 + int(ajustes[k][3:]) for k in ("expediente_inicio", "expediente_fim"))


def _folga(dia, ajustes):
    return dia.weekday() > 4 or bool(feriados.nome(dia.date(), ajustes))


def _periodos(inicio, ajustes):
    """(começo, fim) de cada dia de trabalho, a partir de 'inicio'."""
    abre, fecha = _expediente(ajustes)
    dia, quando = inicio.replace(hour=0, minute=0, second=0, microsecond=0), inicio
    while True:
        if not _folga(dia, ajustes):
            comeco, fim = max(quando, dia + timedelta(minutes=abre)), dia + timedelta(minutes=fecha)
            if comeco < fim:
                yield comeco, fim
        dia += timedelta(days=1)
        quando = dia


def _andar(inicio, falta, ajustes):
    for comeco, fim in _periodos(inicio, ajustes):
        if comeco + falta <= fim:
            return comeco + falta
        falta -= fim - comeco


def somar(inicio, quantas, ajustes=None):
    """Soma horas de trabalho."""
    return _andar(inicio, timedelta(hours=quantas), ajustes or config.carregar())


def trabalhado(de, ate, ajustes=None):
    """Quanto tempo de trabalho houve entre os dois momentos."""
    total = timedelta()
    if de < ate:
        for comeco, fim in _periodos(de, ajustes or config.carregar()):
            if comeco >= ate:
                break
            total += min(fim, ate) - comeco
    return total


def pausa(chamado):
    """A pausa em que o chamado está agora, ou None."""
    pausas = chamado.get("pausas") or ()
    return pausas[-1] if pausas and not pausas[-1]["ate"] and not chamado["fechado_em"] else None


def comeco(chamado):
    """Reaberto, o prazo recomeça."""
    return datetime.fromisoformat(chamado.get("reaberto_em") or chamado["aberto_em"])


def vence(chamado, ajustes=None, agora=None):
    """Quando o chamado vence, ou None se essa prioridade não tem prazo. O tempo parado não conta."""
    ajustes, agora = ajustes or config.carregar(), agora or datetime.now()
    quantas = horas(chamado["prioridade"], ajustes)
    try:
        if not quantas:
            return None
        inicio = comeco(chamado)
        fim = somar(inicio, quantas, ajustes)
        for p in chamado.get("pausas") or ():
            de = max(datetime.fromisoformat(p["de"]), inicio)
            if de >= fim:
                break  # quando parou, já tinha vencido
            parado = trabalhado(de, datetime.fromisoformat(p["ate"]) if p["ate"] else agora, ajustes)
            if parado:
                fim = _andar(fim, parado, ajustes)
        return fim
    except (KeyError, TypeError, ValueError):
        return None


def situacao(chamado, ajustes=None, agora=None):
    """'atrasado', 'perto', 'no prazo', 'parado' ou '' (sem prazo). Chamado fechado compara com a hora em que fechou."""
    agora = agora or datetime.now()
    fim = vence(chamado, ajustes, agora)
    if not fim:
        return ""
    if chamado["fechado_em"]:
        return "atrasado" if datetime.fromisoformat(chamado["fechado_em"]) > fim else "no prazo"
    if pausa(chamado) and agora <= fim:
        return "parado"
    return "atrasado" if agora > fim else "perto" if fim - agora <= PERTO else "no prazo"
