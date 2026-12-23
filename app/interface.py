"""Telas do sistema de chamados, geradas no servidor: Quadro (/), Fechados, Máquinas, Ajustes e a de instalação.

No quadro, /?chamado=3 põe um chamado em destaque, /?chamado=3&acao=fechar pede a solução e /?abrir=1 mostra o formulário.
Os formulários enviam para as rotas /ui/..., que gravam no banco e voltam para a tela.
O JavaScript só completa: mostra os problemas da máquina escolhida e fala com o programa.
"""

import html
import json
import platform
import re
import socket
import subprocess
import threading
from collections import Counter
from datetime import date, datetime, timedelta
from urllib.parse import quote, urlencode

from fastapi import APIRouter, Cookie, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from . import NOVIDADES, __version__, banco, categorias, contas, copias, estoque, feriados, maquinas as inventario, mensal, planilha, prazos, problemas as regras, relatorio, solucoes
from .programa import atualizar, config, instalar, pdf
from .programa.servidor import programa
from .programa.visual import (ESTILO, FAVICON, LOGO, SCRIPT, SCRIPT_AJUSTES, SCRIPT_ANOTAR, SCRIPT_BUSCA, SCRIPT_ENTRAR, SCRIPT_FORMULARIO, SCRIPT_GRAFICOS, SCRIPT_INDICE, SCRIPT_INSTALAR, SCRIPT_MARCAR,
                              SCRIPT_MODO, icone)

NOMES_PRIORIDADE = {"alta": "Alta", "media": "Média", "baixa": "Baixa"}
TELAS = (("/", "Quadro", "quadro", False), ("/tela/fechados", "Fechados", "fechados", False), ("/tela/maquinas", "Máquinas", "ativos", False),
         ("/tela/tarefas", "Tarefas", "tarefas", True), ("/tela/ajustes", "Ajustes", "ajustes", False))
DIAS = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo")
MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
SEM_RESPONSAVEL = "Inventário de Máquinas"
MOTIVOS = ("Peça", "Fornecedor", "Resposta de quem pediu", "Aprovação de compra", "Outro")
QUAIS = {"": "Todos", "meus": "Meus", "livres": "Sem responsável"}
trava = threading.Lock()


def _e(valor):
    return html.escape("" if valor is None else str(valor))


def _data(iso):
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return ""


def _dia(iso):
    """Data curta: 'Hoje, 14:20'."""
    try:
        quando = datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return ""
    dias = (datetime.now().date() - quando.date()).days
    dia = {0: "Hoje", 1: "Ontem"}.get(dias) or quando.strftime("%d/%m/%Y")
    return f"{dia}, {quando:%H:%M}"


