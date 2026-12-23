"""O que já resolveu chamados parecidos, para não escrever nem procurar tudo de novo."""

import re
import unicodedata

COMUNS = set("para com sem que nao não uma dos das por mais esta está problema problemas computador maquina chamado pedido desde hoje ontem".split())


def simples(texto):
    """Minúsculas e sem acento."""
    return "".join(c for c in unicodedata.normalize("NFD", str(texto or "").lower()) if not unicodedata.combining(c))


def _palavras(texto):
    limpo = simples(texto)
    # Tira o fim das palavras, para 'imprime' encontrar 'imprimindo' e 'impressora' encontrar 'impressoras'
    return {p[:6] for p in re.findall(r"[a-z]{4,}", limpo) if p not in COMUNS}


def _codigos(chamado):
    return set(chamado["problemas"]) - {"outro"}


def parecidas(chamado, todos, quantas=3):
    """[(solução, número do chamado)] dos fechados mais parecidos, sem repetir a mesma solução."""
    palavras, codigos = _palavras(f"{chamado['titulo']} {chamado['descricao']}"), _codigos(chamado)
    notas = []
    for c in todos:
        if c["id"] == chamado["id"] or c["status"] != "fechado" or not c["solucao"]:
            continue
        do_titulo = _palavras(c["titulo"])
        nota = 2 * len(codigos & _codigos(c)) + len(palavras & do_titulo) + 0.3 * len(palavras & (_palavras(c["descricao"]) - do_titulo))
        if nota >= 1:
            notas.append((nota, c["id"], c["solucao"].strip()))
    achadas, vistas = [], set()
    for _, numero, solucao in sorted(notas, reverse=True):
        chave = " ".join(solucao.lower().split()).rstrip(".")
        if chave not in vistas:
            vistas.add(chave)
            achadas.append((solucao, numero))
    return achadas[:quantas]
