"""Transforma os alertas do Inventário de Máquinas em chamados: o que está errado, a prioridade e o que fazer."""

import re
from datetime import datetime

PESO = {"baixa": 0, "media": 1, "alta": 2}
DISCO_URGENTE = 95  # % de uso a partir da qual o chamado sai com prioridade alta

# (código, como o alerta começa, título, prioridade, o que fazer)
REGRAS = (
    ("disco_falha", r"sa[úu]de do disco", "disco com sinal de falha", "alta",
     "copiar os arquivos importantes para outro lugar hoje e trocar o disco."),
    ("antivirus", r"antiv[íi]rus", "antivírus desligado", "alta",
     "abrir a Segurança do Windows nesta máquina e ligar a proteção contra vírus."),
    ("windows", r"windows sem atualizar", "Windows sem atualizar", "media",
     "abrir Configurações > Windows Update, instalar o que falta e reiniciar."),
    ("garantia", r"garantia", "garantia perto de vencer", "baixa",
     "testar a máquina e acionar o fabricante, se houver defeito, antes de a garantia vencer."),
    ("disco", r"disco\b", "disco cheio", "media",
     "limpar arquivos temporários e a lixeira, mover arquivos grandes ou trocar por um disco maior."),
    ("memoria", r"mem[óo]ria\b", "pouca memória", "media",
     "fechar programas que iniciam com o Windows e avaliar colocar mais memória."),
    ("drivers_problema", r"drivers? com problema", "driver com problema", "media",
     "abrir a aba Drivers do Inventário de Máquinas nesta máquina e instalar o que falta."),
    ("drivers_atualizar", r"drivers? para atualizar", "driver desatualizado", "baixa",
     "abrir a aba Drivers do Inventário de Máquinas nesta máquina e clicar em Instalar."),
)
CONTATO = "contato"
CODIGOS = {r[0] for r in REGRAS} | {CONTATO, "outro"}


def dias_sem_contato(maquina, hoje=None):
    try:
        return max(0, ((hoje or datetime.now()) - datetime.fromisoformat(maquina["atualizado"]).replace(tzinfo=None)).days)
    except ValueError:
        return 0


def _do_alerta(texto):
    for codigo, padrao, titulo, prioridade, fazer in REGRAS:
        if re.match(padrao, texto, re.IGNORECASE):
            medida = re.search(r"([\d.,]+)\s?(%|GB)", texto) if codigo in ("disco", "memoria") else None
            if medida:
                titulo += f" ({medida[1]}{'%' if medida[2] == '%' else ' GB'})"
                if codigo == "disco" and float(medida[1].replace(",", ".")) >= DISCO_URGENTE:
                    prioridade = "alta"
            return {"codigo": codigo, "titulo": titulo, "texto": texto, "prioridade": prioridade, "fazer": fazer}
    return {"codigo": "outro", "titulo": texto[:60], "texto": texto, "prioridade": "media", "fazer": "verificar na máquina."}


def da_maquina(maquina, limite_dias=30, hoje=None):
    """Problemas de hoje. O tempo sem contato é contado aqui, porque a máquina sumida não manda alerta novo."""
    lista, contato = [], [a for a in maquina["alertas"] if a.lower().startswith("sem contato")]
    if maquina["automatica"]:
        dias = dias_sem_contato(maquina, hoje)
        contato = [f"Sem contato há {dias} dias"] if dias > limite_dias else []
    for texto in maquina["alertas"]:
        if not texto.lower().startswith("sem contato"):
            lista.append(_do_alerta(texto))
    for texto in contato[:1]:
        lista.append({"codigo": CONTATO, "titulo": texto[0].lower() + texto[1:], "texto": texto, "prioridade": "media",
                      "fazer": "confirmar com o responsável se a máquina está em uso, ligada e na rede."})
    return sorted(lista, key=lambda p: -PESO[p["prioridade"]])


def sem_chamado(problemas, maquina):
    """Só os que ainda não estão num chamado pendente desta máquina."""
    return [p for p in problemas if p["codigo"] not in maquina["problemas_em_chamado"]]


def montar_chamado(maquina, problemas):
    """(título, descrição, prioridade) de um chamado com esses problemas."""
    nome = (maquina["nome"] or maquina["modelo"])[:50]
    titulo = f"{nome}: " + " e ".join(p["titulo"] for p in problemas)
    if len(problemas) > 2 or len(titulo) > 120:
        resto = len(problemas) - 1
        titulo = f"{nome}: {problemas[0]['titulo']}" + (f" e mais {resto} {'problema' if resto == 1 else 'problemas'}" if resto else "")
    linhas = ["Problemas encontrados pelo Inventário de Máquinas:", ""]
    linhas += [f"• {p['texto'].rstrip('.')}.\n  O que fazer: {p['fazer']}" for p in problemas]
    try:
        linhas += ["", f"Última leitura da máquina: {datetime.fromisoformat(maquina['atualizado']):%d/%m/%Y %H:%M}."]
    except ValueError:
        pass
    return titulo[:120], "\n".join(linhas), max((p["prioridade"] for p in problemas), key=PESO.get)


def na_fila(maquinas, limite_dias):
    """[(máquina, problemas sem chamado)] das máquinas que não têm chamado aberto."""
    pares = ((m, sem_chamado(da_maquina(m, limite_dias), m)) for m in maquinas if not m["chamado_pendente"])
    return [(m, novos) for m, novos in pares if novos]
