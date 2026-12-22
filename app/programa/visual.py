"""Aparência do programa: quadro de atendimento. Na fila o problema é um contorno; ao abrir o chamado, vira uma ficha com canhoto."""

from urllib.parse import quote

ESTILO = """
:root { --tinta:#12303a; --texto:#12303a; --mudo:#51697a; --fundo:#e3eaee; --pista:#d5dfe5; --papel:#ffffff; --linha:#b9c8d1;
  --lateral:#0d3b45; --acao:#0b6e74; --alta:#c8374b; --media:#f0ac3a; --baixa:#8db4cc; --certo:#1c8a5b;
  --letreiro:Bahnschrift,"DIN Alternate","Barlow Semi Condensed","Roboto Condensed","Segoe UI",system-ui,sans-serif; }
[data-amostra=padrao] { --lateral:#0d3b45; --acao:#0b6e74; }
html[data-cor=roxo], [data-amostra=roxo] { --lateral:#33235c; --acao:#6741c9; } html[data-cor=azul], [data-amostra=azul] { --lateral:#142f5e; --acao:#1f5fc4; }
html[data-cor=verde], [data-amostra=verde] { --lateral:#17402a; --acao:#1f7a43; } html[data-cor=vermelho], [data-amostra=vermelho] { --lateral:#561a22; --acao:#b32638; }
html[data-cor=laranja], [data-amostra=laranja] { --lateral:#55290f; --acao:#b04d10; } html[data-cor=rosa], [data-amostra=rosa] { --lateral:#54183a; --acao:#b82a73; }
html[data-modo=escuro] { --tinta:#0c1f26; --texto:#e4edf1; --mudo:#a3b7c1; --fundo:#13232a; --pista:#1a2e36; --papel:#25404a; --linha:#41606c; --alta:#d94a5d; color-scheme:dark; }
* { box-sizing:border-box; } [hidden] { display:none !important; }
body { margin:0; font:14.5px/1.5 "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif; color:var(--texto); background:var(--fundo);
  display:grid; grid-template-columns:208px minmax(0,1fr); min-height:100vh; }
h1, h2, h3, p, ul { margin:0; } h1, h2, h3 { font-family:var(--letreiro); font-weight:600; line-height:1.2; } h1 { font-size:30px; } h2 { font-size:19px; } h3 { font-size:17px; }
button, input, select, textarea { font:inherit; color:inherit; } button { cursor:pointer; } a { color:inherit; }
:focus-visible { outline:3px solid var(--media); outline-offset:2px; }
.ic { width:19px; height:19px; flex:none; fill:none; stroke:currentColor; stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }

/* lateral */
.lateral { position:sticky; top:0; height:100vh; display:flex; flex-direction:column; gap:2px; padding:20px 0 14px; background:var(--lateral); color:#fff; }
.marca { display:flex; align-items:center; gap:11px; padding:0 18px 24px; font:600 21px/1 var(--letreiro); } .marca svg { width:40px; height:30px; }
.lateral a, .lateral button { display:flex; align-items:center; gap:12px; width:100%; padding:10px 18px; border:0; background:none; color:#fff; text-align:left; text-decoration:none; }
.lateral a:hover, .lateral button:hover { background:rgba(255,255,255,.1); }
.lateral a[aria-current] { background:var(--fundo); color:var(--texto); font-weight:600; }
.lateral a b { margin-left:auto; min-width:24px; padding:1px 7px; border-radius:12px; background:var(--alta); color:#fff; font-size:12.5px; text-align:center; }
.lateral .fim { margin-top:auto; font-size:13.5px; } .lateral .nova { background:var(--media); color:#12303a; font-weight:600; } .lateral .nova:hover { background:#f7bd5b; }

/* telas */
main { min-width:0; padding:22px 26px 26px; } .quadro-inteiro main { height:100vh; display:flex; flex-direction:column; }
.topo { display:flex; flex-wrap:wrap; align-items:center; gap:12px 16px; margin-bottom:18px; } .topo h1 { margin-right:auto; } .topo .campo { width:240px; background:var(--papel); }
.sub { color:var(--mudo); max-width:75ch; margin:-10px 0 18px; }
.btn { display:inline-flex; align-items:center; justify-content:center; gap:8px; padding:8px 16px; border:0; border-radius:4px; background:var(--acao); color:#fff; font-weight:600; text-decoration:none; white-space:nowrap; }
.btn:hover { filter:brightness(1.12); } .btn:active { transform:translateY(1px); } .btn:disabled { opacity:.5; pointer-events:none; }
.btn.claro { background:transparent; color:var(--texto); box-shadow:inset 0 0 0 1.5px var(--mudo); } .btn.claro:hover { background:var(--pista); filter:none; }
.campo { width:100%; padding:8px 11px; border:1.5px solid var(--linha); border-radius:4px; background:var(--fundo); } select.campo { height:40px; } textarea.campo { min-height:96px; resize:vertical; }
::placeholder { color:var(--mudo); opacity:1; }
.recado { min-height:1.5em; font-weight:600; }
.nota { display:flex; align-items:center; gap:10px; margin-bottom:16px; padding:10px 14px; border-left:5px solid var(--certo); background:var(--papel); font-weight:600; } .nota.erro { border-color:var(--alta); }

/* quadro */
.quadro { flex:1; min-height:0; display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:18px; }
.pista { display:flex; flex-direction:column; min-height:0; background:var(--pista); } .pista.fila { background:none; }
.pista > header { display:flex; align-items:baseline; gap:10px; padding:12px 14px 10px; } .pista > header b { font:600 19px/1 var(--letreiro); color:var(--mudo); } .pista.fila > header { padding-left:0; }
.pista .rolo { flex:1; min-height:0; overflow:auto; padding:3px 14px 14px; display:grid; gap:12px; align-content:start; } .pista.fila .rolo { padding-left:3px; padding-right:6px; }
.vazio { color:var(--mudo); padding:6px 0; }

/* na fila ainda não é chamado: contorno tracejado. Ao abrir, vira ficha de papel */
.problema { padding:13px 15px; border:2px dashed var(--mudo); border-radius:4px; } .problema h3 { overflow-wrap:anywhere; } .problema .onde { color:var(--mudo); font-size:13.5px; }
.problema ul { margin:8px 0 12px; padding:0; list-style:none; display:grid; gap:4px; } .problema li { display:grid; grid-template-columns:12px 1fr; gap:9px; overflow-wrap:anywhere; }
.pt { width:12px; height:12px; margin-top:5px; border-radius:2px; } .alta { --p:var(--alta); --sobre:#fff; } .media { --p:var(--media); --sobre:#12303a; } .baixa { --p:var(--baixa); --sobre:#12303a; } .pt { background:var(--p); }
.ficha { display:grid; grid-template-columns:72px minmax(0,1fr); min-height:88px; background:var(--papel); color:var(--texto); text-decoration:none; border-radius:4px;
  -webkit-mask:radial-gradient(circle 8px at 72px 0,transparent 97%,#000) top/100% 51% no-repeat,radial-gradient(circle 8px at 72px 100%,transparent 97%,#000) bottom/100% 51% no-repeat;
  mask:radial-gradient(circle 8px at 72px 0,transparent 97%,#000) top/100% 51% no-repeat,radial-gradient(circle 8px at 72px 100%,transparent 97%,#000) bottom/100% 51% no-repeat; }
.canhoto { display:flex; flex-direction:column; align-items:center; justify-content:center; background:var(--p); color:var(--sobre); border-right:2px dashed var(--papel); font-size:12.5px; font-weight:600; }
.canhoto b { font:600 27px/1.1 var(--letreiro); }
.ficha .corpo { padding:11px 14px 11px 17px; } .ficha h3 { font:600 15px/1.35 "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif; overflow-wrap:anywhere; } .ficha p { color:var(--mudo); font-size:13.5px; }
.ficha:hover h3 { text-decoration:underline; } .ficha:focus-visible { outline-offset:-4px; } .ficha .mais { color:var(--texto); font-weight:600; }
.ficha.escolhida .corpo { box-shadow:inset 0 0 0 2.5px var(--acao); }
@media (prefers-reduced-motion:no-preference) { .ficha.nova { animation:chegou .45s cubic-bezier(.2,.8,.3,1); } @keyframes chegou { from { transform:translateX(-46%); opacity:.3; } } .painel { animation:abre .18s ease-out; } @keyframes abre { from { transform:translateX(40px); opacity:0; } } }

/* painel do lado direito: um chamado ou o formulário */
.painel { position:fixed; z-index:5; top:0; right:0; bottom:0; width:min(480px,100vw); overflow:auto; padding:22px 26px 30px; background:var(--papel); border-left:6px solid var(--p,var(--acao)); box-shadow:-18px 0 50px rgba(8,28,36,.28); }
.painel > header { display:flex; align-items:center; gap:12px; margin-bottom:14px; } .painel > header h2 { flex:1; font-size:23px; } .fechar { padding:4px 12px; }
.painel .titulo { font-size:20px; margin-bottom:12px; overflow-wrap:anywhere; } .painel .texto { white-space:pre-wrap; overflow-wrap:anywhere; margin-bottom:18px; }
.painel dl { display:grid; grid-template-columns:auto 1fr; gap:6px 18px; margin:0 0 20px; padding:14px 0; border-block:1.5px solid var(--linha); } dt { color:var(--mudo); } dd { margin:0; overflow-wrap:anywhere; }
.painel label { display:block; font-weight:600; margin-bottom:13px; } .painel label .campo { margin-top:4px; font-weight:400; } .painel form .btn { width:100%; padding:11px; }
.painel .campo { background:var(--fundo); } .fora { margin-bottom:20px; padding:13px 15px; border:2px dashed var(--mudo); border-radius:4px; } .fora ul { margin:6px 0 12px; padding-left:18px; }
.problemas { display:grid; gap:8px; margin-bottom:14px; padding:12px 14px; border:2px dashed var(--mudo); border-radius:4px; } .problemas small { display:block; font-weight:400; color:var(--mudo); }
.marcar, .problemas .marcar { display:flex; gap:10px; align-items:flex-start; margin:0; font-weight:400; } .marcar input { flex:none; width:18px; height:18px; margin:2px 0 0; accent-color:var(--acao); }

/* listas, ajustes, instalação */
.resumo { display:flex; flex-wrap:wrap; gap:8px 34px; margin-bottom:18px; font-size:15px; } .resumo b { font:600 21px/1 var(--letreiro); margin-right:6px; }
.filtros { display:flex; flex-wrap:wrap; gap:8px 4px; align-items:center; margin-bottom:12px; } .filtros .campo { width:260px; margin-right:12px; background:var(--papel); }
.filtro { padding:7px 13px; border:0; border-radius:4px; background:none; } .filtro:hover { background:var(--pista); } .filtro[aria-pressed=true] { background:var(--acao); color:#fff; font-weight:600; }
.rolagem { overflow-x:auto; background:var(--papel); } table { width:100%; border-collapse:collapse; } th { padding:11px 14px; text-align:left; font-weight:600; color:var(--mudo); border-bottom:2px solid var(--linha); white-space:nowrap; }
td { padding:11px 14px; vertical-align:top; border-bottom:1px solid var(--linha); overflow-wrap:anywhere; } td small { display:block; color:var(--mudo); } td ul { padding-left:17px; } td.fixo { white-space:nowrap; } tr:last-child td { border-bottom:0; } td form { margin:0; }
td .btn { padding:6px 13px; }
.ajustes { max-width:880px; } .ajustes section { display:grid; grid-template-columns:230px minmax(0,1fr); gap:10px 34px; padding:22px 0; border-top:1.5px solid var(--linha); } .ajustes section > div { display:grid; gap:12px; justify-items:start; } .ajustes label { font-weight:600; } .ajustes .marcar { font-weight:400; } .ajustes .campo { max-width:340px; background:var(--papel); }
.cores { display:flex; flex-wrap:wrap; gap:8px; } .cor { display:flex; align-items:center; gap:9px; padding:6px 13px 6px 7px; border:2px solid transparent; border-radius:4px; background:var(--papel); } .cor[aria-pressed=true] { border-color:var(--acao); font-weight:600; }
.cor i { width:30px; height:24px; border-radius:2px; background:linear-gradient(90deg,var(--lateral) 50%,var(--acao) 50%); }
.instalar { grid-template-columns:minmax(0,1fr); } .instalar main { display:grid; grid-template-columns:minmax(220px,38%) minmax(0,1fr); padding:0; min-height:100vh; }
.capa { display:grid; place-items:center; background:var(--lateral); } .capa svg { width:62%; max-width:240px; } .passo { align-self:center; max-width:560px; padding:36px 46px; display:grid; gap:14px; } .passo .campo { background:var(--papel); }
.botoes { display:flex; flex-wrap:wrap; justify-content:flex-end; gap:10px; } .passo .botoes { justify-content:flex-start; }
dialog { width:min(520px,calc(100vw - 32px)); padding:24px 26px; border:0; border-top:6px solid var(--acao); color:var(--texto); background:var(--papel); } dialog::backdrop { background:rgba(8,28,36,.55); } dialog h2 { margin-bottom:10px; } dialog p, dialog ul { margin-bottom:16px; }
.barra { height:10px; margin-bottom:16px; background:var(--pista); } .barra i { display:block; height:100%; background:var(--acao); }

@media (max-width:1080px) { body { grid-template-columns:64px minmax(0,1fr); } .lateral span, .marca div { display:none; } .lateral a, .lateral button { justify-content:center; position:relative; padding:12px 0; } .marca { padding:0 0 20px; justify-content:center; } .lateral a b { position:absolute; top:2px; right:4px; min-width:18px; padding:0 5px; font-size:11px; } }
@media (max-width:820px) { .quadro-inteiro main { height:auto; } .quadro { grid-template-columns:minmax(0,1fr); } .pista .rolo { overflow:visible; } .ajustes section, .instalar main { grid-template-columns:minmax(0,1fr); } .capa { padding:30px; } main { padding:18px 16px; } }
"""

