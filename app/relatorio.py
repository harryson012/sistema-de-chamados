"""Números que um coordenador de suporte acompanha."""

from collections import Counter
from datetime import datetime


def minutos_entre(inicio, fim):
    return (datetime.fromisoformat(fim) - datetime.fromisoformat(inicio)).total_seconds() / 60


def gerar(chamados):
    fechados = [c for c in chamados if c["status"] == "fechado"]
    tempos = [minutos_entre(c["aberto_em"], c["fechado_em"]) for c in fechados]
    return {
        "total": len(chamados),
        "por_status": dict(Counter(c["status"] for c in chamados)),
        "por_prioridade": dict(Counter(c["prioridade"] for c in chamados)),
        "tempo_medio_resolucao_min": round(sum(tempos) / len(tempos), 1) if tempos else None,
    }
