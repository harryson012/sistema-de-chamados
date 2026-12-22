"""Telas do sistema de chamados, geradas no servidor: Quadro (/), Fechados, Máquinas, Ajustes e a de instalação.

No quadro, o painel da direita também é uma página: /?chamado=3 mostra um chamado e /?abrir=1, o formulário.
Os formulários enviam para as rotas /ui/..., que gravam no banco e voltam para a tela.
O JavaScript só completa: mostra os problemas da máquina escolhida e fala com o programa.
"""

import html
import json
import platform
import socket
import threading
from datetime import datetime
from urllib.parse import quote, urlencode

from fastapi import APIRouter, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from . import NOVIDADES, __version__, banco, maquinas as inventario, problemas as regras, relatorio
from .programa import atualizar, config, instalar
from .programa.servidor import programa
from .programa.visual import (ESTILO, FAVICON, LOGO, SCRIPT, SCRIPT_AJUSTES, SCRIPT_BUSCA, SCRIPT_FORMULARIO, SCRIPT_INSTALAR,
                              SCRIPT_MODO, icone)

NOMES_STATUS = {"aberto": "Aberto", "em_atendimento": "Em atendimento", "fechado": "Fechado"}
NOMES_PRIORIDADE = {"alta": "Alta", "media": "Média", "baixa": "Baixa"}
TELAS = (("/", "painel", "Quadro"), ("/tela/fechados", "certo", "Fechados"), ("/tela/maquinas", "ativos", "Máquinas"), ("/tela/ajustes", "ajustes", "Ajustes"))
SEM_RESPONSAVEL = "Inventário de Máquinas"
trava = threading.Lock()


def _e(valor):
    return html.escape("" if valor is None else str(valor))


def _data(iso):
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return ""


def _tempo(minutos):
    if minutos is None:
        return "-"
    if minutos < 60:
        return f"{minutos:.0f} min"
    return f"{minutos / 60:.1f} h".replace(".", ",")