_FICHA = ("<path d='M4 3h11a4 4 0 0 0 8 0h21a3 3 0 0 1 3 3v24a3 3 0 0 1-3 3H23a4 4 0 0 0-8 0H4a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3z' fill='{0}'/>"
          "<path d='M19 10v16' stroke='{1}' stroke-width='2.4' stroke-dasharray='3 3.2'/><path d='M27 18.5l4.5 4.5 8.5-9.5' fill='none' stroke='{1}' stroke-width='4' stroke-linecap='round' stroke-linejoin='round'/>")
LOGO = "<svg viewBox='0 0 48 36' aria-hidden='true'>" + _FICHA.format("#f0ac3a", "#12303a") + "</svg>"
FAVICON = "data:image/svg+xml," + quote("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 -6 48 48'>" + _FICHA.format("#f0ac3a", "#12303a") + "</svg>")

# Roda antes de a página aparecer, para não piscar no modo errado.
SCRIPT_MODO = """
(function () { if (document.documentElement.dataset.modo) return; var m; try { m = localStorage.getItem('modo'); } catch (e) {}
document.documentElement.dataset.modo = m || (matchMedia('(prefers-color-scheme: dark)').matches ? 'escuro' : 'claro'); })();
"""

_ICONES = {
    "painel": "<rect x='3' y='3' width='8' height='8' rx='2'/><rect x='13' y='3' width='8' height='8' rx='2'/><rect x='3' y='13' width='8' height='8' rx='2'/><rect x='13' y='13' width='8' height='8' rx='2'/>",
    "drivers": "<rect x='6' y='6' width='12' height='12' rx='2'/><path d='M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4'/>",
    "discos": "<rect x='3' y='13' width='18' height='7' rx='2'/><path d='M5 13l2-8h10l2 8M7 16.5h.01'/>",
    "programas": "<rect x='3' y='4' width='18' height='16' rx='2'/><path d='M3 9h18M7 6.5h.01'/>",
    "alerta": "<path d='M12 3l10 18H2zM12 10v5M12 18h.01'/>",
    "atualizar": "<path d='M12 20V5M5 12l7-7 7 7'/>",
    "memoria": "<rect x='2' y='7' width='20' height='10' rx='2'/><path d='M7 7v5M12 7v5M17 7v5M6 17v3M18 17v3'/>",
    "certo": "<path d='M4 13l5 5L20 6'/>",
    "enviar": "<path d='M4 5h16v12H9l-5 4z'/><path d='M12 8v3M12 14h.01'/>",
    "ativos": "<rect x='2' y='4' width='14' height='11' rx='2'/><path d='M6 19h6M9 15v4'/><rect x='17' y='9' width='6' height='11' rx='1.5' fill='currentColor'/>",
    "ajustes": "<circle cx='12' cy='12' r='3.2'/><path d='M12 2v4M12 18v4M2 12h4M18 12h4M4.9 4.9l2.9 2.9M16.2 16.2l2.9 2.9M19.1 4.9l-2.9 2.9M7.8 16.2l-2.9 2.9'/>",
    "mais": "<path d='M12 5v14M5 12h14'/>",
    "baixar": "<path d='M12 4v11M7 10l5 5 5-5M4 20h16'/>",
    "seta": "<path d='M4 12h15M13 6l6 6-6 6'/>",
    "modo": "<circle cx='12' cy='12' r='9'/><path d='M12 3v18a9 9 0 0 0 0-18z' fill='currentColor'/>",
}


