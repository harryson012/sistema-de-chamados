"""Telas e rotas de quem entra no sistema: entrar, criar contas, trocar senha, Ajustes e tarefas que se repetem."""

import socket
from datetime import date
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from . import banco, categorias, contas, tarefas
from .interface import MESES, NOMES_PRIORIDADE, _aviso, _e, _moldura, _opcoes, _porta, pagina_ajustes
from .programa import config, seguro
from .programa.servidor import programa
from .programa.visual import icone


def _ir_para(destino):
    """Só endereços deste sistema: 'ir' vem do endereço da página e não pode levar a outro site."""
    destino = str(destino or "/")
    return destino if destino.startswith("/") and not destino.startswith(("//", "/\\")) and "\n" not in destino and "\r" not in destino else "/"


def _passo(titulo, texto, corpo, erro=""):
    aviso = f"<p class='nota erro' role='alert'>{_e(erro[:1].upper() + erro[1:])}.</p>" if erro else ""
    return _porta(f"<div class='passo-topo'><h1>{titulo}</h1><p>{texto}</p></div>{aviso}{corpo}")


def _campo(nome, rotulo, tipo="text", extra="", ao_lado=""):
    ver = f"<button type='button' class='ver' aria-label='Mostrar a senha' aria-pressed='false'>{icone('olho')}</button>" if tipo == "password" else ""
    caps = "<p class='maiusculas suave' hidden>A tecla Caps Lock está ligada.</p>" if tipo == "password" else ""
    return (f"<div class='rotulo'><div><label for='l-{nome}'>{rotulo}</label>{ao_lado}</div><div class='com-ver'><input class='campo' id='l-{nome}' name='{nome}' type='{tipo}' required maxlength='200' {extra}>{ver}</div>{caps}</div>")


def _forca():
    return "<p class='forca suave' data-forca='l-senha' aria-live='polite'><i><b></b></i><span>Use 8 caracteres ou mais</span></p>"


def pagina_entrar(ir="/", erro="", usuario=""):
    corpo = f"""<form method='post' action='/entrar' class='entrar'><input type='hidden' name='ir' value='{_e(_ir_para(ir))}'>
{_campo('usuario', 'Usuário', extra=f"autocomplete='username' autocapitalize='none' value='{_e(usuario)}'" + ("" if usuario else " autofocus"))}
{_campo('senha', 'Senha', 'password', "autocomplete='current-password'" + (" autofocus" if usuario else ""), "<a href='/recuperar'>Esqueci a senha</a>")}
<label class='marcar'><input type='checkbox' name='lembrar' value='sim'> Continuar conectado por {contas.DIAS_LEMBRADO} dias</label>
<button class='btn acao grande'>Entrar</button></form>"""
    return _passo("Entre na sua conta", "Use o usuário que o administrador criou para você.", corpo, erro)


def pagina_primeira(erro="", nome="", usuario=""):
    corpo = f"""<form method='post' action='/criar-conta' class='entrar'>{_campo('nome', 'Seu nome', extra=f"autocomplete='name' value='{_e(nome or config.carregar()['tecnico'])}' autofocus")}
{_campo('usuario', 'Usuário', extra=f"autocomplete='username' autocapitalize='none' placeholder='Ex.: harry' value='{_e(usuario)}'")}
{_campo('senha', 'Senha', 'password', f"autocomplete='new-password' minlength='{contas.MINIMO_SENHA}'")}{_forca()}
{_campo('repetir', 'Repita a senha', 'password', "autocomplete='new-password'")}
<button class='btn acao grande'>Criar conta</button></form>"""
    return _passo("Crie a conta do administrador", "É a primeira conta do sistema, e é ela que cadastra os outros técnicos.", corpo, erro)


def pagina_recuperar(erro="", usuario=""):
    corpo = f"""<form method='post' action='/recuperar' class='entrar'>{_campo('usuario', 'Usuário', extra=f"autocomplete='username' autocapitalize='none' value='{_e(usuario)}' autofocus")}
{_campo('codigo', 'Código de recuperação', extra="placeholder='XXXXX-XXXXX-XXXXX-XXXXX' autocomplete='off'")}{_campo('senha', 'Senha nova', 'password', f"autocomplete='new-password' minlength='{contas.MINIMO_SENHA}'")}{_forca()}
<button class='btn acao grande'>Trocar a senha</button><a class='voltar' href='/entrar'>Voltar para entrar</a></form>"""
    return _passo("Crie uma senha nova", "Use o código que apareceu quando a conta foi criada. Se não tem o código, um administrador pode trocar a sua senha em Ajustes.", corpo, erro)


