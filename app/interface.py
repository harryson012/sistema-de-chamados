"""Telas do sistema de chamados, geradas no servidor: Chamados (/), Máquinas, Ajustes e a de instalação.

Os formulários enviam para as rotas /ui/..., que gravam no banco e voltam para a tela.
O JavaScript só completa: mostra os problemas da máquina escolhida e fala com o programa.
"""

import html
import json
import platform
import socket
from datetime import datetime
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from . import NOVIDADES, __version__, banco, maquinas as inventario, problemas as regras, relatorio
from .programa import atualizar, config, instalar
from .programa.servidor import programa
from .programa.visual import (ESTILO, FAVICON, LOGO, SCRIPT, SCRIPT_AJUSTES, SCRIPT_BUSCA, SCRIPT_FORMULARIO, SCRIPT_INSTALAR,
                              SCRIPT_MODO, icone)

NOMES_STATUS = {"aberto": "Aberto", "em_atendimento": "Em atendimento", "fechado": "Fechado"}
NOMES_PRIORIDADE = {"alta": "Alta", "media": "Média", "baixa": "Baixa"}
COR_STATUS = {"aberto": "s-desatualizado", "em_atendimento": "s-antigo", "fechado": "s-ok"}
TELAS = (("/", "painel", "Chamados"), ("/tela/maquinas", "ativos", "Máquinas"), ("/tela/ajustes", "ajustes", "Ajustes"))
SEM_RESPONSAVEL = "Inventário de Máquinas"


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


# ---------- moldura ----------

def _moldura(corpo, atual="", scripts=(), titulo=config.NOME, simples=False):
    """O título é igual em todas as telas: é por ele que o programa reconhece a própria janela."""
    ajustes = config.carregar()
    abas = acoes = rodape = ""
    if not simples:
        abas = "<nav class='abas'>" + "".join(
            f"<a class='aba' href='{destino}' title='{nome}'{' aria-current=page' if destino == atual else ''}>{icone(desenho)}<span>{nome}</span></a>"
            for destino, desenho, nome in TELAS) + "</nav>"
        acoes = f"""<a class='acao' href='{_e(_relatar())}' target='_blank' rel='noopener' title='Enviar relatório de problema'>{icone('enviar')}<span>Enviar relatório</span></a>
<button class='acao' id='b-atualizar' title='Procurar versão nova'>{icone('atualizar')}<span>Atualizar</span></button>"""
        rodape = f"""<dialog id='d-atualizar'><h2>Atualizar</h2><p id='t-atualizar' role='status'></p>
<div class='barra' id='barra-atualizar' hidden><i class='ok' style='width:0'></i></div>
<div class='botoes'><button class='btn claro' data-fechar>Fechar</button><button class='btn' id='instalar-versao' hidden>Atualizar agora</button></div></dialog>
{_novidades()}<footer>Sistema de Chamados {__version__}, github.com/{atualizar.REPOSITORIO}</footer>"""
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
<body>
<header class="nav"><div class="marca">{LOGO}<div><strong>Chamados</strong><span>suporte de TI</span></div></div>
{abas}<div class="acoes"{' style="margin-left:auto"' if simples else ''}>{acoes}
<button class="modo" aria-label="Trocar entre modo claro e escuro" title="Modo claro ou escuro">{icone('modo')}</button></div></header>
<main><div class="vista">{corpo}</div></main>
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


def _numero(cor, desenho, valor, texto):
    return f"<div class='cartao numero'><span class='caixa {cor}'>{icone(desenho)}</span><strong>{_e(valor)}</strong><span>{_e(texto)}</span></div>"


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


def _botao_abrir(m, classe="btn"):
    """Um clique registra o chamado já com os problemas."""
    return (f"<form method='post' action='/ui/maquinas/abrir'><input type='hidden' name='maquina' value='{_e(m['identidade'])}'>"
            f"<button class='{classe}'>Abrir chamado</button></form>")


def _aviso_desta_maquina(m):
    if not m or not m["novos"]:
        return ""
    grave = " grave" if any(p["prioridade"] == "alta" for p in m["novos"]) else " duvida"
    textos = "; ".join(p["texto"].split(". ")[0].rstrip(".") for p in m["novos"])
    return (f"<div class='aviso{grave}'>{icone('alerta')}<div class='texto'>Este computador tem {_quantos(len(m['novos']), 'problema', 'problemas')} sem chamado"
            f"<small>{_e(textos)}</small></div>{_botao_abrir(m)}</div>")