def icone(nome):
    return f"<svg class='ic' viewBox='0 0 24 24' aria-hidden='true'>{_ICONES[nome]}</svg>"


SCRIPT = """
(function () {
  var raiz = document.documentElement, el = function (i) { return document.getElementById(i); };
  window.chamar = function (acao, dados) {
    return fetch('/programa/' + acao, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(dados || {}) }).then(
      function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.detail || 'erro'); return j; }); },
      function () { throw new Error('o programa foi fechado. Abra o Sistema de Chamados de novo.'); });
  };
  // Fecha ao sair da tela: o navegador guarda a tela anterior com a conexão aberta, e só permite seis por endereço.
  var vivo; function ligar() { if (vivo) vivo.close(); vivo = new EventSource('/programa/vivo'); }
  addEventListener('pagehide', function () { vivo.close(); }); addEventListener('pageshow', function (e) { if (e.persisted) location.reload(); }); ligar();
  document.querySelector('.modo').addEventListener('click', function () {
    raiz.dataset.modo = raiz.dataset.modo === 'escuro' ? 'claro' : 'escuro';
    chamar('config', { modo: raiz.dataset.modo }).catch(function () {});
  });
  document.querySelectorAll('[data-fechar]').forEach(function (b) { b.addEventListener('click', function () { b.closest('dialog').close(); }); });
  if (el('d-novidades')) el('d-novidades').showModal();
  // Um clique só em cada botão de enviar
  document.querySelectorAll('form').forEach(function (f) { f.addEventListener('submit', function () { setTimeout(function () { f.querySelectorAll('button').forEach(function (b) { b.disabled = true; }); }); }); });
  addEventListener('keydown', function (e) { var x = document.querySelector('.painel .fechar'); if (e.key === 'Escape' && x && !document.querySelector('dialog[open]')) x.click(); });
  var tecnico = el('tecnico'); if (tecnico) { try { tecnico.value = localStorage.getItem('tecnico') || ''; } catch (e) {} tecnico.form.addEventListener('submit', function () { try { localStorage.setItem('tecnico', tecnico.value); } catch (e) {} }); }
  var nova = document.querySelector('.ficha.nova'); if (nova) nova.scrollIntoView({ block: 'nearest' });

  // Atualizar
  var botao = el('b-atualizar'); if (!botao) return;
  var texto = function (t) { el('t-atualizar').textContent = t; }, instalar = el('instalar-versao'), barra = el('barra-atualizar'), nova = '';
  function mostrarVersao(v) {
    nova = v.nova ? v.versao : '';
    if (nova) { botao.classList.add('nova'); botao.querySelector('span').textContent = botao.title = 'Atualizar para ' + nova; }
  }
  try { mostrarVersao(JSON.parse(sessionStorage.getItem('versao') || '')); } catch (e) {
    chamar('versao').then(function (v) { mostrarVersao(v); try { sessionStorage.setItem('versao', JSON.stringify(v)); } catch (e) {} }, function () {});
  }
  botao.addEventListener('click', function () {
    el('d-atualizar').showModal(); instalar.hidden = true; texto('Procurando versão nova...');
    chamar('versao').then(function (v) {
      mostrarVersao(v); if (!nova) return texto('Você já está na versão mais nova.');
      texto('A versão ' + nova + ' está disponível. O programa baixa, instala e abre de novo sozinho.'); instalar.hidden = false;
    }).catch(function (e) { texto('Não deu para procurar: ' + e.message); });
  });
  function acompanhar() {
    chamar('progresso').then(function (s) {
      barra.firstChild.style.width = s.pct + '%';
      if (s.fase === 'baixando') { texto('Baixando: ' + s.pct + '%'); return setTimeout(acompanhar, 400); }
      barra.hidden = true;
      if (s.fase === 'pronto') { setTimeout(function () { window.close(); }, 2000); return texto('Versão ' + s.mensagem + ' instalada. Esta janela fecha e o programa abre de novo sozinho.'); }
      if (s.fase === 'em-dia') return texto('Você já está na versão mais nova.');
      texto('Não deu para atualizar: ' + s.mensagem); instalar.hidden = false;
    }).catch(function (e) { barra.hidden = true; texto('Não deu para acompanhar: ' + e.message); });
  }
  instalar.addEventListener('click', function () {
    instalar.hidden = true; barra.hidden = false; texto('Começando...');
    chamar('atualizar').then(acompanhar, function (e) { barra.hidden = true; texto('Não deu para atualizar: ' + e.message); });
  });
})();
"""