def pagina_codigo(conta, codigo, voltar="/"):
    dono = "Guarde este código" if conta["id"] == contas.atual()["id"] or not contas.atual()["id"] else f"Entregue este código a {_e(conta['nome'])}"
    corpo = f"<p class='codigo' id='codigo'>{codigo}</p><div class='entrar'><button type='button' class='btn grande' id='copiar-codigo'>Copiar</button><a class='btn acao grande' href='{_e(voltar)}'>Já guardei, continuar</a></div>"
    return _passo(dono, "Ele troca a senha da conta se ela for esquecida, e aparece só esta vez. Anote num lugar seguro, fora deste computador.", corpo)


def _secao_conta(eu):
    return f"""<section id='conta'><h2>Minha conta</h2><div><p><b>{_e(eu['nome'])}</b>, usuário {_e(eu['usuario'])}, {contas.PAPEIS.get(eu['papel'], '').lower()}</p>
<form method='post' action='/ui/conta/senha' class='em-linha'><input class='campo' type='password' name='atual' required placeholder='Senha atual' aria-label='Senha atual' autocomplete='current-password'>
<input class='campo' type='password' name='nova' required minlength='{contas.MINIMO_SENHA}' placeholder='Senha nova' aria-label='Senha nova' autocomplete='new-password'><button class='btn'>Trocar senha</button></form>
<form method='post' action='/ui/conta/sair'><button class='btn'>Sair da conta</button></form></div></section>"""


def _secao_equipe(eu, lista):
    linhas = ""
    for c in lista:
        situacao = contas.PAPEIS[c["papel"]] + ("" if c["ativa"] else ", desativada")
        outro = contas.TECNICO if c["papel"] == contas.ADMIN else contas.ADMIN
        botoes = "" if c["id"] == eu["id"] else (
            f"<form method='post' action='/ui/contas/{c['id']}/mudar'><button class='btn' name='papel' value='{outro}'>Tornar {contas.PAPEIS[outro].lower()}</button> "
            f"<button class='btn' name='ativa' value='{'nao' if c['ativa'] else 'sim'}'>{'Desativar' if c['ativa'] else 'Ativar'}</button></form>"
            f"<form method='post' action='/ui/contas/{c['id']}/senha' class='em-linha'><input class='campo curta' type='password' name='nova' required minlength='{contas.MINIMO_SENHA}' placeholder='Senha nova' aria-label='Senha nova de {_e(c['nome'])}' autocomplete='new-password'><button class='btn'>Trocar senha</button></form>")
        linhas += f"<div class='conta'><div><b>{_e(c['nome'])}</b><p class='suave'>{_e(c['usuario'])}, {situacao}</p></div>{botoes}</div>"
    return f"""<section id='equipe'><h2>Contas da equipe</h2><div><div class='contas'>{linhas}</div>
<form method='post' action='/ui/contas' class='em-linha'><input class='campo' name='nome' required maxlength='80' placeholder='Nome' aria-label='Nome da conta nova'>
<input class='campo' name='usuario' required maxlength='40' autocapitalize='none' placeholder='Usuário' aria-label='Usuário da conta nova'>
<input class='campo' type='password' name='senha' required minlength='{contas.MINIMO_SENHA}' placeholder='Senha provisória' aria-label='Senha da conta nova' autocomplete='new-password'>
<select class='campo' name='papel' aria-label='Papel da conta nova'>{_opcoes({contas.TECNICO: 'Técnico', contas.ADMIN: 'Administrador'}, contas.TECNICO)}</select><button class='btn'>Criar conta</button></form>
<p>O administrador muda os ajustes e as contas. O técnico atende os chamados.</p></div></section>"""


def _secao_rede(ajustes):
    ligado, onde = ajustes["rede"] == "sim", ""
    if ligado and programa.porta_segura:
        codigo = seguro.impressao()
        onde = f"""<p>Endereço para os outros técnicos: <b>https://{_e(socket.gethostname())}:{programa.porta_segura}/</b></p>
<p>As senhas passam embaralhadas. Na primeira vez, o navegador diz que não conhece este certificado, porque ele foi criado aqui. Para o aviso sumir, instale o arquivo abaixo em cada computador:
abra, clique em Instalar Certificado, Usuário Atual, e escolha a pasta Autoridades de Certificação Raiz Confiáveis.</p>
<div class='botoes'><a class='btn' href='/tela/certificado.cer' download>Baixar o certificado</a></div>
<p class='suave'>Leve o arquivo por um caminho de confiança, como a pasta da equipe. Código dele (SHA-256), para conferir: <span class='impressao'>{codigo}</span></p>"""
    elif ligado:
        onde = f"<p class='alta'>{f'O acesso pela rede não abriu: {_e(programa.erro_rede)}.' if programa.erro_rede else 'O endereço aparece aqui quando o programa abrir de novo.'}</p>"
    return f"""<section><h2>Outros técnicos na rede</h2><div><label class='marcar'><input type='checkbox' id='rede'{' checked' if ligado else ''}> Aceitar outros computadores da rede, com login</label>{onde}
<p>Este computador guarda os chamados e precisa ficar ligado. Na primeira vez, o Windows pergunta se libera o acesso no firewall: escolha Permitir só em redes privadas. É para a rede interna da empresa, não para a internet.</p>
<p class='recado' id='r-rede' role='status'></p></div></section>"""