# ---------- chamados ----------

def _acoes(c):
    if c["status"] == "aberto":
        return (f"<form method='post' action='/ui/chamados/{c['id']}/atender'>"
                "<input class='campo' name='tecnico' placeholder='Nome do técnico' aria-label='Nome do técnico' required minlength='2'>"
                "<button class='btn'>Atender</button></form>")
    if c["status"] == "em_atendimento":
        return (f"<form method='post' action='/ui/chamados/{c['id']}/fechar'>"
                "<input class='campo' name='solucao' placeholder='O que foi feito?' aria-label='O que foi feito?' required minlength='3'>"
                "<button class='btn'>Fechar chamado</button></form>")
    return f"<div class='maquina'><b>Solução:</b> {_e(c['solucao'])}</div>"


def _chamado(c, maquinas):
    m = maquinas.get(c["maquina"])
    maquina = ""
    if m:
        serie = f", nº de série {_e(m['serie'])}" if m["serie"] else ""
        maquina = f"<div class='maquina'><b>Máquina:</b> {_e(_nome_maquina(m))}{serie}</div>"
    tecnico = f", técnico {_e(c['tecnico'])}" if c["tecnico"] else ""
    return f"""<article class='cartao chamado {_e(c['prioridade'])}' id='chamado-{c['id']}'>
<div class='chamado-topo'><b>#{c['id']}</b><h2>{_e(c['titulo'])}</h2>
<span class='etiqueta p-{_e(c['prioridade'])}'>Prioridade {NOMES_PRIORIDADE.get(c['prioridade'], _e(c['prioridade'])).lower()}</span>
<span class='etiqueta {COR_STATUS.get(c['status'], '')}'>{NOMES_STATUS.get(c['status'], _e(c['status']))}</span></div>
<p>{_e(c['descricao'])}</p><div class='meta'>{_e(c['solicitante'])}, aberto em {_data(c['aberto_em'])}{tecnico}</div>
{maquina}{_acoes(c)}</article>"""


def _grafico_prioridade(dados):
    por_prioridade = dados["por_prioridade"]
    maior = max(por_prioridade.values(), default=0) or 1
    return "".join(
        f"<div class='trilho'><span>{NOMES_PRIORIDADE[chave]}</span><div class='barra'><i class='{cor}' style='width:{por_prioridade.get(chave, 0) / maior * 100:.0f}%"
        f"{'' if por_prioridade.get(chave) else ';border:0'}'></i></div><b>{por_prioridade.get(chave, 0)}</b></div>"
        for chave, cor in (("alta", "critico"), ("media", "atencao"), ("baixa", "ok")))


def _escolha_maquina(maquinas, escolhida, desta):
    """Campo do formulário. Só aparece depois que o inventário mandou alguma máquina."""
    if not maquinas:
        return ""
    ordem = sorted(maquinas, key=lambda m: m is not desta)
    opcoes = "".join(f"<option value='{_e(m['identidade'])}'{' selected' if m['identidade'] == escolhida else ''}>"
                     f"{'Este computador: ' if m is desta else ''}{_e(_nome_maquina(m))}</option>" for m in ordem)
    dados = {m["identidade"]: {"responsavel": m["responsavel"], "problemas": [
        {"codigo": p["codigo"], "texto": p["texto"], "chamado": m["problemas_em_chamado"].get(p["codigo"])} for p in m["problemas"]]} for m in maquinas}
    seguro = json.dumps(dados, ensure_ascii=False).replace("<", "\\u003c")
    return (f"<label>Máquina (opcional)<select class='campo' name='maquina' id='maquina'><option value=''>Nenhuma</option>{opcoes}</select></label>"
            f"<div class='problemas' id='problemas' hidden></div><script type='application/json' id='dados-maquinas'>{seguro}</script>")