def _tempo(minutos):
    if minutos is None:
        return "-"
    if minutos < 60:
        return f"{minutos:.0f} min"
    if minutos < 24 * 60:
        return f"{minutos / 60:.1f}".replace(".", ",").removesuffix(",0") + " h"
    return _quantos(int(minutos // 1440), "dia", "dias")


def _quantos(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


def _espera(iso):
    """Há quanto tempo o chamado foi aberto: '12 min', '3 h', '1 dia' ou 'agora'."""
    try:
        minutos = int((datetime.now() - datetime.fromisoformat(iso)).total_seconds() // 60)
    except (TypeError, ValueError):
        return "-"
    if minutos < 1:
        return "agora"
    if minutos < 60:
        return f"{minutos} min"
    return f"{minutos // 60} h" if minutos < 24 * 60 else _quantos(minutos // 1440, "dia", "dias")


# ---------- moldura ----------

def _feriado(dia, ajustes):
    nome = feriados.nome(dia, ajustes)
    return f", {_e(nome)}" if nome else ""


def _moldura(corpo, atual="", scripts=(), titulo=config.NOME, busca="", resumo="", classe="instalar"):
    """O título é igual em todas as telas: é por ele que o programa reconhece a própria janela."""
    ajustes = config.carregar()
    topo = rodape = ""
    if atual:
        eu = contas.atual()
        telas = "".join(
            f"<a class='vao' href='{destino}' title='{nome}'{' aria-current=page' if destino == atual else ''}>{'<i class=marca></i>' if destino == atual else ''}{icone(desenho)}<span>{nome}</span></a>"
            for destino, nome, desenho, so_admin in TELAS if not so_admin or eu["papel"] == contas.ADMIN)
        agora = datetime.now()
        topo = f"""<aside class='trilho' aria-label='Navegação'><a class='casa' href='/' title='{config.NOME}'>{LOGO}<span>{config.NOME}</span></a><nav>{telas}</nav>
<div class='pe'><button class='vao dispensa' id='b-atualizar'{'' if contas.e_local() else ' hidden'} title='Procurar versão nova' aria-label='Procurar versão nova'>{icone('atualizar')}<span>Procurar versão nova</span></button>
<a class='vao dispensa' href='{_e(_relatar())}' target='_blank' rel='noopener' title='Enviar relatório de problema' aria-label='Enviar relatório de problema'>{icone('enviar')}<span>Relatar problema</span></a>
<button class='vao modo' title='Claro ou escuro' aria-label='Trocar entre claro e escuro'>{icone('modo')}<span>Claro ou escuro</span></button>
<button class='vao' popovertarget='conta-menu' title='Conta de {_e(eu['nome'])}' aria-label='Conta de {_e(eu['nome'])}'>{icone('conta')}<span>{_e(eu['nome'])}</span></button>
<button class='vao' id='prender' aria-pressed='false' title='Deixar o menu aberto' aria-label='Deixar o menu aberto'>{icone('prender')}<span>Deixar aberto</span></button></div></aside>
<div class='conta-menu' id='conta-menu' popover><p><b>{_e(eu['nome'])}</b><span class='suave'>{contas.PAPEIS.get(eu['papel'], '')}</span></p><a href='/tela/ajustes#conta'>Minha conta e senha</a><form method='post' action='/ui/conta/sair'><button>Sair da conta</button></form></div>
<div class='palco'><header class='barra-topo'><div class='hoje'>{DIAS[agora.weekday()]}, {agora.day} de {MESES[agora.month - 1]}{_feriado(agora.date(), ajustes)}{f"<span>{resumo}</span>" if resumo else ''}</div>
<form class='busca-geral' action='/tela/busca' role='search'>{icone('buscar')}<input class='campo busca' type='search' name='q' value='{_e(busca)}' placeholder='Buscar chamado, pessoa ou máquina' aria-label='Buscar chamado, pessoa ou máquina'><kbd>Ctrl K</kbd></form>
<a class='btn forte' href='/?abrir=1'>{icone('mais')}Abrir chamado</a></header>"""
        corpo += "</div>"
        rodape = f"""<dialog id='d-atualizar'><h2>Atualizar</h2><p id='t-atualizar' role='status'></p>
<div class='barra' id='barra-atualizar' hidden><i style='width:0'></i></div>
<div class='botoes'><button class='btn' data-fechar>Fechar</button><button class='btn acao' id='instalar-versao' hidden>Atualizar agora</button></div></dialog>
{_novidades()}"""
    codigo = "".join(f"<script>{s}</script>\n" for s in (SCRIPT, *scripts))
    return f"""<!DOCTYPE html>
<html lang="pt-BR" data-cor="{_e(ajustes['cor'])}" data-modo="{_e(ajustes['modo']) if contas.e_local() else ''}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(titulo)}</title>
<link rel="icon" href="{FAVICON}">
<link rel="preload" href="/programa/fonte.woff2" as="font" type="font/woff2" crossorigin>
<script>{SCRIPT_MODO}</script>
<style>{ESTILO}</style>
</head>
<body{'' if atual else f' class="{classe}"'}>
{topo}{corpo}
{rodape}
{codigo}</body>
</html>"""


def _relatar():
    """Página de relatório no GitHub, que é público: só vão a versão do programa e a do Windows."""
    corpo = ("### O que aconteceu\n\n\n### Print\n<!-- Cole aqui com Ctrl+V. Esta página é pública: confira se o print não mostra nomes. -->\n\n\n"
             f"### Dados técnicos\n- Programa: {__version__}\n- Sistema: {platform.system()} {platform.release()} ({platform.version()})")
    return f"https://github.com/{atualizar.REPOSITORIO}/issues/new?labels=bug&title={quote(f'[{__version__}] ')}&body={quote(corpo)}"


def _novidades():
    if not programa.veio_de or not contas.e_local():
        return ""
    programa.veio_de = ""  # aparece uma vez só
    itens = "".join(f"<li>{_e(n)}</li>" for n in NOVIDADES)
    return (f"<dialog id='d-novidades'><h2>Atualizado para a {__version__}</h2><ul>{itens}</ul>"
            "<div class='botoes'><button class='btn acao' data-fechar>Entendi</button></div></dialog>")


def _aviso(texto, erro=False):
    """Aviso que entra pela lateral. 'texto' já vem escapado."""
    return (f"<div class='nota{' erro' if erro else ''}' role='{'alert' if erro else 'status'}'>{icone('alerta' if erro else 'certo')}<span>{texto}</span>"
            "<button type='button' aria-label='Fechar o aviso'>×</button></div>")


def _toco():
    """O canhoto azul das telas de entrada."""
    return f"<aside class='toco'>{LOGO}<b>Sistema de Chamados</b><span>Versão {__version__}</span></aside>"


def _porta(corpo):
    """A tela de entrada inteira: de um lado a hora e a linha do dia, do outro a ficha para entrar. Nada dos chamados aparece aqui."""
    agora = datetime.now()
    minuto = 100 * (agora.hour * 60 + agora.minute) / 1440
    horas = "".join(f"<span style='left:{100 * h / 24:.2f}%'>{h}h</span>" for h in range(0, 25, 4))
    ola = "Bom dia" if 5 <= agora.hour < 12 else "Boa tarde" if 12 <= agora.hour < 18 else "Boa noite"
    dia = f"{DIAS[agora.weekday()]}, {agora.day} de {MESES[agora.month - 1]}"
    return _moldura(f"""<div class='porta'><section class='mural' aria-hidden='true'><div class='casa'>{LOGO}<b>{config.NOME}</b></div>
<div class='hora-grande'><p>{ola}. Hoje é {dia[:1].lower() + dia[1:]}{_feriado(agora.date(), config.carregar())}.</p><time>{agora:%H:%M}</time></div><div class='dia-inteiro' style='--agora:{minuto:.2f}%'>{horas}<i></i></div></section>
<section class='ficha'><button class='modo' type='button' title='Claro ou escuro' aria-label='Trocar entre claro e escuro'>{icone('modo')}</button><main>{corpo}</main><footer>Versão {__version__}</footer></section></div>""", scripts=[SCRIPT_ENTRAR], classe="na-porta")


def _opcoes(opcoes, atual):
    return "".join(f"<option value='{_e(v)}'{' selected' if v == atual else ''}>{_e(t)}</option>" for v, t in opcoes.items())


# ---------- máquinas e problemas ----------

def _com_problemas(lista):
    """Junta a cada máquina os problemas de hoje e os que ainda não têm chamado."""
    limite = int(config.carregar()["dias_sem_contato"])
    for m in lista:
        m["problemas"] = regras.da_maquina(m, limite)
        m["novos"] = regras.sem_chamado(m["problemas"], m)
    return lista


def _nome_maquina(m):
    modelo = f"{m['fabricante']} {m['modelo']}".strip()
    return f"{m['nome']} ({modelo})" if m["nome"] else modelo


def _desta_maquina(lista):
    nome = socket.gethostname().lower()
    return next((m for m in lista if m["automatica"] and m["nome"].lower() == nome), None)


def _na_fila(lista):
    """Máquina com chamado aberto sai da fila. Se surgir outro problema nela, ele aparece no próprio chamado."""
    return [m for m in lista if m["novos"] and not m["chamado_pendente"]]


def _prioridade(problemas):
    return max((p["prioridade"] for p in problemas), key=regras.PESO.get)


def _curto(problema):
    return problema["texto"].split(". ")[0].rstrip(".")


def _botao_da_maquina(m, principal=""):
    """Um clique registra o chamado já com os problemas."""
    return (f"<form method='post' action='/ui/maquinas/abrir'><input type='hidden' name='maquina' value='{_e(m['identidade'])}'>"
            f"<button class='btn {principal}'>Abrir chamado</button></form>")


# ---------- quadro ----------

def _maquina_na_fila(m, desta):
    onde = ", ".join(x for x in ("Este computador" if m is desta else "", m["responsavel"], m["setor"]) if x)
    cheio = next((re.search(r"([\d.,]+)\s?%", p["texto"]) for p in m["novos"] if p["codigo"] == "disco"), None)
    medida = f"<div class='medida cheia'><i style='width:{min(100.0, float(cheio[1].replace(',', '.'))):.0f}%'></i></div>" if cheio else ""
    itens = "".join(f"<li>{_e(_curto(p))}</li>" for p in m["novos"])
    return (f"<article class='maquina achavel'><div class='cabeca'><div><h3>{_e(m['nome'] or m['modelo'])}</h3><div class='suave'>{_e(onde)}</div></div>{_botao_da_maquina(m)}</div>"
            f"<ul>{itens}</ul>{medida}</article>")


def _prioridade_escrita(c):
    return f"prioridade {NOMES_PRIORIDADE.get(c['prioridade'], c['prioridade']).lower()}"


def _sinal(prioridade):
    return f"<span class='sinal p-{_e(prioridade)}' aria-hidden='true'><i></i><i></i><i></i></span>"


def _linha_do_dia(chamados, foco):
    """Onde cada chamado vence no dia de hoje. Atrasados ficam antes da régua; os de outro dia, depois."""
    com_prazo = [(prazos.vence(c), c) for c in chamados if not prazos.pausa(c)]
    com_prazo = sorted(((v, c) for v, c in com_prazo if v), key=lambda p: p[0])
    if not com_prazo:
        return ""
    agora, (abre, fecha) = datetime.now(), prazos._expediente(config.carregar())

    def onde(quando):
        return max(0.0, min(100.0, 100 * (quando.hour * 60 + quando.minute - abre) / (fecha - abre)))

    def bilhete(c, v, n, estilo="", classe=""):
        estado = prazos.situacao(c)
        classes = " ".join(x for x in ("bilhete", "atrasado" if estado == "atrasado" else "perto" if estado == "perto" else "", "atual" if c is foco else "", classe) if x)
        dica = f"{c['titulo']}. {_prazo(c)[0]}"
        return f"<a class='{classes}' href='/?chamado={c['id']}' title='{_e(dica)}' aria-label='Chamado {c['id']}: {_e(dica)}' style='--n:{n};{estilo}'>{c['id']}</a>"
    tarde = [(v, c) for v, c in com_prazo if v < agora]
    depois = [(v, c) for v, c in com_prazo if v >= agora and v.date() > agora.date()]
    hoje, marcas, ultimo = [(v, c) for v, c in com_prazo if v >= agora and v.date() == agora.date()], "", {False: -99.0, True: -99.0}
    for n, (v, c) in enumerate(hoje):
        x = max(1.5, min(98.5, onde(v)))
        acima = x - ultimo[False] < 5  # dois na mesma hora: o segundo sobe
        ultimo[acima] = x
        marcas += bilhete(c, v, n, f"left:{x:.1f}%", "acima" if acima else "")
    passo = 60 if fecha - abre <= 660 else 120 if fecha - abre <= 960 else 180
    horas = "".join(f"<span class='hora{' fim' if m == fecha else ''}' style='left:{100 * (m - abre) / (fecha - abre):.2f}%'>{m // 60}h</span>" for m in range(abre, fecha + 1, passo))

    def grupo(nome, lista, classe=""):
        mais = f"<span class='suave'>+{len(lista) - 4}</span>" if len(lista) > 4 else ""
        return f"<div class='fora-hoje {classe}'><span>{nome}</span><div>{''.join(bilhete(c, v, n) for n, (v, c) in enumerate(lista[:4]))}{mais}</div></div>" if lista else "<span></span>"
    return (f"<section class='dia' aria-label='Quando cada chamado vence hoje'>{grupo('Atrasados', tarde, 'tarde')}"
            f"<div class='regua' data-abre='{abre}' data-fecha='{fecha}' style='--agora:{onde(agora):.2f}%'>{horas}<i class='agora' data-hora='{agora:%H:%M}'></i>{marcas}</div>{grupo('Outro dia', depois)}</section>")


def _prazo_no_canhoto(c):
    """Quanto do prazo já passou, em barra, com o texto embaixo."""
    texto, atrasado = _prazo(c)
    if not texto:
        return "<div class='prazo'><span class='suave'>Sem prazo para esta prioridade</span></div>"
    pausa = prazos.pausa(c)
    ate = datetime.fromisoformat(pausa["de"] if pausa else c["fechado_em"]) if pausa or c["fechado_em"] else datetime.now()
    comeco, fim = prazos.comeco(c), prazos.vence(c, agora=ate)
    usado = 100 if atrasado else max(2, min(100, 100 * (ate - comeco) / max(fim - comeco, timedelta(minutes=1))))
    classe = "atrasado" if atrasado else {"perto": "perto", "parado": "parado"}.get(prazos.situacao(c), "")
    return f"<div class='prazo {classe}'><div class='medida' role='img' aria-label='{usado:.0f}% do prazo usado'><i style='width:{usado:.0f}%'></i></div><b>{texto}</b></div>"


def _prazo(c):
    """(texto, atrasado) do prazo de um chamado, ou ('', False)."""
    como, fim = prazos.situacao(c), prazos.vence(c)
    if not como:
        return "", False
    if c["status"] == "fechado":
        return ("Fechado depois do prazo", True) if como == "atrasado" else ("Fechado no prazo", False)
    if como == "parado":
        return "Prazo parado", False
    distancia = _tempo(abs((fim - datetime.now()).total_seconds()) / 60)
    if como == "atrasado":
        return f"Atrasado há {distancia}", True
    dia = {0: "hoje", 1: "amanhã"}.get((fim.date() - datetime.now().date()).days) or f"em {fim:%d/%m}"
    return f"Vence {dia} às {fim:%H:%M}", False


def _item(c, por_codigo, novo=None, escolhido=None):
    """Linha de um chamado na lista. A linha toda abre o chamado no destaque; o botão age direto."""
    m = por_codigo.get(c["maquina"])
    extra = len(m["novos"]) if m and m["chamado_pendente"] == c["id"] else 0
    aviso = f"<p class='novo-problema'>{_quantos(extra, 'problema novo', 'problemas novos')} nesta máquina</p>" if extra else ""
    if c["status"] == "aberto":
        quem, botao = c["solicitante"] + (f", para {c['tecnico']}" if c["tecnico"] else ""), f"<form class='rapido' method='post' action='/ui/chamados/{c['id']}/atender'><div><button class='btn'>Atender</button></div></form>"
    else:
        parado = prazos.pausa(c)
        quem, botao = (f"{c['tecnico']}, aguardando: {parado['motivo']}" if parado else f"{c['tecnico']} atendendo"), f"<div class='rapido'><div><a class='btn' href='/?chamado={c['id']}'>Fechar chamado</a></div></div>"
    classes = "vaga achavel" + (" chegou" if c["id"] == novo else "") + (" escolhido" if c["id"] == escolhido else "")
    prazo, atrasado = _prazo(c)
    if prazo:
        prazo = f"<p class='{'alta' if atrasado else 'perto' if prazos.situacao(c) == 'perto' else 'suave'}'>{prazo}</p>"
    return (f"<article class='{classes}' id='chamado-{c['id']}'>{_sinal(c['prioridade'])}<div><h3><a href='/?chamado={c['id']}'{' aria-current=true' if c['id'] == escolhido else ''}>{_e(c['titulo'])}</a></h3>"
            f"<p class='suave'>{_e(quem)}. Chamado {c['id']}<span class='so-leitor'>, {_prioridade_escrita(c)}</span></p>{prazo}{aviso}</div><time>{_espera(c['aberto_em'])}</time>{botao}</article>")


def _o_que_fazer(descricao):
    """Separa o que a pessoa escreveu dos problemas do inventário, que viram uma lista."""
    problemas = re.findall(r"^• (.+?)\.?\n\s+O que fazer: (.+)$", descricao, re.MULTILINE)
    escrito = re.sub(r"^• .+\n\s+O que fazer: .+$|^Problemas encontrados pelo Inventário de Máquinas:$|^Última leitura da máquina: .+$", "", descricao, flags=re.MULTILINE)
    return re.sub(r"\n{3,}", "\n\n", escrito).strip() if problemas else descricao, problemas


def _anotacoes(notas):
    return "<ul class='anotacoes'>" + "".join(f"<li><span class='suave'>{_e(n['autor'])}, {_dia(n['criado_em'])}</span>{_e(n['texto'])}</li>" for n in notas) + "</ul>"


def _prints(anexos):
    return "<div class='prints'>" + "".join(
        f"<a href='/ui/anexos/{a['id']}' target='_blank' rel='noopener'><img src='/ui/anexos/{a['id']}' alt='{_e(a['nome'])}, {_dia(a['criado_em'])}'></a>" for a in anexos) + "</div>"


def _previsto(iso):
    return f"{date.fromisoformat(iso):%d/%m}" if iso else ""


def _parado(c, pausa):
    """Por que o prazo está parado, com o botão que faz voltar a contar."""
    previsto = f", previsto para {_previsto(pausa['previsao'])}" if pausa["previsao"] else ""
    return (f"<div class='fora parado'><p><b>Aguardando: {_e(pausa['motivo'])}</b><br>Desde {_dia(pausa['de']).lower()}{previsto}. O prazo está parado.</p>"
            f"<form method='post' action='/ui/chamados/{c['id']}/retomar'><button class='btn'>Voltar a contar o prazo</button></form></div>")


def _form_pausar(c, aqui):
    motivos = "".join(f"<label class='marcar'><input type='radio' name='motivo' value='{m}'{' checked' if not n else ''}> {m}</label>" for n, m in enumerate(MOTIVOS))
    return (f"<form method='post' action='/ui/chamados/{c['id']}/pausar'><fieldset class='motivos'><legend>O que o chamado está esperando?</legend>{motivos}</fieldset>"
            f"<label>Detalhe (opcional)<input class='campo' name='detalhe' maxlength='200' placeholder='Ex.: SSD de 480 GB, pedido 1234'></label>"
            f"<label>Previsão (opcional)<input class='campo curta-data' type='date' name='previsao' min='{date.today().isoformat()}'><span class='suave'>No dia, o programa avisa ao lado do relógio.</span></label>"
            f"<div class='botoes'><button class='btn acao grande'>Parar o prazo</button><a class='btn grande' href='{aqui}'>Cancelar</a></div></form>")


def _form_passar(c, aqui, tecnicos):
    nomes = [n for n in tecnicos if n != c["tecnico"]]
    ninguem = "<option value=''>Ninguém, volta para a fila</option>" if c["tecnico"] and c["status"] == "aberto" else ""
    return (f"<form method='post' action='/ui/chamados/{c['id']}/passar'><label>Passar para<select class='campo' name='tecnico'>{_opcoes({n: n for n in nomes}, '')}{ninguem}</select></label>"
            f"<label>Recado (opcional)<textarea class='campo' name='recado' maxlength='1000' placeholder='O que já foi feito e o que falta'></textarea></label>"
            f"<div class='botoes'><button class='btn acao grande'>Passar chamado</button><a class='btn grande' href='{aqui}'>Cancelar</a></div></form>")


def _pecas_usadas(pecas):
    """Peças do estoque que saem quando o chamado fecha. Só aparece se há peças cadastradas no Inventário."""
    if not pecas:
        return ""
    opcoes = "".join(f"<option value='{p['id']}'{'' if p['quantidade'] > 0 else ' disabled'}>{_e(p['nome'])} ({p['quantidade'] if p['quantidade'] > 0 else 'sem'} no estoque)</option>" for p in pecas)
    return (f"<fieldset class='pecas'><legend>Peças usadas (opcional)</legend><div class='em-linha'><select class='campo' name='peca' aria-label='Peça'><option value=''>Nenhuma</option>{opcoes}</select>"
            "<input class='campo curto' type='number' name='quantidade' min='1' max='9999' value='1' aria-label='Quantidade'></div><button type='button' class='btn' id='mais-peca'>Usar mais uma peça</button></fieldset>")


def _destaque(c, por_codigo, acao, mais_urgente, tecnico, notas=(), anexos=(), prontas=(), tecnicos=(), pecas=()):
    m = por_codigo.get(c["maquina"])
    escrito, problemas = _o_que_fazer(c["descricao"])
    fechado, atendendo = c["status"] == "fechado", c["status"] == "em_atendimento"
    alta = f"<span class='prioridade {'alta' if c['prioridade'] == 'alta' else 'suave'}'>{_sinal(c['prioridade'])}{_prioridade_escrita(c).capitalize()}</span>"
    pausa = prazos.pausa(c)
    selo = f"<b>{_e(c['tecnico'])} está {'aguardando' if pausa else 'atendendo'}</b>" if atendendo else "<b>Fechado</b>" if fechado else f"<b>Separado para {_e(c['tecnico'])}</b>" if c["tecnico"] else ""
    linhas = [("Solicitante", _e(c["solicitante"]), "")]
    if m:
        linhas.append(("Máquina", _e(_nome_maquina(m)) + (f", nº de série {_e(m['serie'])}" if m["serie"] else ""), ""))
    linhas.append(("Categoria", _e(c["categoria"]), ""))
    if escrito:
        linhas.append(("Descrição", _e(escrito), " class='texto'"))
    if problemas:
        linhas.append(("O que fazer", "<ul>" + "".join(f"<li><b>{_e(p)}:</b> {_e(f)}</li>" for p, f in problemas) + "</ul>", ""))
    if fechado:
        linhas += [("O que foi feito", _e(c["solucao"]), " class='texto'"), ("Fechado em", _data(c["fechado_em"]) + (f", por {_e(c['tecnico'])}" if c["tecnico"] else ""), "")]
    if fechado and c["nota"]:
        linhas.append(("Avaliação", f"Nota {c['nota']} de 5, de quem pediu", ""))
    if anexos:
        linhas.append(("Prints", _prints(anexos), ""))
    if notas:
        linhas.append(("Anotações", _anotacoes(notas), ""))
    detalhes = "".join(f"<dt>{t}</dt><dd{classe}>{v}</dd>" for t, v, classe in linhas)
    if fechado:
        relogio = ("Resolvido em", _tempo(relatorio.minutos_entre(c["aberto_em"], c["fechado_em"])))
    else:
        espera = _espera(c["aberto_em"])
        relogio = ("Aberto" if espera == "agora" else "Aberto há" if atendendo else "Esperando há", espera)
    fora = ""
    if m and m["novos"] and m["chamado_pendente"] == c["id"]:
        fora = (f"<div class='fora'><p><b>{_quantos(len(m['novos']), 'problema novo', 'problemas novos')} nesta máquina:</b> {_e('; '.join(map(_curto, m['novos'])))}</p>"
                f"<form method='post' action='/ui/chamados/{c['id']}/incluir'><button class='btn'>Incluir neste chamado</button></form></div>")
    if pausa:
        fora = _parado(c, pausa) + fora
    voltar = "<a class='btn grande' href='/'>Voltar ao mais urgente</a>" if mais_urgente and mais_urgente["id"] != c["id"] else ""
    if fechado and not voltar:
        voltar = "<a class='btn grande' href='/'>Voltar ao quadro</a>"
    aqui = f"/?chamado={c['id']}"
    extras = f"<p class='extras'><a href='{aqui}&acao=anotar'>Anotar ou anexar print</a><a href='{aqui}&acao=corrigir'>Corrigir chamado</a>"
    if not fechado:
        extras += ("" if pausa else f"<a href='{aqui}&acao=pausar'>Aguardar peça ou resposta</a>") + (f"<a href='{aqui}&acao=passar'>Passar para outro técnico</a>" if len(tecnicos) > 1 else "")
    extras += "</p>"
    if acao == "anotar":
        extras = ""
        acoes = (f"<form method='post' action='/ui/chamados/{c['id']}/anotar' enctype='multipart/form-data' id='anotar'><label>Anotação<textarea class='campo' name='texto' maxlength='5000' autofocus "
                 f"placeholder='Ex.: peça pedida, chega na quinta'></textarea></label><label>Print (opcional)<input class='campo' type='file' name='imagem' id='imagem' accept='image/png,image/jpeg,image/gif,image/webp'>"
                 f"<span class='suave' id='colar'>Para usar um print que você acabou de tirar, aperte Ctrl+V aqui.</span></label>"
                 f"<div class='botoes'><button class='btn acao grande'>Salvar anotação</button><a class='btn grande' href='{aqui}'>Cancelar</a></div></form>")
    elif acao == "pausar" and not fechado and not pausa:
        extras, acoes = "", _form_pausar(c, aqui)
    elif acao == "passar" and not fechado and len(tecnicos) > 1:
        extras, acoes = "", _form_passar(c, aqui, tecnicos)
    elif fechado:
        acoes = (f"<form method='post' action='/ui/chamados/{c['id']}/reabrir'><div class='botoes'>{voltar}"
                 f"<button class='btn grande'>Reabrir chamado</button></div></form>")
    elif atendendo or acao == "fechar":
        sugestoes = ""
        if prontas:
            itens = "".join(f"<button type='button' class='solucao' data-solucao='{_e(texto)}'>{_e(texto)}<span class='suave'>Do chamado {numero}</span></button>" for texto, numero in prontas)
            sugestoes = f"<div class='solucoes'><b>Já resolveu chamados parecidos</b>{itens}</div>"
        cancelar = voltar if atendendo else f"<a class='btn grande' href='{aqui}'>Cancelar</a>"
        acoes = (f"<form method='post' action='/ui/chamados/{c['id']}/fechar'><label>O que foi feito<textarea class='campo' name='solucao' placeholder='Ex.: limpeza do disco, 40 GB liberados' "
                 f"required minlength='3'{' autofocus' if acao == 'fechar' else ''}></textarea></label>{sugestoes}{_pecas_usadas(pecas)}<div class='botoes'><button class='btn acao grande'>Fechar chamado</button>{cancelar}</div></form>")
    else:
        acoes = (f"<form method='post' action='/ui/chamados/{c['id']}/atender'><div class='botoes'><button class='btn acao grande' title='Atender como {_e(tecnico)}'>Atender</button>"
                 f"<a class='btn grande' href='{aqui}&acao=fechar'>Fechar chamado</a>{voltar}</div></form>")
    return f"""<div class='sombra'><section class='foco' id='destaque' data-chamado='{c['id']}'><div class='miolo'><div><div class='selos'>{selo}{alta}</div><h1>{_e(c['titulo'])}</h1></div><dl>{detalhes}</dl>{fora}{acoes}{extras}</div>
<aside class='canhoto'><div class='relogio'>{relogio[0]}<b>{relogio[1]}</b></div>{_prazo_no_canhoto(c)}<div class='numero'>Chamado <b>{c['id']}</b></div></aside></section></div>"""


def _escolha_maquina(maquinas, escolhida, desta):
    """Campo do formulário. Só aparece depois que o inventário mandou alguma máquina."""
    if not maquinas:
        return ""
    opcoes = "".join(f"<option value='{_e(m['identidade'])}'{' selected' if m['identidade'] == escolhida else ''}>"
                     f"{'Este computador: ' if m is desta else ''}{_e(_nome_maquina(m))}</option>" for m in sorted(maquinas, key=lambda m: m is not desta))
    dados = {m["identidade"]: {"responsavel": m["responsavel"], "pendente": m["chamado_pendente"], "problemas": [
        {"codigo": p["codigo"], "texto": p["texto"], "chamado": m["problemas_em_chamado"].get(p["codigo"])} for p in m["problemas"]]} for m in maquinas}
    seguro = json.dumps(dados, ensure_ascii=False).replace("<", "\\u003c")
    return (f"<label>Máquina (opcional)<select class='campo' name='maquina' id='maquina'><option value=''>Nenhuma</option>{opcoes}</select></label>"
            "<p class='nota' id='ja-tem' hidden>Esta máquina já tem chamado aberto. <a id='ja-tem-link' href='/'></a></p>"
            f"<div class='problemas' id='problemas' hidden></div><script type='application/json' id='dados-maquinas'>{seguro}</script>")


def _gaveta_abrir(maquinas, escolhida, desta, tecnicos=()):
    responsavel = f"<label>Responsável<select class='campo' name='tecnico'><option value=''>Quem atender primeiro</option>{_opcoes({n: n for n in tecnicos}, '')}</select></label>" if len(tecnicos) > 1 else ""
    return f"""<div class='veu'></div><aside class='gaveta'><header><h2>Abrir chamado</h2><a class='btn fechar' href='/'>Cancelar</a></header><form method='post' action='/ui/chamados'>{_escolha_maquina(maquinas, escolhida, desta)}
<label>Título<input class='campo' id='titulo' name='titulo' minlength='3' maxlength='120' required placeholder='Ex.: Impressora não imprime'></label>
<label>Descrição<textarea class='campo' id='descricao' name='descricao' minlength='3' required placeholder='O que está acontecendo?'></textarea></label>
<label>Solicitante<input class='campo' id='solicitante' name='solicitante' required minlength='2' placeholder='Nome e setor'></label>
<label>Prioridade<select class='campo' name='prioridade'><option value=''>Automática</option>{_opcoes(NOMES_PRIORIDADE, '')}</select></label>
<label>Categoria<select class='campo' name='categoria'><option value=''>Automática</option>{_opcoes({n: n for n in categorias.lista()}, '')}</select></label>{responsavel}
<button class='btn acao grande'>Abrir chamado</button></form></aside>"""


def _gaveta_corrigir(c, conhecidas, tecnicos):
    nomes = {n: n for n in dict.fromkeys([*categorias.lista(), c["categoria"]])}
    tecnico = (f"<label>Quem atende<select class='campo' name='tecnico'>{_opcoes({n: n for n in dict.fromkeys([c['tecnico'], *tecnicos])}, c['tecnico'])}</select></label>"
               if c["status"] == "em_atendimento" and tecnicos else "")
    maquinas = {"": "Nenhuma", **{m["identidade"]: _nome_maquina(m) for m in conhecidas if m["na_lista"] or m["identidade"] == c["maquina"]}}
    maquina = f"<label>Máquina<select class='campo' name='maquina'>{_opcoes(maquinas, c['maquina'] or '')}</select></label>" if len(maquinas) > 1 else ""
    solucao = f"<label>O que foi feito<textarea class='campo' name='solucao' minlength='3' required>{_e(c['solucao'])}</textarea></label>" if c["status"] == "fechado" else ""
    return f"""<div class='veu'></div><aside class='gaveta'><header><h2>Corrigir chamado {c['id']}</h2><a class='btn fechar' href='/?chamado={c['id']}'>Cancelar</a></header><form method='post' action='/ui/chamados/{c['id']}/corrigir'>
<label>Título<input class='campo' name='titulo' minlength='3' maxlength='120' required value='{_e(c['titulo'])}'></label>
<label>Descrição<textarea class='campo alta-caixa' name='descricao' minlength='3' required>{_e(c['descricao'])}</textarea></label>
<label>Solicitante<input class='campo' name='solicitante' required minlength='2' value='{_e(c['solicitante'])}'></label>{maquina}
<label>Prioridade<select class='campo' name='prioridade'>{_opcoes(NOMES_PRIORIDADE, c['prioridade'])}</select></label>
<label>Categoria<select class='campo' name='categoria'>{_opcoes(nomes, c['categoria'])}</select></label>{tecnico}{solucao}
<button class='btn acao grande'>Salvar correção</button></form></aside>"""


def pagina(todos, conhecidas, erro=None, chamado=None, novo=None, fechou=None, abrir=False, maquina=None, acao="", extras=None, tecnicos=(), quais=""):
    """O quadro. 'conhecidas' inclui as máquinas que já saíram do inventário, porque os chamados delas continuam."""
    por_codigo = {m["identidade"]: m for m in _com_problemas(conhecidas)}
    maquinas = [m for m in conhecidas if m["na_lista"]]
    desta, fila = _desta_maquina(maquinas), _na_fila(maquinas)
    fila.sort(key=lambda m: (m is not desta, -regras.PESO[_prioridade(m["novos"])]))
    ordem = sorted(todos, key=lambda c: (-regras.PESO.get(c["prioridade"], 0), c["aberto_em"], c["id"]))  # mais grave primeiro; no empate, quem espera há mais tempo
    eu = contas.atual()["nome"]
    de_quem = {"": lambda c: True, "meus": lambda c: c["tecnico"] == eu, "livres": lambda c: not c["tecnico"]}
    quais = quais if quais in QUAIS and len(tecnicos) > 1 else ""
    em_aberto = [c for c in ordem if c["status"] != "fechado"]
    contagem = {k: sum(map(f, em_aberto)) for k, f in de_quem.items()}
    em_aberto = list(filter(de_quem[quais], em_aberto))
    parados = [c for c in em_aberto if prazos.pausa(c)]
    abertos, atendendo = ([c for c in em_aberto if c["status"] == s and c not in parados] for s in ("aberto", "em_atendimento"))
    mais_urgente = next(iter(abertos + atendendo + parados), None)
    foco = next((c for c in todos if c["id"] == chamado), None) or mais_urgente
    ids = {c["id"] for c in todos}
    aviso = (_aviso(_e(erro), True) if erro else _aviso(f"Chamado {novo} aberto.") if novo in ids
             else _aviso(f"Chamado {fechou} fechado. <a href='/tela/fechados'>Ver os fechados</a>") if fechou in ids else "")
    notas, anexos = extras(foco["id"]) if foco and extras else ((), ())
    destaque = _destaque(foco, por_codigo, acao, mais_urgente, contas.atual()["nome"], notas, anexos, solucoes.parecidas(foco, todos),
                        tecnicos, estoque.pecas() if foco["status"] == "em_atendimento" or acao == "fechar" else ()) if foco else (
        "<div class='sombra'><section class='foco vazia' id='destaque'><div><h1>" + ("Nenhum chamado nesta escolha" if quais else "Nenhum chamado aberto") + "</h1><p>" + ("Troque para Todos, no alto da lista, para ver os outros." if quais else "Escolha uma máquina da fila ao lado para abrir um chamado." if fila else "Quando alguém precisar de ajuda, clique em Abrir chamado.") + "</p></div></section></div>")

    escolhido = foco["id"] if foco else None

    def lista(nome, chamados):
        return f"<section class='linhas'><h2>{nome} <span>{len(chamados)}</span></h2>{''.join(_item(c, por_codigo, novo, escolhido).replace(' id=', f' style=--n:{n} id=', 1) for n, c in enumerate(chamados))}</section>" if chamados else ""
    vazio = ("Nenhuma máquina com problema sem chamado." if maquinas else
             "Os problemas aparecem aqui sozinhos quando o Inventário de Máquinas 1.7.0 ou mais novo roda neste computador.")
    filtro = ("<nav class='filtros' aria-label='Quais chamados mostrar'>" + "".join(f"<a class='filtro' href='/?de={k or 'todos'}'{' aria-current=true' if k == quais else ''}>{nome} {contagem[k]}</a>" for k, nome in QUAIS.items()) + "</nav>") if len(tecnicos) > 1 else ""
    atrasados = sum(prazos.situacao(c) == "atrasado" for c in abertos + atendendo)
    resumo = f"{len(abertos)} esperando, {len(atendendo)} em atendimento" + (f", {len(parados)} aguardando" if parados else "") + (f", <b class='alta'>{_quantos(atrasados, 'atrasado', 'atrasados')}</b>" if atrasados else "")
    corpo = f"""{_linha_do_dia(abertos + atendendo, foco)}<main class='tela quadro' data-ao-vivo><div class='lista'>{filtro}{lista('Abertos, esperando atendimento', abertos)}{lista('Em atendimento', atendendo)}{lista('Aguardando, com o prazo parado', parados)}<p class='nada suave' hidden>Nada nesta tela. Aperte Enter para procurar em tudo.</p>
<section class='lado-fila'><h2>Fila de problemas</h2><p>{_quantos(len(fila), 'máquina', 'máquinas') + ' sem chamado' if fila else vazio}</p>{''.join(_maquina_na_fila(m, desta) for m in fila)}</section></div>
<div class='trabalho'>{destaque}</div></main><div class='avisos'>{aviso}</div>"""
    if abrir or maquina:
        corpo += _gaveta_abrir(maquinas, maquina, desta, tecnicos)
    elif acao == "corrigir" and foco:
        corpo += _gaveta_corrigir(foco, conhecidas, tecnicos)
    return _moldura(corpo, "/", [SCRIPT_BUSCA, SCRIPT_FORMULARIO, SCRIPT_ANOTAR], resumo=resumo)


# ---------- Fechados, Máquinas e Busca ----------

def _item_fechado(c):
    tecnico, tarde = _e(c["tecnico"] or "Sem técnico"), prazos.situacao(c) == "atrasado"
    nota = f"<span class='nota-dada' title='Nota de quem pediu'>{c['nota']} de 5</span>" if c["nota"] else ""
    return (f"<article class='resolvido achavel'><div class='quanto{' tarde' if tarde else ''}'>{_tempo(relatorio.minutos_entre(c['aberto_em'], c['fechado_em']))}<small>{'depois do prazo' if tarde else 'para resolver'}</small></div>"
            f"<div><h3><a href='/?chamado={c['id']}'>{_e(c['titulo'])}</a></h3><p>{_e(c['solucao'])}</p><p class='suave'>{_e(c['solicitante'])}. Chamado {c['id']}, {_prioridade_escrita(c)}, {_e(c['categoria'].lower())}</p></div>"
            f"<div class='quando'>{tecnico}<span class='suave'>às {c['fechado_em'][11:16]}</span>{nota}</div></article>")


def _so_fechados(todos):
    return sorted((c for c in todos if c["status"] == "fechado"), key=lambda c: c["fechado_em"], reverse=True)


DIAS_DO_GRAFICO = 30


def _por_dia(fechados):
    """Quantos fecharam em cada um dos últimos 30 dias, separando os que passaram do prazo."""
    hoje = datetime.now().date()
    dias = [hoje - timedelta(days=n) for n in range(DIAS_DO_GRAFICO - 1, -1, -1)]
    contagem = {d: [0, 0] for d in dias}
    for c in fechados:
        dia = datetime.fromisoformat(c["fechado_em"]).date()
        if dia in contagem:
            contagem[dia][prazos.situacao(c) == "atrasado"] += 1
    topo = max(sum(v) for v in contagem.values()) or 1
    colunas = ""
    for n, (dia, (bem, tarde)) in enumerate(contagem.items()):
        total = bem + tarde
        dica = f"{dia:%d/%m}: {_quantos(total, 'fechado', 'fechados')}" + (f", {tarde} depois do prazo" if tarde else "")
        barras = "".join(f"<i class='{classe}' style='height:{100 * valor / topo:.1f}%'></i>" for classe, valor in (("tarde", tarde), ("bem", bem)) if valor)
        rotulo = f"<small>{dia:%d/%m}</small>" if n in (0, 10, 20) else "<small class='fim'>hoje</small>" if n == DIAS_DO_GRAFICO - 1 else ""
        colunas += f"<div class='coluna{' folga' if dia.weekday() > 4 else ''}' style='--n:{n}' tabindex='{0 if total else -1}' data-dica='{dica}' aria-label='{dica}'>{barras}{rotulo}</div>"
    return f"<figure class='por-dia'><figcaption><h2>Fechados por dia</h2><span class='suave'>Últimos {DIAS_DO_GRAFICO} dias. Mais alto: {_quantos(topo, 'chamado', 'chamados') if fechados else 'nenhum'}</span></figcaption><div class='colunas'>{colunas}</div></figure>"


def _anel(parte, total, nome, embaixo):
    """Anel de proporção. O número vai no meio e a conta, embaixo."""
    pct = round(100 * parte / total) if total else 0
    return (f"<div class='anel'><svg viewBox='0 0 120 120' role='img' aria-label='{nome}: {pct}%'><circle class='fundo' cx='60' cy='60' r='50'/>"
            f"<circle class='parte' cx='60' cy='60' r='50' pathLength='100' stroke-dasharray='{pct} 100'/></svg><b>{f'{pct}%' if total else '-'}</b><div><h2>{nome}</h2><span class='suave'>{embaixo}</span></div></div>")


def _barras(itens):
    """Barras deitadas, da maior para a menor."""
    topo = max((n for _, n in itens), default=0) or 1
    return "".join(f"<div class='deitada' style='--n:{k}'><span>{_e(nome)}</span><b>{n}</b><div class='medida'><i style='width:{100 * n / topo:.0f}%'></i></div></div>" for k, (nome, n) in enumerate(itens))


def _exportar(todos):
    meses = "".join(f"<option value='{m}'>{planilha.nome_do_mes(m)}</option>" for m in planilha.meses(todos))
    if not meses:
        return "", ""
    return ("<button class='btn' type='button' data-abrir='d-exportar'>" + icone("baixar") + "Exportar</button>",
            f"""<dialog id='d-exportar'><h2>Exportar</h2><form class='excel' action='/tela/relatorio.xlsx' data-baixa>
<fieldset class='motivos'><legend>O que você precisa?</legend><label class='marcar'><input type='radio' name='formato' value='/tela/relatorio.pdf' checked><span>Resumo do mês em PDF<small>Uma página para a chefia: números, máquinas críticas e o que comprar</small></span></label>
<label class='marcar'><input type='radio' name='formato' value='/tela/relatorio.xlsx'><span>Lista em Excel<small>Todos os chamados, com solução, prazo e nota</small></span></label></fieldset>
<label>Mês<select class='campo' name='mes'>{meses}<option value='' disabled>Todo o período, só em Excel</option></select></label>
<div class='andamento' hidden><div class='barra'><i style='width:0'></i></div><p role='status'></p></div>
<div class='botoes'><button class='btn' type='button' data-fechar>Fechar</button><button class='btn acao'>Baixar</button></div></form></dialog>""")


def _nome_do_dia(data):
    dias = (datetime.now().date() - data).days
    return {0: "Hoje", 1: "Ontem"}.get(dias) or f"{DIAS[data.weekday()]}, {data.day} de {MESES[data.month - 1]}" + (f" de {data.year}" if data.year != datetime.now().year else "")


def pagina_fechados(todos):
    fechados = _so_fechados(todos)
    botao, janela = _exportar(todos)
    if not fechados:
        lado = f"<aside class='lado'><div><h2>Chamados por categoria</h2>{_barras(Counter(c['categoria'] for c in todos).most_common())}</div></aside>" if todos else ""
        corpo = f"""<main class='tela{' com-lado resultado' if lado else ''}'><div class='trabalho'><div class='topo'><h1>Chamados fechados</h1>{botao}</div><p>Nenhum chamado fechado ainda. Eles vêm para cá quando você clica em Fechar chamado.</p></div>{lado}</main>{janela}"""
        return _moldura(corpo, "/tela/fechados", [SCRIPT_BUSCA, SCRIPT_GRAFICOS])
    grupos = {}
    for c in fechados:
        grupos.setdefault(datetime.fromisoformat(c["fechado_em"]).date(), []).append(c)
    lista = "".join(f"<section class='dia-fechado'><h2>{_nome_do_dia(dia)} <span>{len(cs)}</span></h2><div>{''.join(map(_item_fechado, cs))}</div></section>" for dia, cs in grupos.items())
    com_prazo = [c for c in fechados if prazos.situacao(c)]
    no_prazo = sum(prazos.situacao(c) == "no prazo" for c in com_prazo)
    notas = [c["nota"] for c in fechados if c["nota"]]
    nota = (f"<div class='relogio'>Nota média<b>{sum(notas) / len(notas):.1f}</b></div>".replace(".", ",") + f"<span class='suave'>de {_quantos(len(notas), 'avaliação', 'avaliações')}</span>") if notas else ""
    corpo = f"""<main class='tela com-lado resultado'><div class='trabalho'><div class='topo'><div><h1>Chamados fechados</h1><p class='suave'>{_quantos(len(fechados), 'chamado', 'chamados')} desde o começo</p></div>{botao}</div>
{_por_dia(fechados)}{lista}<p class='nada suave' hidden>Nenhum fechado com esse texto. Aperte Enter para procurar em tudo.</p></div>
<aside class='lado'><div><div class='relogio'>Tempo médio até resolver<b>{_tempo(relatorio.gerar(todos)['tempo_medio_resolucao_min'])}</b></div></div>
{_anel(no_prazo, len(com_prazo), 'Fechados no prazo', f'{no_prazo} de {len(com_prazo)}')}{f"<div>{nota}</div>" if nota else ""}
<div><h2>Chamados por categoria</h2>{_barras(Counter(c['categoria'] for c in todos).most_common())}</div>
<div><h2>Fechados por prioridade</h2>{_barras([(n, sum(c['prioridade'] == k for c in fechados)) for k, n in NOMES_PRIORIDADE.items()])}</div></aside></main>{janela}"""
    return _moldura(corpo, "/tela/fechados", [SCRIPT_BUSCA, SCRIPT_GRAFICOS])


def _linha_maquina(m, desta):
    itens = "".join(f"<li>{_e(p['texto'])}</li>" for p in m["problemas"])
    problemas = f"<ul>{itens}</ul>" if itens else "<span class='suave'>Nenhum problema</span>"
    if m["chamado_pendente"]:
        situacao, botao = "chamado", f"<a class='btn' href='/?chamado={m['chamado_pendente']}'>Ver chamado {m['chamado_pendente']}</a>"
        if itens and not m["novos"]:
            problemas += f"<small>Já no chamado {m['chamado_pendente']}</small>"
    elif m["novos"]:
        situacao, botao, problemas = "fila", _botao_da_maquina(m, "acao"), f"<div class='na-fila'>{problemas}</div>"
    else:
        situacao, botao = "ok", f"<a class='btn' href='/?maquina={quote(m['identidade'])}'>Abrir chamado</a>"
        if itens:  # o chamado já fechou, mas a máquina ainda não foi lida de novo
            problemas += "<small>Chamado já fechado. Some na próxima leitura, se foi resolvido</small>"
    cheio = next((re.search(r"([\d.,]+)\s?%", p["texto"]) for p in m["problemas"] if p["codigo"] == "disco"), None)
    if cheio:
        problemas += f"<div class='medida cheia'><i style='width:{min(100.0, float(cheio[1].replace(',', '.'))):.0f}%'></i></div>"
    tipo = _e(m["tipo"]) + (", este computador" if m is desta else "")
    return situacao, (f"<article class='aparelho achavel' data-situacao='{situacao}'><div><h3>{_e(m['nome'] or m['modelo'])}</h3><small>{tipo}</small></div>"
                      f"<div>{_e(m['fabricante'])} {_e(m['modelo'])}<small>{_e(m['serie'] or 'Sem nº de série')}</small></div><div>{_e(m['responsavel'] or '-')}<small>{_e(m['setor'])}</small></div>"
                      f"<div class='tem'>{problemas}</div><div class='fazer'>{botao}</div></article>")


GRUPOS = (("fila", "Na fila, sem chamado"), ("chamado", "Com chamado aberto"), ("ok", "Sem pendência"))


def _lista_maquinas(maquinas):
    """Separadas pelo que falta fazer em cada uma."""
    desta, linhas = _desta_maquina(maquinas), {}
    for m in maquinas:
        situacao, linha = _linha_maquina(m, desta)
        linhas.setdefault(situacao, []).append(linha)
    return "".join(f"<section class='grupo'><h2>{nome} <span>{len(linhas[s])}</span></h2>{''.join(linhas[s])}</section>" for s, nome in GRUPOS if s in linhas)


def pagina_maquinas(maquinas):
    if not maquinas:
        return _moldura("""<main class='tela'><div class='trabalho'><h1>Máquinas</h1><p>Nenhuma máquina ainda. Abra o Inventário de Máquinas 1.7.0 ou mais novo neste computador
e espere a leitura terminar. As máquinas aparecem aqui sozinhas.</p><div><a class='btn acao' href='https://github.com/harryson012/inventario-de-maquinas/releases/latest'
target='_blank' rel='noopener'>Baixar o inventário</a></div></div></main>""", "/tela/maquinas")
    fila, chamado = _na_fila(_com_problemas(maquinas)), [m for m in maquinas if m["chamado_pendente"]]
    filtros = "".join(f"<button class='filtro' data-situacao='{s}' aria-pressed='{str(not s).lower()}'>{nome} {n}</button>" for s, nome, n in (
        ("", "Todas", len(maquinas)), ("fila", "Na fila", len(fila)), ("chamado", "Com chamado aberto", len(chamado)), ("ok", "Sem pendência", len(maquinas) - len(fila) - len(chamado))))
    corpo = f"""<main class='tela'><div class='trabalho' style='gap:20px'><div class='topo'><div><h1>Máquinas</h1><p class='suave'>Vêm do Inventário de Máquinas, com os problemas que ele encontrou em cada uma</p></div>
<div class='filtros'>{filtros}</div></div>{_lista_maquinas(maquinas)}<p class='nada suave' hidden>Nenhuma máquina aqui. Troque o filtro, ou aperte Enter para procurar em tudo.</p></div></main>"""
    return _moldura(corpo, "/tela/maquinas", [SCRIPT_BUSCA])


def pagina_busca(termo, todos, conhecidas):
    """Procura em chamados abertos e fechados e nas máquinas. Todas as palavras precisam aparecer; acento não importa."""
    palavras = solucoes.simples(termo).split()
    por_codigo = {m["identidade"]: m for m in _com_problemas(conhecidas)}

    def tem(*textos):
        junto = solucoes.simples(" ".join(str(t or "") for t in textos))
        return bool(palavras) and all(p in junto for p in palavras)

    def da_maquina(m):
        return (m["nome"], m["fabricante"], m["modelo"], m["serie"], m["responsavel"], m["setor"], m["patrimonio"], m["tipo"], *(p["texto"] for p in m["problemas"])) if m else ()
    achados = [c for c in todos if tem(f"chamado {c['id']}", c["titulo"], c["descricao"], c["solicitante"], c["tecnico"], c["solucao"], c["categoria"],
                                       *da_maquina(por_codigo.get(c["maquina"]))[:7])]
    abertos = [c for c in achados if c["status"] != "fechado"]
    fechados, maquinas = _so_fechados(achados), [m for m in conhecidas if m["na_lista"] and tem(*da_maquina(m))]
    partes = [f"<section class='achou'><h2>Abertos e em atendimento <span>{len(abertos)}</span></h2>{''.join(_item(c, por_codigo) for c in abertos)}</section>" if abertos else "",
              f"<section class='achou'><h2>Fechados <span>{len(fechados)}</span></h2>{''.join(map(_item_fechado, fechados))}</section>" if fechados else "",
              f"<section class='achou'><h2>Máquinas <span>{len(maquinas)}</span></h2>{''.join(_linha_maquina(m, _desta_maquina(maquinas))[1] for m in maquinas)}</section>" if maquinas else ""]
    total = len(achados) + len(maquinas)
    resumo = _quantos(total, "resultado", "resultados") + f" para “{termo}”" if total else f"Nada encontrado para “{termo}”. Tente o nome da pessoa, da máquina ou o número do chamado." if palavras else "Digite algo no campo de busca."
    corpo = f"<main class='tela'><div class='trabalho'><div data-termo='{_e(termo)}'><h1>Busca</h1><p class='suave'>{_e(resumo)}</p></div>{''.join(partes)}</div></main>"
    return _moldura(corpo, "/tela/busca", [SCRIPT_MARCAR], busca=termo)


# ---------- telas Ajustes e instalação ----------

def pagina_ajustes(tem_chamados, aviso="", antes="", tudo=True):
    """'antes' traz as seções de conta. 'tudo' é para o administrador, no próprio computador: os outros só veem a conta e a cor."""
    ajustes, instalado = config.carregar(), instalar.esta_instalado()
    cores = "".join(f"<button class='cor' data-cor='{c}' aria-pressed='{str(c == ajustes['cor']).lower()}'><i data-amostra='{c}'></i>{nome}</button>"
                    for c, nome in config.CORES.items())

    def marcado(chave):
        return " checked" if ajustes[chave] == "sim" else ""
    trazer = "" if tem_chamados else """<section><h2>Trazer chamados</h2><div>
<p>Escolha uma cópia de segurança, ou o arquivo chamados.db de outro computador ou da versão antiga, para continuar de onde parou.</p>
<button class='btn' id='trazer'>Escolher o arquivo .db</button><input type='file' id='arquivo' accept='.db' hidden>
<p class='recado' id='r-trazer' role='status'></p></div></section>"""
    ultima = copias.ultima()
    if programa.erro_copia:
        situacao = f"<span class='alta'>A cópia de hoje falhou: {_e(programa.erro_copia)}.</span> "
    else:
        situacao = ""
    situacao += f"Última cópia: {_dia(ultima.isoformat())}." if ultima else "Nenhuma cópia ainda."
    fora = "" if ajustes["pasta_copia"] else "<p>As cópias estão neste mesmo computador. Se ele estragar, elas vão junto: escolha uma pasta da rede, do OneDrive ou de um pendrive.</p>"
    copia = f"""<section><h2>Cópia de segurança</h2><div><p>Uma cópia de todos os chamados por dia, com prints e anotações. Ficam as últimas {copias.QUANTAS}.</p>
<label for='pasta-copia'>Pasta das cópias</label><input class='campo larga' id='pasta-copia' value='{_e(ajustes['pasta_copia'])}' placeholder='{_e(config.pasta_dados() / 'copias')}'>{fora}
<div class='botoes'><button class='btn' id='copiar'>Salvar e copiar agora</button></div><p id='r-copia' role='status'>{situacao}</p></div></section>"""
    aparencia = f"""<section><h2>Cor do programa</h2><div><div class='cores'>{cores}</div><div class='em-linha'><label for='modo'>Modo</label>
<select class='campo' id='modo'>{_opcoes(config.MODOS, ajustes['modo'])}</select></div><p class='recado' id='r-aparencia' role='status'></p></div></section>"""
    resto = "" if not tudo else f"""<section><h2>Iniciar e atualizar</h2><div>{'' if instalado else '<p>Instale o programa para iniciar com o Windows e atualizar sozinho.</p>'}
<label for='inicio'>Quando o Windows ligar</label>
<select class='campo' id='inicio'{'' if instalado else ' disabled'}>{_opcoes(instalar.INICIOS, instalar.ler_inicio())}</select>
<label class='marcar'><input type='checkbox' id='relogio'{marcado('relogio')}> Continuar ao lado do relógio quando eu fechar a janela</label>
<label class='marcar'><input type='checkbox' id='atualizar-sozinho'{marcado('atualizar_sozinho')}{'' if instalado else ' disabled'}> Atualizar sozinho quando a janela estiver fechada</label>
<label class='marcar'><input type='checkbox' id='avisar'{marcado('avisar')}> Avisar ao lado do relógio quando chegar um pedido de ajuda ou uma máquina tiver problema novo</label>
<p class='recado' id='r-inicio' role='status'></p></div></section>
<section><h2>Prazo para resolver</h2><div>{''.join(f"<div class='em-linha'><label for='prazo-{k}' style='min-width:150px'>Prioridade {n.lower()}</label><input class='campo curto prazo' type='number' id='prazo-{k}' data-chave='prazo_{k}' min='0' max='999' value='{ajustes['prazo_' + k]}'> horas</div>" for k, n in NOMES_PRIORIDADE.items())}
<label class='marcar'><input type='checkbox' id='expediente'{marcado('expediente')}> Contar só o horário de trabalho</label>
<div class='em-linha'>Das <input class='campo curto hora' type='time' data-chave='expediente_inicio' value='{ajustes['expediente_inicio']}' aria-label='Começo do horário de trabalho'> às <input class='campo curto hora' type='time' data-chave='expediente_fim' value='{ajustes['expediente_fim']}' aria-label='Fim do horário de trabalho'></div>
<p>Sábado e domingo não contam. O programa avisa uma hora antes de vencer. Use 0 para não ter prazo.</p>
<label class='marcar'><input type='checkbox' id='feriados'{marcado('feriados')}> Não contar os feriados nacionais</label>
<label for='feriados-proprios'>Feriados da cidade ou da empresa</label><textarea class='campo larga' id='feriados-proprios' rows='4' maxlength='3000' placeholder='25/01 Aniversário da cidade&#10;24/12/2026 Véspera de Natal'>{_e(ajustes['feriados_proprios'])}</textarea>
<p>Um por linha. Com o ano, vale só uma vez. {f"Próximos: {', '.join(f'{d:%d/%m} {_e(n)}' for d, n in feriados.proximos(ajustes))}." if feriados.proximos(ajustes) else ''}</p><p class='recado' id='r-prazo' role='status'></p></div></section>
<section><h2>Categorias</h2><div><textarea class='campo larga' id='categorias' rows='6' maxlength='2000' aria-label='Categorias, uma por linha'>{_e(chr(10).join(categorias.lista()[:-1]))}</textarea>
<p>Uma por linha. A categoria Outro sempre existe. Sem escolher, o programa adivinha pelo título e pela descrição.</p><p class='recado' id='r-categorias' role='status'></p></div></section>
<section><h2>Máquina sem contato</h2><div><div class='em-linha'>Vira problema depois de <input class='campo curto' type='number' id='dias' min='1' max='3650' value='{_e(ajustes['dias_sem_contato'])}' aria-label='Dias sem contato'>
dias sem o inventário rodar nela</div><p class='recado' id='r-dias' role='status'></p></div></section>{copia}{trazer}
<section><h2>Sobre</h2><div><p>Versão {__version__}, {'instalado neste computador' if instalado else 'aberto sem instalar'}. O sistema abre neste computador em {_e(programa.endereco)}</p>
<div class='botoes'><button class='btn' id='abrir-pasta'>Abrir a pasta dos dados</button><a class='btn' href='/docs' target='_blank'>Documentação da API</a></div><p class='recado' id='r-sobre' role='status'></p></div></section>"""
    secoes, indice = antes + aparencia + resto, []

    def com_endereco(achado):
        nome = achado[2]
        endereco = achado[1] or re.sub(r"[^a-z0-9]+", "-", solucoes.simples(nome)).strip("-")
        indice.append((endereco, nome))
        return f"<section id='{endereco}'><h2>{nome}</h2>"
    secoes = re.sub(r"<section(?: id='([a-z-]+)')?><h2>([^<]+)</h2>", com_endereco, secoes)
    menu = "".join(f"<a href='#{endereco}'>{nome}</a>" for endereco, nome in indice)
    corpo = f"""<main class='tela com-indice'><nav class='indice' aria-label='Partes dos ajustes'><h1>Ajustes</h1>{menu}</nav><div class='trabalho'><div class='ajustes'>{secoes}</div></div></main><div class='avisos'>{aviso}</div>"""
    return _moldura(corpo, "/tela/ajustes", [SCRIPT_AJUSTES, SCRIPT_INDICE])


def pagina_instalacao(ja_instalado):
    corpo = f"""<div class="bilhete-grande"><main class="passo">{LOGO}<div><h1>{'Atualizar a instalação' if ja_instalado else 'Instalar no computador'}</h1>
<p>O Sistema de Chamados {__version__} fica no Menu Iniciar. Não precisa de administrador, e dá para remover em Configurações &gt; Aplicativos.</p></div>
<label class="marcar"><input type="checkbox" id="area" checked> Criar atalho na Área de Trabalho</label>
<div><label for="inicio"><b>Quando o Windows ligar</b></label>
<select class="campo" id="inicio" style="margin-top:6px">{_opcoes(instalar.INICIOS, instalar.ler_inicio() if ja_instalado else 'fundo')}</select></div>
<p class="recado" id="situacao" role="status"></p>
<div class="botoes"><button class="btn acao grande" id="instalar">Instalar</button><button class="btn grande" id="so-abrir">Só abrir, sem instalar</button></div></main>{_toco()}</div>"""
    return _moldura(corpo, scripts=[SCRIPT_INSTALAR], titulo="Instalar o Sistema de Chamados")


# ---------- rotas ----------

def _voltar(erro=None, **onde):
    """Volta para o quadro: novo=3 avisa que o chamado entrou, chamado=3 põe ele em destaque."""
    return RedirectResponse("/?" + urlencode({"erro": erro} if erro else onde), status_code=303)


def _tecnicos(con):
    return [c["nome"] for c in contas.listar(con) if c["ativa"]]


def criar_rotas(obter_conexao):
    """Liga as rotas da tela ao mesmo banco que a API usa."""
    router = APIRouter(include_in_schema=False)

    @router.get("/", response_class=HTMLResponse)
    def inicio(erro: str | None = None, chamado: int | None = None, novo: int | None = None, fechou: int | None = None, abrir: bool = False,
               maquina: str | None = None, acao: str = "", de: str | None = None, quadro_de: str = Cookie(""), con=Depends(obter_conexao)):
        if programa.perguntar_instalar:
            return pagina_instalacao(instalar.exe_instalado().exists())
        if de is not None:  # a escolha fica guardada: a tela se atualiza sozinha e não pode voltar para Todos
            resposta = RedirectResponse("/", status_code=303)
            resposta.set_cookie("quadro_de", de if de in QUAIS else "", max_age=365 * 86400, httponly=True, samesite="lax")
            return resposta
        inventario.sincronizar(con)
        return pagina(banco.listar(con), banco.listar_maquinas(con, todas=True), erro, chamado, novo, fechou, abrir, maquina, acao,
                      lambda i: (banco.anotacoes(con, i), banco.anexos(con, i)), _tecnicos(con), quadro_de)

    @router.get("/tela/fechados", response_class=HTMLResponse)
    def fechados(con=Depends(obter_conexao)):
        return pagina_fechados(banco.listar(con))

    @router.get("/tela/relatorio.xlsx")
    def excel(mes: str = "", con=Depends(obter_conexao)):
        todos = banco.listar(con)
        if mes and mes not in planilha.meses(todos):
            raise HTTPException(404, "Não há chamados nesse mês")
        nomes = {m["identidade"]: _nome_maquina(m) for m in banco.listar_maquinas(con, todas=True)}
        return Response(planilha.gerar(todos, nomes, mes), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'attachment; filename="chamados-{mes or "todos"}.xlsx"'})

    @router.get("/tela/relatorio.pdf")
    def resumo_do_mes(mes: str = "", con=Depends(obter_conexao)):
        todos = banco.listar(con)
        if mes not in planilha.meses(todos):
            raise HTTPException(404, "Não há chamados nesse mês")
        inventario.sincronizar(con)
        maquinas = _com_problemas(banco.listar_maquinas(con, todas=True))
        for m in maquinas:
            if not m["na_lista"]:
                m["problemas"] = []  # já saiu do inventário: só empresta o nome aos chamados antigos
        pagina_dele = mensal.pagina(todos, maquinas, mes, inventario.compras(), estoque.baixo(), estoque.custo_por_maquina(mes))
        try:
            corpo = pdf.gerar(pagina_dele)
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as erro:
            raise HTTPException(500, str(erro)) from erro
        return Response(corpo, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="suporte-{mes}.pdf"'})

    @router.get("/ui/anexos/{anexo_id}")
    def ver_anexo(anexo_id: int, con=Depends(obter_conexao)):
        a = banco.buscar_anexo(con, anexo_id)
        if not a:
            raise HTTPException(404, "Anexo não encontrado")
        return Response(a["dados"], media_type=a["tipo"], headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=86400"})

    @router.get("/tela/maquinas", response_class=HTMLResponse)
    def maquinas(con=Depends(obter_conexao)):
        inventario.sincronizar(con)
        return pagina_maquinas(banco.listar_maquinas(con))

    @router.get("/tela/busca", response_class=HTMLResponse)
    def buscar(q: str = "", con=Depends(obter_conexao)):
        inventario.sincronizar(con)
        return pagina_busca(q.strip()[:200], banco.listar(con), banco.listar_maquinas(con, todas=True))

    @router.post("/ui/maquinas/abrir")
    def abrir_da_maquina(maquina: str = Form(""), con=Depends(obter_conexao)):
        """Um clique: lê o inventário de novo e registra os problemas. Se já há chamado aberto, mostra esse chamado."""
        with trava:  # dois cliques seguidos não abrem dois chamados
            inventario.sincronizar(con)
            m = banco.buscar_maquina(con, maquina)
            if not m:
                return _voltar("Essa máquina não está mais na lista.")
            if m["chamado_pendente"]:
                return _voltar(chamado=m["chamado_pendente"])
            novos = _com_problemas([m])[0]["novos"]
            if not novos:
                return _voltar("Os problemas dessa máquina já foram resolvidos.")
            titulo, descricao, prioridade = regras.montar_chamado(m, novos)
            c = banco.criar(con, titulo, descricao, m["responsavel"] or SEM_RESPONSAVEL, prioridade, maquina, [p["codigo"] for p in novos])
            return _voltar(novo=c["id"])

    @router.post("/ui/chamados/{chamado_id}/incluir")
    def incluir(chamado_id: int, con=Depends(obter_conexao)):
        c = banco.buscar(con, chamado_id)
        m = banco.buscar_maquina(con, c["maquina"]) if c and c["maquina"] else None
        if not m or c["status"] == "fechado":
            return _voltar("Não foi possível incluir nesse chamado.")
        novos = _com_problemas([m])[0]["novos"]
        if novos:
            _, texto, prioridade = regras.montar_chamado(m, novos)
            banco.incluir_problemas(con, chamado_id, texto, max(prioridade, c["prioridade"], key=regras.PESO.get), [p["codigo"] for p in novos])
        return _voltar(chamado=chamado_id)

    @router.post("/ui/chamados")
    def abrir(titulo: str = Form(""), descricao: str = Form(""), solicitante: str = Form(""), prioridade: str = Form(""),
              maquina: str = Form(""), problemas: list[str] = Form(default=[]), categoria: str = Form(""), tecnico: str = Form(""), con=Depends(obter_conexao)):
        titulo, descricao, solicitante, marcados = titulo.strip(), descricao.strip(), solicitante.strip(), []
        automatica = "media"
        if maquina:
            m = banco.buscar_maquina(con, maquina)
            if not m:
                return _voltar("Essa máquina não está mais na lista.")
            marcados = [p for p in _com_problemas([m])[0]["problemas"] if p["codigo"] in problemas]
        if marcados:
            pronto, texto, automatica = regras.montar_chamado(m, marcados)
            titulo, descricao = titulo or pronto, f"{descricao}\n\n{texto}" if descricao else texto
        if len(titulo) < 3 or len(descricao) < 3 or len(solicitante) < 2:
            return _voltar("Preencha título, descrição e solicitante.")
        c = banco.criar(con, titulo[:120], descricao, solicitante, prioridade if prioridade in NOMES_PRIORIDADE else automatica, maquina,
                        list(dict.fromkeys(p["codigo"] for p in marcados)), categoria=categoria, tecnico=tecnico if tecnico in _tecnicos(con) else None)
        return _voltar(novo=c["id"])

    @router.post("/ui/chamados/{chamado_id}/atender")
    def atender(chamado_id: int, con=Depends(obter_conexao)):
        """Quem atende é quem está com a conta aberta."""
        chamado = banco.buscar(con, chamado_id)
        if not chamado or chamado["status"] != "aberto":
            return _voltar("Não foi possível atender esse chamado. Outro técnico pode ter começado antes.")
        if banco.atender(con, chamado_id, contas.atual()["nome"])["tecnico"] != contas.atual()["nome"]:
            return _voltar("Outro técnico começou a atender esse chamado antes.")
        return _voltar(chamado=chamado_id)

    @router.post("/ui/chamados/{chamado_id}/fechar")
    def fechar(chamado_id: int, solucao: str = Form(""), peca: list[str] = Form(default=[]), quantidade: list[str] = Form(default=[]), con=Depends(obter_conexao)):
        eu = contas.atual()["nome"]
        with trava:  # dois cliques seguidos não dão baixa duas vezes
            chamado = banco.buscar(con, chamado_id)
            if not chamado or chamado["status"] == "fechado" or len(solucao.strip()) < 3:
                return _voltar("Não foi possível fechar esse chamado.")
            try:
                usadas = estoque.conferir(zip(peca, quantidade))
                if usadas:
                    estoque.usar(usadas, chamado, eu)
            except ValueError as erro:
                return _voltar(f"O chamado não foi fechado: {erro}.")
            except OSError:
                return _voltar("O chamado não foi fechado: a pasta da equipe não respondeu para dar baixa nas peças. Tente de novo, ou feche sem escolher peças.")
            if usadas:
                banco.anotar(con, chamado_id, eu, "Peças usadas: " + ", ".join(f"{n} {p['nome']}" for p, n in usadas))
            if chamado["status"] == "aberto":
                banco.assumir(con, chamado_id, eu)
            banco.fechar(con, chamado_id, solucao.strip())
        return _voltar(fechou=chamado_id)

    @router.post("/ui/chamados/{chamado_id}/pausar")
    def pausar(chamado_id: int, motivo: str = Form(""), detalhe: str = Form(""), previsao: str = Form(""), con=Depends(obter_conexao)):
        chamado, detalhe = banco.buscar(con, chamado_id), " ".join(detalhe.split())[:200]
        if not chamado or chamado["status"] == "fechado" or prazos.pausa(chamado) or motivo not in MOTIVOS:
            return _voltar("Não foi possível parar o prazo desse chamado.")
        if motivo == "Outro" and not detalhe:
            return _voltar("O prazo não parou: escreva o que o chamado está esperando.")
        try:
            previsao = date.fromisoformat(previsao).isoformat() if previsao else ""
        except ValueError:
            previsao = ""
        banco.pausar(con, chamado_id, detalhe if motivo == "Outro" else motivo + (f" ({detalhe})" if detalhe else ""), contas.atual()["nome"], previsao)
        return _voltar(chamado=chamado_id)

    @router.post("/ui/chamados/{chamado_id}/retomar")
    def retomar(chamado_id: int, con=Depends(obter_conexao)):
        if not banco.buscar(con, chamado_id):
            return _voltar("Esse chamado não existe.")
        banco.retomar(con, chamado_id, contas.atual()["nome"])
        return _voltar(chamado=chamado_id)

    @router.post("/ui/chamados/{chamado_id}/passar")
    def passar(chamado_id: int, tecnico: str = Form(""), recado: str = Form(""), con=Depends(obter_conexao)):
        chamado = banco.buscar(con, chamado_id)
        if not chamado or chamado["status"] == "fechado" or (tecnico and tecnico not in _tecnicos(con)) or (not tecnico and chamado["status"] != "aberto") or tecnico == (chamado["tecnico"] or ""):
            return _voltar("Não foi possível passar esse chamado.")
        banco.passar(con, chamado_id, tecnico, contas.atual()["nome"], recado.strip()[:1000])
        return _voltar(chamado=chamado_id)

    @router.post("/ui/chamados/{chamado_id}/reabrir")
    def reabrir(chamado_id: int, con=Depends(obter_conexao)):
        chamado = banco.buscar(con, chamado_id)
        if not chamado or chamado["status"] != "fechado":
            return _voltar("Esse chamado não está fechado.")
        banco.reabrir(con, chamado_id, contas.atual()["nome"])
        return _voltar(chamado=chamado_id)

    @router.post("/ui/chamados/{chamado_id}/corrigir")
    def corrigir(chamado_id: int, titulo: str = Form(""), descricao: str = Form(""), solicitante: str = Form(""), prioridade: str = Form(""),
                 maquina: str = Form(""), solucao: str = Form(""), categoria: str = Form(""), tecnico: str = Form(""), con=Depends(obter_conexao)):
        chamado = banco.buscar(con, chamado_id)
        titulo, descricao, solicitante, solucao = titulo.strip(), descricao.replace("\r\n", "\n").strip(), solicitante.strip(), solucao.strip()
        fechado = bool(chamado) and chamado["status"] == "fechado"
        if not chamado or len(titulo) < 3 or len(descricao) < 3 or len(solicitante) < 2 or prioridade not in NOMES_PRIORIDADE or (fechado and len(solucao) < 3):
            return _voltar("A correção não foi salva: preencha todos os campos.")
        if maquina and not banco.buscar_maquina(con, maquina):
            return _voltar("Essa máquina não está mais na lista.")
        banco.corrigir(con, chamado_id, titulo[:120], descricao, solicitante, prioridade, maquina, solucao if fechado else None, categoria if categoria in categorias.lista() else None,
                       tecnico if chamado["status"] == "em_atendimento" and tecnico in {c["nome"] for c in contas.listar(con) if c["ativa"]} else None)
        return _voltar(chamado=chamado_id)

    @router.post("/ui/chamados/{chamado_id}/anotar")
    def anotar(chamado_id: int, texto: str = Form(""), imagem: UploadFile | None = File(None), con=Depends(obter_conexao)):
        chamado, texto = banco.buscar(con, chamado_id), texto.replace("\r\n", "\n").strip()[:5000]
        dados = imagem.file.read(banco.MAXIMO_ANEXO + 1) if imagem and imagem.filename else b""
        if not chamado or not (texto or dados):
            return _voltar("Escreva a anotação ou escolha um print.")
        if dados:
            try:
                banco.anexar(con, chamado_id, imagem.filename, dados)
            except ValueError as erro:
                return _voltar(f"A anotação não foi salva: {erro}.")
        if texto:
            banco.anotar(con, chamado_id, contas.atual()["nome"] or "Suporte", texto)
        return _voltar(chamado=chamado_id)

    return router
