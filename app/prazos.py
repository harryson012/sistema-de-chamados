"""Prazo para resolver cada chamado, conforme a prioridade. Só conta o horário de trabalho, de segunda a sexta."""

from datetime import datetime, timedelta

from .programa import config

PERTO = timedelta(hours=1)  # quanto antes de vencer o programa avisa


def horas(prioridade, ajustes=None):
    return int((ajustes or config.carregar()).get(f"prazo_{prioridade}") or 0)


def _expediente(ajustes):
    """(começo, fim) do dia em minutos. Sem horário de trabalho, o dia inteiro."""
    if ajustes["expediente"] != "sim":
        return 0, 24 * 60
    return tuple(int(ajustes[k][:2]) * 60 + int(ajustes[k][3:]) for k in ("expediente_inicio", "expediente_fim"))


def somar(inicio, quantas, ajustes=None):
    """Soma horas de trabalho, de segunda a sexta."""
    abre, fecha = _expediente(ajustes or config.carregar())
    falta, dia, quando = timedelta(hours=quantas), inicio.replace(hour=0, minute=0, second=0, microsecond=0), inicio
    while True:
        if dia.weekday() < 5:
            comeco, fim = max(quando, dia + timedelta(minutes=abre)), dia + timedelta(minutes=fecha)
            if comeco < fim:
                if comeco + falta <= fim:
                    return comeco + falta
                falta -= fim - comeco
        dia += timedelta(days=1)
        quando = dia


def vence(chamado, ajustes=None):
    """Quando o chamado vence, ou None se essa prioridade não tem prazo. Reaberto, o prazo recomeça."""
    ajustes = ajustes or config.carregar()
    quantas = horas(chamado["prioridade"], ajustes)
    try:
        return somar(datetime.fromisoformat(chamado.get("reaberto_em") or chamado["aberto_em"]), quantas, ajustes) if quantas else None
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
