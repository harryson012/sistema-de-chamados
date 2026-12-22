"""Tela web do sistema de chamados, gerada no servidor (sem JavaScript).

A página principal (/) mostra o painel, o formulário para abrir chamados e a
lista com botões de atender e fechar. Os formulários enviam para as rotas
/ui/..., que gravam no banco e voltam para a página principal.
"""

import html
from datetime import datetime
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from . import banco, relatorio

router = APIRouter(include_in_schema=False)

NOMES_STATUS = {"aberto": "Aberto", "em_atendimento": "Em atendimento", "fechado": "Fechado"}
NOMES_PRIORIDADE = {"alta": "Alta", "media": "Média", "baixa": "Baixa"}


def _e(valor):
    return html.escape("" if valor is None else str(valor))


def _data(iso):
    if not iso:
        return ""
    return datetime.fromisoformat(iso).strftime("%d/%m %H:%M")


def _tempo(minutos):
    if minutos is None:
        return "—"
    if minutos < 60:
        return f"{minutos:.0f} min"
    return f"{minutos / 60:.1f} h".replace(".", ",")


def _cards(dados):
    por_status = dados["por_status"]
    itens = [
        ("Abertos", por_status.get("aberto", 0), "aberto"),
        ("Em atendimento", por_status.get("em_atendimento", 0), "em_atendimento"),
        ("Fechados", por_status.get("fechado", 0), "fechado"),
        ("Tempo médio de resolução", _tempo(dados["tempo_medio_resolucao_min"]), "tempo"),
    ]
    return "".join(
        f"<div class='card {classe}'><div class='card-titulo'>{titulo}</div>"
        f"<div class='card-valor'>{_e(valor)}</div></div>"
        for titulo, valor, classe in itens
    )


def _grafico_prioridade(dados):
    por_prioridade = dados["por_prioridade"]
    maior = max(por_prioridade.values(), default=0) or 1
    linhas = []
    for chave in ("alta", "media", "baixa"):
        qtd = por_prioridade.get(chave, 0)
        linhas.append(
            f"<div class='grafico-linha'><span class='grafico-nome'>{NOMES_PRIORIDADE[chave]}</span>"
            f"<div class='grafico-trilho'><div class='grafico-barra {chave}' "
            f"style='width:{qtd / maior * 100:.0f}%'></div></div>"
            f"<span class='grafico-qtd'>{qtd}</span></div>"
        )
    return "".join(linhas)


def _abas(status_atual):
    abas = [("", "Todos")] + list(NOMES_STATUS.items())
    return "".join(
        f"<a class='aba{' ativa' if (status_atual or '') == chave else ''}' "
        f"href='/{'?status=' + chave if chave else ''}'>{nome}</a>"
        for chave, nome in abas
    )


def _acoes(c):
    if c["status"] == "aberto":
        return (f"<form class='acao' method='post' action='/ui/chamados/{c['id']}/atender'>"
                "<input name='tecnico' placeholder='Nome do técnico' required minlength='2'>"
                "<button class='botao azul'>Atender</button></form>")
    if c["status"] == "em_atendimento":
        return (f"<form class='acao' method='post' action='/ui/chamados/{c['id']}/fechar'>"
                "<input name='solucao' placeholder='O que foi feito?' required minlength='3'>"
                "<button class='botao verde'>Fechar</button></form>")
    return f"<div class='solucao'><strong>Solução:</strong> {_e(c['solucao'])}</div>"


def _chamado(c):
    tecnico = f" · Técnico {_e(c['tecnico'])}" if c["tecnico"] else ""
    return f"""
<article class='chamado'>
  <div class='chamado-topo'>
    <span class='numero'>#{c['id']}</span>
    <h3>{_e(c['titulo'])}</h3>
    <span class='selo prioridade {c['prioridade']}'>{NOMES_PRIORIDADE.get(c['prioridade'], _e(c['prioridade']))}</span>
    <span class='selo status {c['status']}'>{NOMES_STATUS.get(c['status'], _e(c['status']))}</span>
  </div>
  <p class='descricao'>{_e(c['descricao'])}</p>
  <div class='meta'>{_e(c['solicitante'])} · Aberto em {_data(c['aberto_em'])}{tecnico}</div>
  {_acoes(c)}
</article>"""