def pagina(chamados, todos, status_atual=None, erro=None, maquinas=(), escolhida=None, conhecidas=None):
    dados, maquinas = relatorio.gerar(todos), _com_problemas(list(maquinas))
    desta = _desta_maquina(maquinas)
    por_codigo = {m["identidade"]: m for m in conhecidas or maquinas}
    por_status = dados["por_status"]
    lista = "".join(_chamado(c, por_codigo) for c in reversed(chamados)) or "<div class='cartao'>Nenhum chamado por aqui.</div>"
    abas = "".join(f"<a class='chip{' ativa' if (status_atual or '') == chave else ''}' href='/{'?status=' + chave if chave else ''}'>{nome}</a>"
                   for chave, nome in [("", "Todos"), *NOMES_STATUS.items()])
    outras = sum(bool(m["novos"]) for m in maquinas if m is not desta)
    corpo = "".join([
        f"<div class='aviso duvida' role='alert'>{icone('alerta')}<span>{_e(erro)}</span></div>" if erro else "",
        _aviso_desta_maquina(desta),
        f"<div class='aviso'>{icone('ativos')}<div class='texto'>{'Outra máquina tem' if outras == 1 else f'Outras {outras} máquinas têm'} problema sem chamado</div>"
        "<a class='btn' href='/tela/maquinas'>Ver máquinas</a></div>" if outras else "",
        "<section class='numeros'>",
        _numero("c-lar", "alerta", por_status.get("aberto", 0), "abertos"),
        _numero("c-ama", "drivers", por_status.get("em_atendimento", 0), "em atendimento"),
        _numero("c-verd", "certo", por_status.get("fechado", 0), "fechados"),
        _numero("c-verm", "atualizar", _tempo(dados["tempo_medio_resolucao_min"]), "tempo médio até resolver"),
        "</section>"])
    corpo += f"""<div class='linhas'><div>
<section class='cartao'><h3>Abrir chamado</h3><form method='post' action='/ui/chamados' class='formulario'>
{_escolha_maquina(maquinas, escolhida, desta)}
<label>Título<input class='campo' id='titulo' name='titulo' minlength='3' maxlength='120' required placeholder='Ex.: Impressora não imprime'></label>
<label>Descrição<textarea class='campo' id='descricao' name='descricao' minlength='3' required placeholder='O que está acontecendo?'></textarea></label>
<label>Solicitante<input class='campo' id='solicitante' name='solicitante' required minlength='2' placeholder='Nome e setor'></label>
<label>Prioridade<select class='campo' name='prioridade'><option value=''>Automática</option>{_opcoes(NOMES_PRIORIDADE, '')}</select></label>
<button class='btn'>Abrir chamado</button></form></section>
<section class='cartao'><h3>Chamados por prioridade</h3>{_grafico_prioridade(dados)}</section></div>
<div><nav class='abas-lista'>{abas}</nav>{lista}</div></div>"""
    return _moldura(corpo, "/", [SCRIPT_FORMULARIO])


# ---------- tela Máquinas ----------

def _linha_maquina(m):
    textos = "".join(
        f"<li>{_e(p['texto'])}" + (f"<small>chamado #{m['problemas_em_chamado'][p['codigo']]}</small>" if p["codigo"] in m["problemas_em_chamado"] else "") + "</li>"
        for p in m["problemas"])
    dono = _e(m["responsavel"]) + (f"<small>{_e(m['setor'])}</small>" if m["setor"] else "")
    formulario = f"/?maquina={quote(m['identidade'])}"
    botao = (_botao_abrir(m, "btn mini") + f"<a href='{formulario}'>Outro assunto</a>") if m["novos"] else f"<a class='btn claro mini' href='{formulario}'>Abrir chamado</a>"
    situacao = "sem-chamado" if m["novos"] else "problema" if m["problemas"] else "ok"
    return (f"<tr data-situacao='{situacao}'><td><b>{_e(m['nome'] or '-')}</b><small>{_e(m['tipo'])}</small></td>"
            f"<td>{_e(m['fabricante'])} {_e(m['modelo'])}<small>{_e(m['detalhes'])}</small></td><td class='fixo'>{_e(m['serie'] or '-')}</td><td>{dono}</td>"
            f"<td>{f'<ul class=avisos>{textos}</ul>' if textos else 'Nenhum'}</td><td class='qtd'>{m['chamados_pendentes']}</td><td class='fixo'>{botao}</td></tr>")