# Ao escolher a máquina no formulário, mostra os problemas dela já marcados.
SCRIPT_FORMULARIO = """
(function () {
  var el = function (i) { return document.getElementById(i); }, escolha = el('maquina'), caixa = el('problemas');
  if (!escolha) return;
  var maquinas = JSON.parse(el('dados-maquinas').textContent), titulo = el('titulo'), descricao = el('descricao'), quem = el('solicitante');
  function exigir() {
    var tem = !!caixa.querySelector('input:checked');
    titulo.required = descricao.required = !tem;
    titulo.placeholder = tem ? 'Sai pronto com os problemas marcados' : 'Ex.: Impressora não imprime';
    descricao.placeholder = tem ? 'Opcional: algo a mais sobre o problema' : 'O que está acontecendo?';
  }
  function mostrar() {
    var m = maquinas[escolha.value] || { problemas: [], responsavel: '' };
    el('ja-tem').hidden = !m.pendente; if (m.pendente) { el('ja-tem-link').textContent = 'Ver o chamado ' + m.pendente; el('ja-tem-link').href = '/?chamado=' + m.pendente; }
    caixa.innerHTML = ''; caixa.hidden = !m.problemas.length;
    if (m.problemas.length) { var b = document.createElement('b'); b.textContent = 'Problemas encontrados pelo inventário'; caixa.appendChild(b); }
    m.problemas.forEach(function (p) {
      var l = document.createElement('label'), i = document.createElement('input'), t = document.createElement('span');
      l.className = 'marcar'; i.type = 'checkbox'; i.name = 'problemas'; i.value = p.codigo; i.checked = !p.chamado; t.textContent = p.texto;
      if (p.chamado) { var s = document.createElement('small'); s.textContent = 'já está no chamado ' + p.chamado; t.appendChild(s); }
      l.appendChild(i); l.appendChild(t); caixa.appendChild(l);
    });
    if (!quem.value || quem.dataset.auto === quem.value) quem.value = quem.dataset.auto = m.responsavel;
    exigir();
  }
  escolha.addEventListener('change', mostrar); caixa.addEventListener('change', exigir); mostrar();
})();
"""