def pagina(chamados, todos, status_atual=None, erro=None):
    dados = relatorio.gerar(todos)
    lista = "".join(_chamado(c) for c in reversed(chamados)) or \
        "<p class='vazio'>Nenhum chamado por aqui.</p>"
    aviso = f"<div class='erro'>{_e(erro)}</div>" if erro else ""
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sistema de Chamados</title>
<style>{ESTILO}</style>
</head>
<body>
<header>
  <div><div class='rotulo'>Suporte de TI</div><h1>Sistema de Chamados</h1></div>
  <a class='link-docs' href='/docs'>Documentação da API</a>
</header>
<main>
  {aviso}
  <section class='cards'>{_cards(dados)}</section>
  <div class='colunas'>
    <section class='lateral'>
      <div class='painel'>
        <h2>Abrir chamado</h2>
        <form method='post' action='/ui/chamados' class='formulario'>
          <label>Título<input name='titulo' required minlength='3' maxlength='120' placeholder='Ex.: Impressora não imprime'></label>
          <label>Descrição<textarea name='descricao' required minlength='3' rows='3' placeholder='O que está acontecendo?'></textarea></label>
          <label>Solicitante<input name='solicitante' required minlength='2' placeholder='Nome e setor'></label>
          <label>Prioridade<select name='prioridade'><option value='baixa'>Baixa</option>
            <option value='media' selected>Média</option><option value='alta'>Alta</option></select></label>
          <button class='botao azul largo'>Abrir chamado</button>
        </form>
      </div>
      <div class='painel'>
        <h2>Chamados por prioridade</h2>
        {_grafico_prioridade(dados)}
      </div>
    </section>
    <section class='principal'>
      <nav class='abas'>{_abas(status_atual)}</nav>
      {lista}
    </section>
  </div>