def pagina_maquinas(maquinas):
    topo = "<div class='vista-topo'><h1>Máquinas</h1><p>Vêm do Inventário de Máquinas, com os problemas que ele encontrou em cada uma.</p></div>"
    if not maquinas:
        return _moldura(topo + f"""<div class='aviso duvida'>{icone('alerta')}<div class='texto'>Nenhuma máquina ainda<small>Abra o Inventário de Máquinas 1.7.0
ou mais novo neste computador e espere a leitura terminar. As máquinas aparecem aqui sozinhas.</small></div>
<a class='btn' href='https://github.com/harryson012/inventario-de-maquinas/releases/latest' target='_blank' rel='noopener'>Baixar o inventário</a></div>""", "/tela/maquinas")
    _com_problemas(maquinas)
    com, sem = sum(bool(m["problemas"]) for m in maquinas), sum(bool(m["novos"]) for m in maquinas)
    ordem = sorted(maquinas, key=lambda m: (not m["novos"], not m["problemas"]))
    corpo = topo + "<section class='numeros'>" + _numero("c-ama", "ativos", len(maquinas), "máquinas") + \
        _numero("c-lar" if com else "c-verd", "alerta", com, "com problema") + \
        _numero("c-verm" if sem else "c-verd", "mais", sem, "com problema sem chamado") + "</section>"
    cabecalho = "".join(f"<th>{t}</th>" for t in ("Nome", "Modelo", "Nº de série", "Responsável", "Problemas", "Chamados", ""))
    corpo += f"""<div class='filtravel' style='display:grid;gap:14px'><div class='ferramentas'><input class='busca' type='search' placeholder='Buscar máquina' aria-label='Buscar máquina'>
<button class='chip' data-situacao='' aria-pressed='true'>Todas ({len(maquinas)})</button>
<button class='chip' data-situacao='sem-chamado' aria-pressed='false'>Sem chamado ({sem})</button>
<button class='chip' data-situacao='ok' aria-pressed='false'>Sem problema ({len(maquinas) - com})</button></div>
<div class='cartao tabela' style='margin:0'><table><thead><tr>{cabecalho}</tr></thead><tbody>{''.join(map(_linha_maquina, ordem))}</tbody></table>
<p class='nada' hidden>Nenhuma máquina com esse filtro.</p></div></div>"""
    return _moldura(corpo, "/tela/maquinas", [SCRIPT_BUSCA])


# ---------- telas Ajustes e instalação ----------

def pagina_ajustes(tem_chamados):
    ajustes, instalado = config.carregar(), instalar.esta_instalado()
    cores = "".join(f"<button class='cor' data-cor='{c}' aria-pressed='{str(c == ajustes['cor']).lower()}'><i data-amostra='{c}'></i>{nome}</button>"
                    for c, nome in config.CORES.items())

    def marcado(chave):
        return " checked" if ajustes[chave] == "sim" else ""
    trazer = "" if tem_chamados else """<section class='cartao'><h3>Chamados da versão antiga</h3>
<p>Até a versão 1.2.0, os chamados ficavam no arquivo chamados.db, na pasta do programa. Escolha esse arquivo para continuar de onde parou.</p>
<button class='btn claro' id='trazer' style='margin:0'>Escolher o chamados.db</button><input type='file' id='arquivo' accept='.db' hidden>
<p class='recado' id='r-trazer' role='status'></p></section>"""
    corpo = f"""<div class='vista-topo'><h1>Ajustes</h1><p>Valem para este usuário do Windows.</p></div><div class='ajustes'>
<section class='cartao larga'><h3>Cor do programa</h3><div class='cores'>{cores}</div>
<div class='linha' style='margin-top:18px'><label for='modo' style='font-weight:700'>Modo</label>
<select class='campo' id='modo' style='flex:0 1 260px'>{_opcoes(config.MODOS, ajustes['modo'])}</select></div><p class='recado' id='r-aparencia' role='status'></p></section>
<section class='cartao'><h3>Iniciar e atualizar</h3>{'' if instalado else '<p>Instale o programa para iniciar com o Windows e atualizar sozinho.</p>'}
<label for='inicio' style='font-weight:700'>Quando o Windows ligar</label>
<select class='campo' id='inicio' style='margin:6px 0 14px'{'' if instalado else ' disabled'}>{_opcoes(instalar.INICIOS, instalar.ler_inicio())}</select>
<label class='marcar'><input type='checkbox' id='relogio'{marcado('relogio')}> Continuar ao lado do relógio quando eu fechar a janela</label>
<label class='marcar'><input type='checkbox' id='atualizar-sozinho'{marcado('atualizar_sozinho')}{'' if instalado else ' disabled'}> Atualizar sozinho quando a janela estiver fechada</label>
<p class='recado' id='r-inicio' role='status'></p></section>
<section class='cartao'><h3>Máquina sem contato</h3><p>O inventário avisa cada vez que roda numa máquina. Depois de quantos dias sem aviso isso vira problema?</p>
<input class='campo' type='number' id='dias' min='1' max='3650' value='{_e(ajustes['dias_sem_contato'])}' aria-label='Dias sem contato' style='max-width:140px'>
<p class='recado' id='r-dias' role='status'></p></section>{trazer}
<section class='cartao'><h3>Sobre</h3><p>Versão {__version__}, {'instalado neste computador' if instalado else 'aberto sem instalar'}. Endereço: {_e(programa.endereco)}.
O sistema só atende este computador. Para programadores: <a href='/docs' target='_blank' style='color:inherit'>documentação da API</a>.</p>
<button class='btn claro' id='abrir-pasta' style='margin:0'>Abrir a pasta dos dados</button><p class='recado' id='r-sobre' role='status'></p></section></div>"""
    return _moldura(corpo, "/tela/ajustes", [SCRIPT_AJUSTES])