SCRIPT_BUSCA = """
(function () {
  var busca = document.querySelector('.busca'), filtros = [].slice.call(document.querySelectorAll('.filtro')), nada = document.querySelector('.nada');
  function filtrar() {
    var termo = busca.value.toLowerCase(), f = document.querySelector('.filtro[aria-pressed=true]'), qual = f ? f.dataset.situacao : '', visiveis = 0;
    document.querySelectorAll('.achavel').forEach(function (l) {
      l.hidden = l.textContent.toLowerCase().indexOf(termo) < 0 || !!qual && l.dataset.situacao !== qual; if (!l.hidden) visiveis++;
    });
    if (nada) nada.hidden = visiveis > 0;
  }
  if (!busca) return;
  busca.addEventListener('input', filtrar);
  filtros.forEach(function (c) { c.addEventListener('click', function () { filtros.forEach(function (o) { o.setAttribute('aria-pressed', String(o === c)); }); filtrar(); }); });
})();
"""

SCRIPT_AJUSTES = """
(function () {
  var el = function (i) { return document.getElementById(i); }, raiz = document.documentElement;
  function salvar(dados, onde) {
    return chamar('config', dados).then(function () { el(onde).textContent = 'Salvo.'; }, function (e) { el(onde).textContent = 'Não deu para salvar: ' + e.message; });
  }
  document.querySelectorAll('.cor').forEach(function (b) { b.addEventListener('click', function () {
    raiz.dataset.cor = b.dataset.cor;
    document.querySelectorAll('.cor').forEach(function (o) { o.setAttribute('aria-pressed', String(o === b)); });
    salvar({ cor: b.dataset.cor }, 'r-aparencia');
  }); });
  el('modo').addEventListener('change', function () { chamar('config', { modo: this.value }).then(function () { location.reload(); }); });
  el('dias').addEventListener('change', function () { salvar({ dias_sem_contato: this.value }, 'r-dias'); });
  el('relogio').addEventListener('change', function () { salvar({ relogio: this.checked ? 'sim' : 'nao' }, 'r-inicio'); });
  el('atualizar-sozinho').addEventListener('change', function () { salvar({ atualizar_sozinho: this.checked ? 'sim' : 'nao' }, 'r-inicio'); });
  el('inicio').addEventListener('change', function () {
    chamar('inicio', { quando: this.value }).then(function () { el('r-inicio').textContent = 'Salvo.'; }, function (e) { el('r-inicio').textContent = 'Não deu para mudar: ' + e.message; });
  });
  el('abrir-pasta').addEventListener('click', function () { chamar('abrir-pasta').catch(function (e) { el('r-sobre').textContent = e.message; }); });
  if (el('trazer')) {
    el('trazer').addEventListener('click', function () { el('arquivo').click(); });
    el('arquivo').addEventListener('change', function () {
      var f = this.files[0]; if (!f) return; this.value = ''; el('r-trazer').textContent = 'Copiando...';
      fetch('/programa/trazer-banco', { method: 'POST', body: f }).then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.detail); return j; }); })
        .then(function (j) { el('r-trazer').textContent = 'Chamados trazidos: ' + j.chamados + '.'; }, function (e) { el('r-trazer').textContent = 'Não deu para trazer: ' + e.message; });
    });
  }
})();
"""

SCRIPT_INSTALAR = """
(function () {
  var el = function (i) { return document.getElementById(i); }, situacao = el('situacao'), botoes = document.querySelectorAll('.btn');
  function travar(t) { botoes.forEach(function (b) { b.disabled = t; }); }
  el('instalar').addEventListener('click', function () {
    travar(true); situacao.textContent = 'Instalando...';
    chamar('instalar', { area: el('area').checked, inicio: el('inicio').value }).then(function () {
      situacao.textContent = 'Instalado. Esta janela fecha e o programa abre sozinho.';
      setTimeout(function () { window.close(); }, 1500);
    }).catch(function (e) { travar(false); situacao.textContent = 'Não deu para instalar: ' + e.message; });
  });
  el('so-abrir').addEventListener('click', function () { travar(true); chamar('so-abrir').then(function () { location.reload(); }); });
})();
"""