</main>
</body>
</html>"""


ESTILO = """
:root { --fundo:#f4f6fb; --painel:#fff; --texto:#1f2937; --suave:#6b7280; --borda:#e5e7eb;
        --azul:#2563eb; --verde:#16a34a; --laranja:#d97706; --vermelho:#dc2626; }
* { box-sizing:border-box; }
body { margin:0; font-family:"Segoe UI", Roboto, Arial, sans-serif; background:var(--fundo); color:var(--texto); }
header { background:linear-gradient(135deg,#1e3a8a,#2563eb); color:#fff; padding:22px 36px;
         display:flex; justify-content:space-between; align-items:center; }
header h1 { margin:2px 0 0; font-size:26px; }
.rotulo { opacity:.8; font-size:12px; letter-spacing:.08em; text-transform:uppercase; }
.link-docs { color:#fff; border:1px solid rgba(255,255,255,.5); padding:8px 14px; border-radius:8px;
             text-decoration:none; font-size:14px; }
main { padding:24px 36px 40px; }
.erro { background:#fee2e2; color:#991b1b; border:1px solid #fecaca; padding:12px 16px; border-radius:10px; margin-bottom:16px; }
.cards { display:flex; gap:14px; flex-wrap:wrap; margin-bottom:22px; }
.card { flex:1 1 200px; background:var(--painel); border:1px solid var(--borda); border-radius:12px;
        padding:16px 18px; border-top:4px solid var(--azul); }
.card.aberto { border-top-color:var(--laranja); } .card.em_atendimento { border-top-color:var(--azul); }
.card.fechado { border-top-color:var(--verde); } .card.tempo { border-top-color:#7c3aed; }
.card-titulo { color:var(--suave); font-size:12px; text-transform:uppercase; letter-spacing:.06em; }
.card-valor { font-size:28px; font-weight:600; margin-top:6px; }
.colunas { display:flex; gap:22px; align-items:flex-start; }
.lateral { flex:0 0 330px; }
.principal { flex:1; min-width:0; }
.painel { background:var(--painel); border:1px solid var(--borda); border-radius:12px; padding:18px; margin-bottom:18px; }
h2 { font-size:16px; margin:0 0 14px; }
.formulario label { display:block; font-size:13px; color:var(--suave); margin-bottom:10px; }
.formulario input, .formulario textarea, .formulario select, .acao input {
  display:block; width:100%; margin-top:4px; padding:9px 11px; border:1px solid var(--borda);
  border-radius:8px; font:inherit; font-size:14px; color:var(--texto); background:#fff; height:38px; line-height:18px; }
.formulario textarea { height:76px; }
.botao { border:0; border-radius:8px; padding:9px 16px; font:inherit; font-size:14px; font-weight:600;
         color:#fff; cursor:pointer; height:38px; line-height:20px; }
.botao.azul { background:var(--azul); } .botao.verde { background:var(--verde); }
.botao.largo { width:100%; margin-top:4px; }
.grafico-linha { display:flex; align-items:center; gap:10px; margin-bottom:10px; font-size:14px; }
.grafico-nome { width:52px; color:var(--suave); }
.grafico-trilho { flex:1; background:var(--fundo); border-radius:99px; height:12px; }
.grafico-barra { height:12px; border-radius:99px; }
.grafico-barra.alta { background:var(--vermelho); } .grafico-barra.media { background:var(--laranja); }
.grafico-barra.baixa { background:var(--verde); }
.grafico-qtd { width:20px; text-align:right; font-weight:600; }
.abas { display:flex; gap:6px; margin-bottom:14px; }
.aba { padding:8px 14px; border-radius:99px; text-decoration:none; color:var(--suave); font-size:14px;
       background:var(--painel); border:1px solid var(--borda); }
.aba.ativa { background:var(--azul); color:#fff; border-color:var(--azul); }
.chamado { background:var(--painel); border:1px solid var(--borda); border-radius:12px; padding:16px 18px; margin-bottom:12px; }
.chamado-topo { display:flex; align-items:center; gap:10px; flex-wrap:wrap; }
.chamado h3 { margin:0; font-size:16px; flex:1; }
.numero { color:var(--suave); font-weight:600; font-size:14px; }
.selo { font-size:12px; font-weight:600; padding:3px 10px; border-radius:99px; }
.prioridade.alta { background:#fee2e2; color:#b91c1c; } .prioridade.media { background:#fef3c7; color:#b45309; }
.prioridade.baixa { background:#dcfce7; color:#15803d; }
.status.aberto { background:#ffedd5; color:#c2410c; } .status.em_atendimento { background:#dbeafe; color:#1d4ed8; }
.status.fechado { background:#e5e7eb; color:#374151; }
.descricao { margin:8px 0 6px; font-size:14px; }
.meta { color:var(--suave); font-size:13px; }
.acao { display:flex; gap:8px; margin-top:12px; }
.acao input { margin-top:0; flex:1; }
.solucao { margin-top:10px; font-size:14px; background:var(--fundo); padding:9px 12px; border-radius:8px; }
.vazio { color:var(--suave); }
@media (max-width: 860px) { .colunas { flex-direction:column; } .lateral { flex:auto; width:100%; } }
"""


def _voltar(erro=None):
    destino = "/" + (f"?erro={quote(erro)}" if erro else "")
    return RedirectResponse(destino, status_code=303)


def criar_rotas(obter_conexao):
    """Liga as rotas da tela ao mesmo banco que a API usa."""

    @router.get("/", response_class=HTMLResponse)
    def inicio(status: str | None = None, erro: str | None = None, con=Depends(obter_conexao)):
        if status not in NOMES_STATUS:
            status = None
        return pagina(banco.listar(con, status), banco.listar(con), status, erro)

    @router.post("/ui/chamados")
    def abrir(titulo: str = Form(""), descricao: str = Form(""), solicitante: str = Form(""),
              prioridade: str = Form("media"), con=Depends(obter_conexao)):
        if len(titulo.strip()) < 3 or len(descricao.strip()) < 3 or len(solicitante.strip()) < 2:
            return _voltar("Preencha título, descrição e solicitante.")
        if prioridade not in NOMES_PRIORIDADE:
            prioridade = "media"
        banco.criar(con, titulo.strip(), descricao.strip(), solicitante.strip(), prioridade)
        return _voltar()

    @router.post("/ui/chamados/{chamado_id}/atender")
    def atender(chamado_id: int, tecnico: str = Form(""), con=Depends(obter_conexao)):
        chamado = banco.buscar(con, chamado_id)
        if not chamado or chamado["status"] != "aberto" or len(tecnico.strip()) < 2:
            return _voltar("Não foi possível atender esse chamado.")
        banco.atender(con, chamado_id, tecnico.strip())
        return _voltar()

    @router.post("/ui/chamados/{chamado_id}/fechar")
    def fechar(chamado_id: int, solucao: str = Form(""), con=Depends(obter_conexao)):
        chamado = banco.buscar(con, chamado_id)
        if not chamado or chamado["status"] == "fechado" or len(solucao.strip()) < 3:
            return _voltar("Não foi possível fechar esse chamado.")
        banco.fechar(con, chamado_id, solucao.strip())
        return _voltar()

    return router
