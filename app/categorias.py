"""Assunto de cada chamado. Quando ninguém escolhe, é adivinhado pelas palavras e pelos problemas da máquina."""

import re

from .programa import config
from .solucoes import simples

OUTRO = "Outro"
PADRAO = ("Impressora", "Rede e internet", "Senha e acesso", "Programa", "Computador")
# As palavras são comparadas pelo começo. A primeira categoria que casar vale.
PISTAS = {
    "Impressora": "impress imprim toner cartucho scanner digitaliz",
    "Rede e internet": "internet rede wifi wi-fi cabo-de-rede roteador vpn conexao conecta",
    "Senha e acesso": "senha login acesso bloquead desbloque permissa usuario",
    "Programa": "programa excel word outlook email e-mail sistema navegador chrome teams aplicativo licenca planilha",
    "Computador": "computador notebook mouse teclado monitor tela disco memoria driver lent trav liga reinici bateria windows antivirus",
}


def lista():
    """As categorias escolhidas em Ajustes, com 'Outro' sempre no fim."""
    escolhidas = [" ".join(c.split())[:40] for c in config.carregar()["categorias"].split("\n")]
    return list(dict.fromkeys([c for c in escolhidas if c and c != OUTRO] or PADRAO)) + [OUTRO]


def adivinhar(titulo, descricao="", problemas=()):
    conhecidas = lista()
    for texto in (titulo, descricao):
        palavras = re.findall(r"[a-z][a-z-]*", simples(texto))
        for nome in conhecidas:
            pistas = PISTAS.get(nome, simples(nome)).split()
            if any(p.startswith(pista) for p in palavras for pista in pistas if len(pista) > 3 or p == pista):
                return nome
        if problemas and "Computador" in conhecidas:
            return "Computador"
    return OUTRO


def valida(nome, titulo, descricao="", problemas=()):
    """A escolhida, ou a adivinhada quando veio vazia ou não existe mais."""
    return nome if nome in lista() else adivinhar(titulo, descricao, problemas)