def _meses_da_agenda(hoje=None):
    """Os doze meses à frente, em cima das faixas."""
    hoje = hoje or date.today()
    return "<div class='meses' aria-hidden='true'>" + "".join(f"<span>{MESES[(hoje.month - 1 + n) % 12][:3]}</span>" for n in range(12)) + "</div>"


def _ano_da_tarefa(t, hoje=None):
    """Uma marca em cada data dos próximos doze meses. Muito frequente, vira uma faixa cheia."""
    hoje = hoje or date.today()
    comeco = hoje.replace(day=1)
    fim, data, marcas = date(comeco.year + 1, comeco.month, 1), date.fromisoformat(t["proxima"]), []
    while data < fim and len(marcas) < 60:
        marcas.append(data)
        data = tarefas.seguinte(data, t["cada"], t["unidade"], t["dia"])

    def onde(d):  # cada mês ocupa um doze avos, tenha 28 ou 31 dias
        return 100 * ((d.year - comeco.year) * 12 + d.month - comeco.month + (d.day - 1) / 31) / 12
    if len(marcas) >= 60:
        dentro = f"<i class='cheia' style='left:{onde(marcas[0]):.1f}%'></i>"
    else:
        dentro = "".join(f"<i style='left:{onde(d):.1f}%;--k:{k}' title='{d:%d/%m/%Y}'></i>" for k, d in enumerate(marcas))
    return f"<div class='faixa' role='img' aria-label='{len(marcas)} vezes nos próximos doze meses'>{dentro}</div>" if len(marcas) < 60 else f"<div class='faixa' role='img' aria-label='Repete o ano todo'>{dentro}</div>"


def pagina_tarefas(lista, erro="", recado=""):
    itens = "".join(f"""<article class='repete' style='--n:{n}'><time datetime='{t['proxima']}'><b>{date.fromisoformat(t['proxima']).day}</b>{MESES[date.fromisoformat(t['proxima']).month - 1][:3]}</time><div><h3>{_e(t['titulo'])}</h3><p class='suave'>{tarefas.frequencia(t)}, próxima em {date.fromisoformat(t['proxima']):%d/%m/%Y}. Prioridade {NOMES_PRIORIDADE[t['prioridade']].lower()}, {_e(t['categoria'])}</p></div>
<form method='post' action='/ui/tarefas/{t['id']}/excluir'><button class='btn'>Excluir</button></form>{_ano_da_tarefa(t)}</article>""" for n, t in enumerate(lista))
    aviso = _aviso(_e(erro), True) if erro else _aviso(_e(recado)) if recado else ""
    corpo = f"""<div class='avisos'>{aviso}</div><main class='tela com-lado'><div class='trabalho'><div><h1>Tarefas que se repetem</h1><p class='suave'>No dia marcado, o chamado abre sozinho. Se o da vez anterior ainda está aberto, não abre outro.</p></div>
{f"<section class='agenda'>{_meses_da_agenda()}{itens}</section>" if itens else "<p>Nenhuma ainda. Um exemplo: limpeza dos computadores, a cada 3 meses.</p>"}</div>
<aside class='lado'><h2>Nova tarefa</h2><form method='post' action='/ui/tarefas' class='excel'><label>Título<input class='campo' name='titulo' required minlength='3' maxlength='120' placeholder='Ex.: Limpeza dos computadores'></label>
<label>O que fazer<textarea class='campo' name='descricao' maxlength='5000'></textarea></label>
<label>A cada<span class='em-linha'><input class='campo curto' type='number' name='cada' min='1' max='365' value='1' required><select class='campo' name='unidade' style='width:auto'>{_opcoes({'dia': 'dias', 'semana': 'semanas', 'mes': 'meses'}, 'mes')}</select></span></label>
<label>Primeira vez<input class='campo' type='date' name='comeca' required min='{date.today().isoformat()}'></label>
<label>Prioridade<select class='campo' name='prioridade'>{_opcoes(NOMES_PRIORIDADE, 'baixa')}</select></label>
<label>Categoria<select class='campo' name='categoria'><option value=''>Automática</option>{_opcoes({c: c for c in categorias.lista()}, '')}</select></label><button class='btn acao'>Criar tarefa</button></form></aside></main>"""
    return _moldura(corpo, "/tela/tarefas")