def pagina_instalacao(ja_instalado):
    corpo = f"""<div class="palco"><section class="cartao"><div class="montagem" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
<h1>{'Atualizar a instalação' if ja_instalado else 'Instalar no computador'}</h1><p>O Sistema de Chamados {__version__} fica no Menu Iniciar. Não precisa de administrador,
e dá para remover em Configurações &gt; Aplicativos.</p>
<label class="marcar"><input type="checkbox" id="area" checked> Criar atalho na Área de Trabalho</label>
<label for="inicio" style="font-weight:700">Quando o Windows ligar</label>
<select class="campo" id="inicio" style="margin:6px 0 4px">{_opcoes(instalar.INICIOS, instalar.ler_inicio() if ja_instalado else 'fundo')}</select>
<p class="recado" id="situacao" role="status"></p>
<div class="botoes"><button class="btn claro" id="so-abrir">Só abrir, sem instalar</button><button class="btn" id="instalar">Instalar</button></div></section></div>"""
    return _moldura(corpo, scripts=[SCRIPT_INSTALAR], titulo="Instalar o Sistema de Chamados", simples=True)


# ---------- rotas ----------

def _voltar(erro=None, chamado=None):
    destino = "/" + (f"?erro={quote(erro)}" if erro else "") + (f"#chamado-{chamado}" if chamado else "")
    return RedirectResponse(destino, status_code=303)


def criar_rotas(obter_conexao):
    """Liga as rotas da tela ao mesmo banco que a API usa."""
    router = APIRouter(include_in_schema=False)

    @router.get("/", response_class=HTMLResponse)
    def inicio(status: str | None = None, erro: str | None = None, maquina: str | None = None, con=Depends(obter_conexao)):
        if programa.perguntar_instalar:
            return pagina_instalacao(instalar.exe_instalado().exists())
        inventario.sincronizar(con)
        if status not in NOMES_STATUS:
            status = None
        return pagina(banco.listar(con, status), banco.listar(con), status, erro,
                      banco.listar_maquinas(con), maquina, banco.listar_maquinas(con, todas=True))

    @router.get("/tela/maquinas", response_class=HTMLResponse)
    def maquinas(con=Depends(obter_conexao)):
        inventario.sincronizar(con)
        return pagina_maquinas(banco.listar_maquinas(con))

    @router.get("/tela/ajustes", response_class=HTMLResponse)
    def ajustes(con=Depends(obter_conexao)):
        return pagina_ajustes(bool(banco.listar(con)))

    @router.post("/ui/maquinas/abrir")
    def abrir_da_maquina(maquina: str = Form(""), con=Depends(obter_conexao)):
        """Um clique: lê o inventário de novo e registra os problemas que ainda não têm chamado."""
        inventario.sincronizar(con)
        m = banco.buscar_maquina(con, maquina)
        if not m:
            return _voltar("Essa máquina não está mais na lista.")
        novos = _com_problemas([m])[0]["novos"]
        if not novos:
            return _voltar("Os problemas dessa máquina já estão em chamados ou foram resolvidos.")
        titulo, descricao, prioridade = regras.montar_chamado(m, novos)
        c = banco.criar(con, titulo, descricao, m["responsavel"] or SEM_RESPONSAVEL, prioridade, maquina, [p["codigo"] for p in novos])
        return _voltar(chamado=c["id"])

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
        return _voltar(chamado=c["id"])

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
        return _voltar(chamado=chamado_id)

    return router