def _quantos(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


def _idade(iso):
    """Há quanto tempo o chamado espera."""
    try:
        minutos = int((datetime.now() - datetime.fromisoformat(iso)).total_seconds() // 60)
    except (TypeError, ValueError):
        return ""
    if minutos < 1:
        return "agora"
    if minutos < 60:
        return f"há {minutos} min"
    return f"há {minutos // 60} h" if minutos < 48 * 60 else f"há {minutos // 1440} dias"


# ---------- moldura ----------

def _moldura(corpo, atual="", scripts=(), titulo=config.NOME, classe="", fila=0):
    """O título é igual em todas as telas: é por ele que o programa reconhece a própria janela."""
    ajustes = config.carregar()
    lateral = rodape = ""
    if atual:
        telas = "".join(
            f"<a href='{destino}' title='{nome}'{' aria-current=page' if destino == atual else ''}>{icone(desenho)}<span>{nome}</span>"
            + (f"<b title='Problemas sem chamado'>{fila}</b>" if destino == "/" and fila else "") + "</a>" for destino, desenho, nome in TELAS)
        lateral = f"""<nav class='lateral'><div class='marca'>{LOGO}<div>Chamados</div></div>{telas}
<div class='fim'><button id='b-atualizar' title='Procurar versão nova'>{icone('atualizar')}<span>Atualizar</span></button>
<a href='{_e(_relatar())}' target='_blank' rel='noopener' title='Enviar relatório de problema'>{icone('enviar')}<span>Enviar relatório</span></a>
<button class='modo' title='Trocar entre claro e escuro'>{icone('modo')}<span>Claro ou escuro</span></button></div></nav>"""
        rodape = f"""<dialog id='d-atualizar'><h2>Atualizar</h2><p id='t-atualizar' role='status'></p>
<div class='barra' id='barra-atualizar' hidden><i style='width:0'></i></div>
<div class='botoes'><button class='btn claro' data-fechar>Fechar</button><button class='btn' id='instalar-versao' hidden>Atualizar agora</button></div></dialog>
{_novidades()}"""
    codigo = "".join(f"<script>{s}</script>\n" for s in (SCRIPT, *scripts))
    return f"""<!DOCTYPE html>
<html lang="pt-BR" data-cor="{_e(ajustes['cor'])}" data-modo="{_e(ajustes['modo'])}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(titulo)}</title>
<link rel="icon" href="{FAVICON}">
<script>{SCRIPT_MODO}</script>
<style>{ESTILO}</style>
</head>
<body class="{classe}">
{lateral}<main>{corpo}</main>
{rodape}
{codigo}</body>
</html>"""


def _relatar():
    """Página de relatório no GitHub, que é público: só vão a versão do programa e a do Windows."""
    corpo = ("### O que aconteceu\n\n\n### Print\n<!-- Cole aqui com Ctrl+V. Esta página é pública: confira se o print não mostra nomes. -->\n\n\n"
             f"### Dados técnicos\n- Programa: {__version__}\n- Sistema: {platform.system()} {platform.release()} ({platform.version()})")
    return f"https://github.com/{atualizar.REPOSITORIO}/issues/new?labels=bug&title={quote(f'[{__version__}] ')}&body={quote(corpo)}"


def _novidades():
    if not programa.veio_de:
        return ""
    programa.veio_de = ""  # aparece uma vez só
    itens = "".join(f"<li>{_e(n)}</li>" for n in NOVIDADES)
    return (f"<dialog id='d-novidades'><h2>Atualizado para a {__version__}</h2><ul>{itens}</ul>"
            "<div class='botoes'><button class='btn' data-fechar>Entendi</button></div></dialog>")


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


# ---------- quadro ----------

def _problema(m, desta):
    itens = "".join(f"<li><span class='pt {p['prioridade']}' title='Prioridade {NOMES_PRIORIDADE[p['prioridade']].lower()}'></span>{_e(_curto(p))}</li>" for p in m["novos"])
    onde = ", ".join(x for x in ("Este computador" if m is desta else "", m["responsavel"], m["setor"]) if x)
    return f"""<article class='problema achavel'><h3>{_e(m['nome'] or m['modelo'])}</h3><div class='onde'>{_e(onde)}</div><ul>{itens}</ul>
<form method='post' action='/ui/maquinas/abrir'><input type='hidden' name='maquina' value='{_e(m['identidade'])}'><button class='btn'>Abrir chamado</button></form></article>"""


def _ficha(c, maquinas, novo, escolhido):
    m = maquinas.get(c["maquina"])
    extra = len(m["novos"]) if m and m["chamado_pendente"] == c["id"] else 0
    quem = f"{c['tecnico']} atendendo" if c["status"] == "em_atendimento" else c["solicitante"]
    classes = f"ficha achavel {_e(c['prioridade'])}" + (" nova" if c["id"] == novo else "") + (" escolhida" if c["id"] == escolhido else "")
    return f"""<a class='{classes}' id='chamado-{c['id']}' href='/?chamado={c['id']}'><span class='canhoto'><b>{c['id']}</b>{NOMES_PRIORIDADE.get(c['prioridade'], '')}</span>
<span class='corpo'><h3>{_e(c['titulo'])}</h3><p>{_e(quem)}, {_idade(c['aberto_em'])}</p>{f"<p class='mais'>{_quantos(extra, 'problema novo', 'problemas novos')} nesta máquina</p>" if extra else ''}</span></a>"""


def _pista(nome, itens, vazio, classe=""):
    return (f"<section class='pista {classe}'><header><h2>{nome}</h2><b>{len(itens)}</b></header>"
            f"<div class='rolo' tabindex='0' aria-label='{nome}'>{''.join(itens) or f'<p class=vazio>{vazio}</p>'}</div></section>")


def _painel(titulo, corpo, classe=""):
    return f"<aside class='painel {classe}'><header><h2>{titulo}</h2><a class='btn claro fechar' href='/'>Voltar ao quadro</a></header>{corpo}</aside>"


def _painel_chamado(c, maquinas):
    m = maquinas.get(c["maquina"])
    linhas = [("Situação", NOMES_STATUS.get(c["status"], c["status"])), ("Prioridade", NOMES_PRIORIDADE.get(c["prioridade"], c["prioridade"])),
              ("Solicitante", c["solicitante"]), ("Aberto em", _data(c["aberto_em"]))]
    if m:
        linhas += [("Máquina", _nome_maquina(m)), ("Nº de série", m["serie"] or "-")]
    if c["tecnico"]:
        linhas += [("Técnico", c["tecnico"])]
    if c["status"] == "fechado":
        linhas += [("Fechado em", _data(c["fechado_em"])), ("Solução", c["solucao"])]
    fora = ""
    if m and m["novos"] and m["chamado_pendente"] == c["id"]:
        itens = "".join(f"<li>{_e(p['texto'])}</li>" for p in m["novos"])
        fora = (f"<div class='fora'><b>Esta máquina tem {_quantos(len(m['novos']), 'problema', 'problemas')} fora deste chamado</b><ul>{itens}</ul>"
                f"<form method='post' action='/ui/chamados/{c['id']}/incluir'><button class='btn claro'>Incluir neste chamado</button></form></div>")
    acao = ""
    if c["status"] == "aberto":
        acao = (f"<form method='post' action='/ui/chamados/{c['id']}/atender'><label>Quem vai atender<input class='campo' id='tecnico' name='tecnico' "
                "placeholder='Nome do técnico' required minlength='2'></label><button class='btn'>Atender</button></form>")
    elif c["status"] == "em_atendimento":
        acao = (f"<form method='post' action='/ui/chamados/{c['id']}/fechar'><label>O que foi feito<textarea class='campo' name='solucao' "
                "placeholder='Ex.: Limpeza do disco, 40 GB liberados' required minlength='3'></textarea></label><button class='btn'>Fechar chamado</button></form>")
    detalhes = "".join(f"<dt>{t}</dt><dd>{_e(v)}</dd>" for t, v in linhas)
    return _painel(f"Chamado {c['id']}", f"<h3 class='titulo'>{_e(c['titulo'])}</h3><p class='texto'>{_e(c['descricao'])}</p><dl>{detalhes}</dl>{fora}{acao}", _e(c["prioridade"]))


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


def _painel_abrir(maquinas, escolhida, desta):
    return _painel("Abrir chamado", f"""<form method='post' action='/ui/chamados'>{_escolha_maquina(maquinas, escolhida, desta)}
<label>Título<input class='campo' id='titulo' name='titulo' minlength='3' maxlength='120' required placeholder='Ex.: Impressora não imprime'></label>
<label>Descrição<textarea class='campo' id='descricao' name='descricao' minlength='3' required placeholder='O que está acontecendo?'></textarea></label>
<label>Solicitante<input class='campo' id='solicitante' name='solicitante' required minlength='2' placeholder='Nome e setor'></label>
<label>Prioridade<select class='campo' name='prioridade'><option value=''>Automática</option>{_opcoes(NOMES_PRIORIDADE, '')}</select></label>
<button class='btn'>Abrir chamado</button></form>""")


def pagina(todos, conhecidas, erro=None, chamado=None, novo=None, fechou=None, abrir=False, maquina=None):
    """O quadro. 'conhecidas' inclui as máquinas que já saíram do inventário, porque os chamados delas continuam."""
    por_codigo = {m["identidade"]: m for m in _com_problemas(conhecidas)}
    maquinas = [m for m in conhecidas if m["na_lista"]]
    desta, fila = _desta_maquina(maquinas), _na_fila(maquinas)
    fila.sort(key=lambda m: (m is not desta, -regras.PESO[_prioridade(m["novos"])]))
    ordem = sorted(todos, key=lambda c: (-regras.PESO.get(c["prioridade"], 0), c["id"]))
    abertos = [_ficha(c, por_codigo, novo, chamado) for c in ordem if c["status"] == "aberto"]
    atendendo = [_ficha(c, por_codigo, novo, chamado) for c in ordem if c["status"] == "em_atendimento"]
    escolhido = next((c for c in todos if c["id"] == chamado), None)
    sem_inventario = ("Nenhum problema. Todas as máquinas com alerta já têm chamado." if maquinas else
                      "Os problemas aparecem aqui sozinhos quando o Inventário de Máquinas 1.7.0 ou mais novo roda neste computador.")
    ids = {c["id"] for c in todos}
    aviso = (f"<div class='nota erro' role='alert'>{_e(erro)}</div>" if erro else f"<div class='nota' role='status'>Chamado {novo} aberto.</div>" if novo in ids
             else f"<div class='nota' role='status'>Chamado {fechou} fechado. <a href='/tela/fechados'>Ver os fechados</a></div>" if fechou in ids else "")
    corpo = f"""<div class='topo'><h1>Quadro de chamados</h1><input class='campo busca' type='search' placeholder='Buscar no quadro' aria-label='Buscar no quadro'>
<a class='btn' href='/?abrir=1'>{icone('mais')}Abrir chamado</a></div>
{aviso}
<div class='quadro'>{_pista('Fila de problemas', [_problema(m, desta) for m in fila], sem_inventario, 'fila')}
{_pista('Abertos', abertos, 'Nenhum chamado esperando atendimento.')}{_pista('Em atendimento', atendendo, 'Ninguém está atendendo agora.')}</div>"""
    if escolhido:
        corpo += _painel_chamado(escolhido, por_codigo)
    elif abrir or maquina:
        corpo += _painel_abrir(maquinas, maquina, desta)
    return _moldura(corpo, "/", [SCRIPT_BUSCA, SCRIPT_FORMULARIO], classe="quadro-inteiro", fila=len(fila))


# ---------- Fechados e Máquinas ----------

def pagina_fechados(todos, fila):
    dados = relatorio.gerar(todos)
    fechados = sorted((c for c in todos if c["status"] == "fechado"), key=lambda c: c["fechado_em"], reverse=True)
    linhas = "".join(f"<tr class='achavel'><td class='fixo'>{c['id']}</td><td><a href='/?chamado={c['id']}'>{_e(c['titulo'])}</a><small>{_e(c['solicitante'])}</small></td>"
                     f"<td>{_e(c['solucao'])}</td><td>{_e(c['tecnico'] or '-')}</td><td class='fixo'>{_data(c['fechado_em'])}</td>"
                     f"<td class='fixo'>{_tempo(relatorio.minutos_entre(c['aberto_em'], c['fechado_em']))}</td></tr>" for c in fechados)
    prioridades = "".join(f"<span><b>{sum(c['prioridade'] == k for c in fechados)}</b>de prioridade {n.lower()}</span>" for k, n in NOMES_PRIORIDADE.items())
    corpo = f"""<div class='topo'><h1>Chamados fechados</h1><input class='campo busca' type='search' placeholder='Buscar' aria-label='Buscar'></div>
<div class='resumo'><span><b>{len(fechados)}</b>de {_quantos(len(todos), 'chamado', 'chamados')} no total</span><span><b>{_tempo(dados['tempo_medio_resolucao_min'])}</b>em média até resolver</span>{prioridades}</div>"""
    cabecalho = "".join(f"<th>{t}</th>" for t in ("Nº", "Chamado", "Solução", "Técnico", "Fechado em", "Levou"))
    corpo += (f"<div class='rolagem'><table><thead><tr>{cabecalho}</tr></thead><tbody>{linhas}</tbody></table></div>" if fechados
              else "<p>Nenhum chamado fechado ainda. Eles vêm para cá quando você clica em Fechar chamado.</p>")
    return _moldura(corpo, "/tela/fechados", [SCRIPT_BUSCA], fila=fila)


def _linha_maquina(m):
    itens = "".join(f"<li>{_e(p['texto'])}</li>" for p in m["problemas"])
    dono = _e(m["responsavel"]) + (f"<small>{_e(m['setor'])}</small>" if m["setor"] else "")
    if m["chamado_pendente"]:
        situacao, botao = "chamado", f"<a class='btn claro' href='/?chamado={m['chamado_pendente']}'>Ver chamado {m['chamado_pendente']}</a>"
    elif m["novos"]:
        situacao, botao = "fila", (f"<form method='post' action='/ui/maquinas/abrir'><input type='hidden' name='maquina' value='{_e(m['identidade'])}'>"
                                   "<button class='btn'>Abrir chamado</button></form>")
    else:
        situacao, botao = "ok", f"<a class='btn claro' href='/?maquina={quote(m['identidade'])}'>Abrir chamado</a>"
    return (f"<tr class='achavel' data-situacao='{situacao}'><td><b>{_e(m['nome'] or '-')}</b><small>{_e(m['tipo'])}</small></td>"
            f"<td>{_e(m['fabricante'])} {_e(m['modelo'])}<small>{_e(m['detalhes'])}</small></td><td class='fixo'>{_e(m['serie'] or '-')}</td><td>{dono}</td>"
            f"<td>{f'<ul>{itens}</ul>' if itens else 'Nenhum'}</td><td class='fixo'>{botao}</td></tr>")


def pagina_maquinas(maquinas):
    if not maquinas:
        return _moldura("""<div class='topo'><h1>Máquinas</h1></div><p class='sub'>Nenhuma máquina ainda. Abra o Inventário de Máquinas 1.7.0 ou mais novo neste computador
e espere a leitura terminar. As máquinas aparecem aqui sozinhas.</p><a class='btn' href='https://github.com/harryson012/inventario-de-maquinas/releases/latest'
target='_blank' rel='noopener'>Baixar o inventário</a>""", "/tela/maquinas")
    fila, chamado = _na_fila(_com_problemas(maquinas)), [m for m in maquinas if m["chamado_pendente"]]
    ordem = sorted(maquinas, key=lambda m: (m not in fila, not m["chamado_pendente"]))
    cabecalho = "".join(f"<th>{t}</th>" for t in ("Nome", "Modelo", "Nº de série", "Responsável", "Problemas", ""))
    corpo = f"""<div class='topo'><h1>Máquinas</h1></div><p class='sub'>Vêm do Inventário de Máquinas, com os problemas que ele encontrou em cada uma.</p>
<div class='filtros'><input class='campo busca' type='search' placeholder='Buscar máquina' aria-label='Buscar máquina'>
<button class='filtro' data-situacao='' aria-pressed='true'>Todas {len(maquinas)}</button><button class='filtro' data-situacao='fila' aria-pressed='false'>Na fila {len(fila)}</button>
<button class='filtro' data-situacao='chamado' aria-pressed='false'>Com chamado aberto {len(chamado)}</button>
<button class='filtro' data-situacao='ok' aria-pressed='false'>Sem pendência {len(maquinas) - len(fila) - len(chamado)}</button></div>
<div class='rolagem'><table><thead><tr>{cabecalho}</tr></thead><tbody>{''.join(map(_linha_maquina, ordem))}</tbody></table></div><p class='vazio nada' hidden>Nenhuma máquina com esse filtro.</p>"""
    return _moldura(corpo, "/tela/maquinas", [SCRIPT_BUSCA], fila=len(fila))


# ---------- telas Ajustes e instalação ----------

def pagina_ajustes(tem_chamados, fila=0):
    ajustes, instalado = config.carregar(), instalar.esta_instalado()
    cores = "".join(f"<button class='cor' data-cor='{c}' aria-pressed='{str(c == ajustes['cor']).lower()}'><i data-amostra='{c}'></i>{nome}</button>"
                    for c, nome in config.CORES.items())

    def marcado(chave):
        return " checked" if ajustes[chave] == "sim" else ""
    trazer = "" if tem_chamados else """<section><h2>Chamados da versão antiga</h2><div>
<p>Até a versão 1.2.0, os chamados ficavam no arquivo chamados.db, na pasta do programa. Escolha esse arquivo para continuar de onde parou.</p>
<button class='btn claro' id='trazer'>Escolher o chamados.db</button><input type='file' id='arquivo' accept='.db' hidden>
<p class='recado' id='r-trazer' role='status'></p></div></section>"""
    corpo = f"""<div class='topo'><h1>Ajustes</h1></div><div class='ajustes'>
<section><h2>Cor do programa</h2><div><div class='cores'>{cores}</div><label for='modo'>Modo</label>
<select class='campo' id='modo'>{_opcoes(config.MODOS, ajustes['modo'])}</select><p class='recado' id='r-aparencia' role='status'></p></div></section>
<section><h2>Iniciar e atualizar</h2><div>{'' if instalado else '<p>Instale o programa para iniciar com o Windows e atualizar sozinho.</p>'}
<label for='inicio'>Quando o Windows ligar</label>
<select class='campo' id='inicio'{'' if instalado else ' disabled'}>{_opcoes(instalar.INICIOS, instalar.ler_inicio())}</select>
<label class='marcar'><input type='checkbox' id='relogio'{marcado('relogio')}> Continuar ao lado do relógio quando eu fechar a janela</label>
<label class='marcar'><input type='checkbox' id='atualizar-sozinho'{marcado('atualizar_sozinho')}{'' if instalado else ' disabled'}> Atualizar sozinho quando a janela estiver fechada</label>
<p class='recado' id='r-inicio' role='status'></p></div></section>
<section><h2>Máquina sem contato</h2><div><p>O inventário avisa cada vez que roda numa máquina. Depois de quantos dias sem aviso isso vira problema?</p>
<input class='campo' type='number' id='dias' min='1' max='3650' value='{_e(ajustes['dias_sem_contato'])}' aria-label='Dias sem contato' style='width:110px'>
<p class='recado' id='r-dias' role='status'></p></div></section>{trazer}
<section><h2>Sobre</h2><div><p>Versão {__version__}, {'instalado neste computador' if instalado else 'aberto sem instalar'}. Endereço: {_e(programa.endereco)}.
O sistema só atende este computador. Para programadores: <a href='/docs' target='_blank'>documentação da API</a>.</p>
<button class='btn claro' id='abrir-pasta'>Abrir a pasta dos dados</button><p class='recado' id='r-sobre' role='status'></p></div></section></div>"""
    return _moldura(corpo, "/tela/ajustes", [SCRIPT_AJUSTES], fila=fila)


def pagina_instalacao(ja_instalado):
    corpo = f"""<div class="capa">{LOGO}</div><section class="passo"><h1>{'Atualizar a instalação' if ja_instalado else 'Instalar no computador'}</h1>
<p>O Sistema de Chamados {__version__} fica no Menu Iniciar. Não precisa de administrador, e dá para remover em Configurações &gt; Aplicativos.</p>
<label class="marcar"><input type="checkbox" id="area" checked> Criar atalho na Área de Trabalho</label>
<label for="inicio"><b>Quando o Windows ligar</b></label>
<select class="campo" id="inicio">{_opcoes(instalar.INICIOS, instalar.ler_inicio() if ja_instalado else 'fundo')}</select>
<p class="recado" id="situacao" role="status"></p>
<div class="botoes"><button class="btn" id="instalar">Instalar</button><button class="btn claro" id="so-abrir">Só abrir, sem instalar</button></div></section>"""
    return _moldura(corpo, scripts=[SCRIPT_INSTALAR], titulo="Instalar o Sistema de Chamados", classe="instalar")


# ---------- rotas ----------

def _voltar(erro=None, **onde):
    """Volta para o quadro: novo=3 destaca a ficha que acabou de entrar, chamado=3 abre o painel dela."""
    return RedirectResponse("/?" + urlencode({"erro": erro} if erro else onde), status_code=303)


def _tamanho_da_fila(con):
    inventario.sincronizar(con)
    return len(_na_fila(_com_problemas(banco.listar_maquinas(con))))


def criar_rotas(obter_conexao):
    """Liga as rotas da tela ao mesmo banco que a API usa."""
    router = APIRouter(include_in_schema=False)

    @router.get("/", response_class=HTMLResponse)
    def inicio(erro: str | None = None, chamado: int | None = None, novo: int | None = None, fechou: int | None = None, abrir: bool = False,
               maquina: str | None = None, con=Depends(obter_conexao)):
        if programa.perguntar_instalar:
            return pagina_instalacao(instalar.exe_instalado().exists())
        inventario.sincronizar(con)
        return pagina(banco.listar(con), banco.listar_maquinas(con, todas=True), erro, chamado, novo, fechou, abrir, maquina)

    @router.get("/tela/fechados", response_class=HTMLResponse)
    def fechados(con=Depends(obter_conexao)):
        return pagina_fechados(banco.listar(con), _tamanho_da_fila(con))

    @router.get("/tela/maquinas", response_class=HTMLResponse)
    def maquinas(con=Depends(obter_conexao)):
        inventario.sincronizar(con)
        return pagina_maquinas(banco.listar_maquinas(con))

    @router.get("/tela/ajustes", response_class=HTMLResponse)
    def ajustes(con=Depends(obter_conexao)):
        return pagina_ajustes(bool(banco.listar(con)), _tamanho_da_fila(con))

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
              maquina: str = Form(""), problemas: list[str] = Form(default=[]), con=Depends(obter_conexao)):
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
                        list(dict.fromkeys(p["codigo"] for p in marcados)))
        return _voltar(novo=c["id"])

    @router.post("/ui/chamados/{chamado_id}/atender")
    def atender(chamado_id: int, tecnico: str = Form(""), con=Depends(obter_conexao)):
        chamado = banco.buscar(con, chamado_id)
        if not chamado or chamado["status"] != "aberto" or len(tecnico.strip()) < 2:
            return _voltar("Não foi possível atender esse chamado.")
        banco.atender(con, chamado_id, tecnico.strip())
        return _voltar(chamado=chamado_id)

    @router.post("/ui/chamados/{chamado_id}/fechar")
    def fechar(chamado_id: int, solucao: str = Form(""), con=Depends(obter_conexao)):
        chamado = banco.buscar(con, chamado_id)
        if not chamado or chamado["status"] == "fechado" or len(solucao.strip()) < 3:
            return _voltar("Não foi possível fechar esse chamado.")
        banco.fechar(con, chamado_id, solucao.strip())
        return _voltar(fechou=chamado_id)

    return router