def criar_rotas(obter_conexao):
    router = APIRouter(include_in_schema=False)

    def so_admin():
        if contas.atual()["papel"] != contas.ADMIN:
            raise HTTPException(403, "Só o administrador pode fazer isso")

    def ajustes(recado="", erro=""):
        return RedirectResponse("/tela/ajustes?" + urlencode({"erro": erro} if erro else {"recado": recado}), status_code=303)

    def com_sessao(resposta, con, conta, lembrar, pedido):
        codigo = contas.abrir_sessao(con, conta["id"], lembrar)
        resposta.set_cookie(contas.COOKIE, codigo, max_age=contas.DIAS_LEMBRADO * 86400 if lembrar else None, httponly=True, samesite="lax", path="/", secure=pedido.url.scheme == "https")
        return resposta

    def origem(pedido):
        return pedido.client.host if pedido.client else ""

    @router.get("/entrar", response_class=HTMLResponse)
    def entrar(ir: str = "/", con=Depends(obter_conexao)):
        if contas.atual()["id"]:
            return RedirectResponse(_ir_para(ir), status_code=303)
        if not contas.tem_conta(con):
            if not contas.e_local():
                return HTMLResponse(_passo("Ainda não dá para entrar", "Abra o Sistema de Chamados no computador onde ele está instalado e crie a conta do administrador.", ""), 403)
            return pagina_primeira()
        return pagina_entrar(ir)

    @router.post("/entrar", response_class=HTMLResponse)
    def fazer_login(pedido: Request, usuario: str = Form(""), senha: str = Form(""), lembrar: str = Form(""), ir: str = Form("/"), con=Depends(obter_conexao)):
        try:
            conta = contas.conferir_acesso(con, usuario, senha, origem(pedido))
        except ValueError as erro:
            return HTMLResponse(pagina_entrar(ir, str(erro), usuario), 429 if isinstance(erro, contas.Bloqueado) else 401)
        return com_sessao(RedirectResponse(_ir_para(ir), status_code=303), con, conta, lembrar == "sim", pedido)

    @router.post("/criar-conta", response_class=HTMLResponse)
    def primeira_conta(pedido: Request, nome: str = Form(""), usuario: str = Form(""), senha: str = Form(""), repetir: str = Form(""), con=Depends(obter_conexao)):
        """Só a primeira, e só no próprio computador. As outras são criadas pelo administrador."""
        if not contas.e_local() or contas.tem_conta(con):
            raise HTTPException(403, "A conta do administrador já existe")
        try:
            if senha != repetir:
                raise ValueError("as duas senhas estão diferentes")
            conta, codigo = contas.criar(con, nome, usuario, senha, contas.ADMIN)
        except ValueError as erro:
            return HTMLResponse(pagina_primeira(str(erro), nome, usuario), 400)
        return com_sessao(HTMLResponse(pagina_codigo(conta, codigo)), con, conta, False, pedido)

    @router.get("/recuperar", response_class=HTMLResponse)
    def tela_recuperar():
        return pagina_recuperar()

    @router.post("/recuperar", response_class=HTMLResponse)
    def usar_codigo(pedido: Request, usuario: str = Form(""), codigo: str = Form(""), senha: str = Form(""), con=Depends(obter_conexao)):
        try:
            conta, novo = contas.recuperar(con, usuario, codigo, senha, origem(pedido))
        except ValueError as erro:
            return HTMLResponse(pagina_recuperar(str(erro), usuario), 429 if isinstance(erro, contas.Bloqueado) else 401)
        return com_sessao(HTMLResponse(pagina_codigo(conta, novo)), con, conta, False, pedido)

    @router.post("/ui/conta/sair")
    def sair(pedido: Request, con=Depends(obter_conexao)):
        contas.fechar_sessao(con, pedido.cookies.get(contas.COOKIE))
        resposta = RedirectResponse("/entrar", status_code=303)
        resposta.delete_cookie(contas.COOKIE, path="/")
        return resposta

    @router.post("/ui/conta/senha")
    def minha_senha(pedido: Request, atual: str = Form(""), nova: str = Form(""), con=Depends(obter_conexao)):
        eu = contas.atual()
        try:
            contas.conferir_acesso(con, eu["usuario"], atual, origem(pedido))
            contas.trocar_senha(con, eu["id"], nova, manter=pedido.cookies.get(contas.COOKIE) or "")
        except ValueError as erro:
            return ajustes(erro="A senha não foi trocada: " + str(erro).replace("usuário ou senha errados", "a senha atual está errada") + ".")
        return ajustes("Senha trocada.")

    @router.post("/ui/contas", response_class=HTMLResponse)
    def nova_conta(nome: str = Form(""), usuario: str = Form(""), senha: str = Form(""), papel: str = Form(contas.TECNICO), con=Depends(obter_conexao)):
        so_admin()
        try:
            conta, codigo = contas.criar(con, nome, usuario, senha, papel)
        except ValueError as erro:
            return ajustes(erro=f"A conta não foi criada: {erro}.")
        return pagina_codigo(conta, codigo, "/tela/ajustes#equipe")

    @router.post("/ui/contas/{conta_id}/mudar")
    def mudar_conta(conta_id: int, papel: str | None = Form(None), ativa: str | None = Form(None), con=Depends(obter_conexao)):
        so_admin()
        try:
            contas.mudar(con, conta_id, papel, None if ativa is None else ativa == "sim")
        except ValueError as erro:
            return ajustes(erro=f"A conta não foi mudada: {erro}.")
        return ajustes("Conta mudada.")

    @router.post("/ui/contas/{conta_id}/senha", response_class=HTMLResponse)
    def senha_de_outro(conta_id: int, nova: str = Form(""), con=Depends(obter_conexao)):
        so_admin()
        try:
            contas.trocar_senha(con, conta_id, nova)
        except ValueError as erro:
            return ajustes(erro=f"A senha não foi trocada: {erro}.")
        return pagina_codigo(contas.buscar(con, conta_id), contas.novo_codigo(con, conta_id), "/tela/ajustes#equipe")

    @router.get("/tela/ajustes", response_class=HTMLResponse)
    def tela_ajustes(recado: str = "", erro: str = "", con=Depends(obter_conexao)):
        eu = contas.atual()
        admin = eu["papel"] == contas.ADMIN
        antes = _secao_conta(eu) + (_secao_equipe(eu, contas.listar(con)) if admin else "")
        if admin:
            antes += ("<section><h2>Tarefas que se repetem</h2><div><p>Chamados que abrem sozinhos, como a limpeza dos computadores a cada 3 meses.</p>"
                      "<a class='btn' href='/tela/tarefas'>Ver as tarefas</a></div></section>")
        if admin and contas.e_local():
            antes += _secao_rede(config.carregar())
        aviso = _aviso(_e(erro), True) if erro else _aviso(_e(recado)) if recado else ""
        return pagina_ajustes(bool(banco.listar(con)), aviso, antes, admin and contas.e_local())

    @router.get("/tela/certificado.cer")
    def certificado():
        dados = seguro.para_instalar()
        if not dados:
            raise HTTPException(404, "Ligue o acesso pela rede primeiro")
        return Response(dados, media_type="application/x-x509-ca-cert", headers={"Content-Disposition": 'attachment; filename="sistema-de-chamados.cer"'})

    @router.get("/tela/tarefas", response_class=HTMLResponse)
    def tela_tarefas(recado: str = "", erro: str = "", con=Depends(obter_conexao)):
        so_admin()
        return pagina_tarefas(tarefas.listar(con), erro, recado)

    @router.post("/ui/tarefas")
    def nova_tarefa(titulo: str = Form(""), descricao: str = Form(""), prioridade: str = Form("baixa"), categoria: str = Form(""), cada: int = Form(1), unidade: str = Form("mes"),
                    comeca: str = Form(""), con=Depends(obter_conexao)):
        so_admin()
        try:
            tarefas.criar(con, titulo, descricao, prioridade if prioridade in NOMES_PRIORIDADE else "baixa", categoria, cada, unidade, comeca)
        except ValueError as erro:
            return RedirectResponse("/tela/tarefas?" + urlencode({"erro": f"A tarefa não foi criada: {erro}."}), status_code=303)
        return RedirectResponse("/tela/tarefas?" + urlencode({"recado": "Tarefa criada."}), status_code=303)

    @router.post("/ui/tarefas/{tarefa_id}/excluir")
    def excluir_tarefa(tarefa_id: int, con=Depends(obter_conexao)):
        so_admin()
        tarefas.excluir(con, tarefa_id)
        return RedirectResponse("/tela/tarefas?" + urlencode({"recado": "Tarefa excluída. Os chamados que ela abriu continuam."}), status_code=303)

    return router
