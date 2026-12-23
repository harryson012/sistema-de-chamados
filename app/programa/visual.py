"""Aparência do programa, feita a partir da versão 1 desenhada no Subframe: o chamado mais urgente em destaque e a fila de problemas ao lado."""

from urllib.parse import quote

ESTILO = """
@font-face { font-family:"Public Sans"; src:url(/programa/fonte.woff2) format("woff2"); font-weight:100 900; font-display:block; }
:root, [data-amostra=padrao] { --acao:#1d4ed8; }
html[data-cor=petroleo], [data-amostra=petroleo] { --acao:#0b6e74; } html[data-cor=roxo], [data-amostra=roxo] { --acao:#6741c9; }
html[data-cor=verde], [data-amostra=verde] { --acao:#1f7a43; } html[data-cor=vermelho], [data-amostra=vermelho] { --acao:#b32638; }
html[data-cor=laranja], [data-amostra=laranja] { --acao:#b04d10; } html[data-cor=rosa], [data-amostra=rosa] { --acao:#b82a73; }
html { --fundo:#fff; --lateral:#e9eef3; --texto:#17212b; --suave:#4a5866; --linha:#c9d3dc; --contorno:#6b7a88; --alta:#b42318; --forte:#17212b; --sobre-forte:#fff;
  --destaque:color-mix(in srgb,var(--acao) 12%,#fff); --acao-texto:var(--acao); }
html[data-modo=escuro] { --fundo:#141a21; --lateral:#1d262f; --texto:#eef3f8; --suave:#b0bdc9; --linha:#3a4855; --contorno:#8494a3; --alta:#ffa196; --forte:#eef3f8; --sobre-forte:#17212b;
  --destaque:color-mix(in srgb,var(--acao) 26%,#1a212b); --acao-texto:color-mix(in srgb,var(--acao) 42%,#fff); color-scheme:dark; }
html[data-cor=padrao] { --destaque:#e4edfb; } html[data-cor=padrao][data-modo=escuro] { --destaque:#1b2c4a; }
* { box-sizing:border-box; } [hidden] { display:none !important; }
body { margin:0; min-height:100vh; display:flex; flex-direction:column; font:15px/22px "Public Sans","Segoe UI",system-ui,sans-serif; color:var(--texto); background:var(--fundo); }
h1, h2, h3, p, ul, dl, dd { margin:0; } h1 { font-size:32px; line-height:40px; font-weight:600; letter-spacing:-.01em; } h2 { font-size:18px; line-height:24px; font-weight:600; } h3 { font-size:16px; line-height:22px; font-weight:600; }
button, input, select, textarea { font:inherit; color:inherit; } button { cursor:pointer; } a { color:inherit; } .suave { color:var(--suave); } .alta { color:var(--alta); font-weight:600; }
:focus-visible { outline:3px solid var(--acao-texto); outline-offset:2px; }
.ic { width:20px; height:20px; flex:none; fill:none; stroke:currentColor; stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }

.barra-topo { position:sticky; top:0; z-index:3; display:flex; align-items:center; gap:32px; min-height:56px; padding:0 32px; background:var(--fundo); border-bottom:1px solid var(--linha); }
.barra-topo > strong { font-weight:600; white-space:nowrap; } .barra-topo nav { display:flex; gap:24px; align-self:stretch; margin-right:auto; }
.barra-topo nav a { display:flex; align-items:center; border-block:3px solid transparent; color:var(--suave); text-decoration:none; } .barra-topo nav a:hover { color:var(--texto); }
.barra-topo nav a[aria-current] { color:var(--acao-texto); font-weight:600; border-bottom-color:currentColor; }
.busca-geral { position:relative; flex:0 1 330px; } .busca-geral .ic { position:absolute; left:12px; top:11px; width:18px; height:18px; color:var(--suave); pointer-events:none; } .busca-geral .campo { padding-left:38px; }
.icones { display:flex; gap:4px; } .icones > * { display:grid; place-items:center; width:40px; height:40px; border:0; border-radius:8px; background:none; color:inherit; } .icones > *:hover { background:var(--lateral); }
.icones span { display:none; } .icones .nova { display:flex; gap:8px; align-items:center; width:auto; padding:0 14px; background:var(--destaque); color:var(--acao-texto); font-weight:600; white-space:nowrap; } .icones .nova span { display:inline; }

.btn { display:inline-flex; align-items:center; justify-content:center; min-height:40px; padding:0 20px; border:1px solid var(--contorno); border-radius:8px; background:transparent; color:var(--texto); font-weight:600; text-decoration:none; white-space:nowrap; }
.btn:hover { background:var(--destaque); } .btn:active { transform:translateY(1px); } .btn:disabled { opacity:.55; pointer-events:none; }
.btn.forte { border-color:transparent; background:var(--forte); color:var(--sobre-forte); } .btn.acao { border-color:transparent; background:var(--acao); color:#fff; } .btn.forte:hover, .btn.acao:hover { filter:brightness(1.15); }
.btn.grande { min-height:48px; padding:0 32px; font-size:16px; }
.campo { width:100%; min-height:40px; padding:8px 12px; border:1px solid var(--contorno); border-radius:8px; background:var(--fundo); } textarea.campo { min-height:76px; padding:10px 14px; resize:vertical; } ::placeholder { color:var(--suave); opacity:1; }
.recado { min-height:22px; font-weight:600; } .nota { padding:12px 16px; border-radius:8px; background:var(--lateral); font-weight:600; } .nota.erro { color:var(--alta); }

.tela { flex:1; display:grid; grid-template-columns:minmax(0,1fr); } .tela.com-lado { grid-template-columns:minmax(0,1fr) minmax(330px,456px); }
.trabalho { display:flex; flex-direction:column; gap:28px; padding:28px 32px 36px; } .lado { padding:28px 32px; background:var(--lateral); }
.foco { display:grid; gap:28px; padding:32px; border-radius:12px; background:var(--destaque); } .foco-topo { display:flex; justify-content:space-between; gap:40px; } .foco-topo > div:first-child { min-width:0; flex:1; }
.selos { display:flex; flex-wrap:wrap; gap:4px 16px; margin-bottom:12px; } .selos b { font-weight:600; color:var(--acao-texto); } .foco h1 { overflow-wrap:anywhere; margin-bottom:16px; }
.foco dl { display:grid; grid-template-columns:112px minmax(0,1fr); gap:8px 12px; } .foco dt { color:var(--suave); } .foco dd { font-weight:600; overflow-wrap:anywhere; } .foco dd.texto { font-weight:400; white-space:pre-wrap; max-width:70ch; }
.foco dd ul { list-style:none; padding:0; display:grid; gap:6px; font-weight:400; } .foco dd li b { font-weight:600; }
.relogio { flex:none; text-align:right; color:var(--suave); } .relogio b { display:block; color:var(--texto); font-size:64px; line-height:72px; font-weight:600; letter-spacing:-.03em; white-space:nowrap; }
.foco form, .foco label { display:grid; gap:8px; font-weight:600; } .foco form { gap:24px; } .foco label .campo { font-weight:400; } .foco .nome { max-width:360px; }
.botoes { display:flex; flex-wrap:wrap; gap:12px; } .fora { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px 24px; padding:14px 16px; border-radius:8px; background:var(--fundo); } .fora p { flex:1 1 260px; }

.extras { display:flex; flex-wrap:wrap; gap:4px 24px; } .extras a { padding:6px 0; color:var(--acao-texto); font-weight:600; } .foco label .suave { font-weight:400; } .foco input[type=file] { padding:7px 10px; }
.foco dd .anotacoes li { white-space:pre-wrap; max-width:70ch; } .anotacoes span { display:block; } .prints { display:flex; flex-wrap:wrap; gap:8px; } .prints a { display:block; } .prints img { display:block; width:128px; height:80px; object-fit:cover; object-position:top; border-radius:6px; border:1px solid var(--linha); background:var(--fundo); }

.solucoes { display:grid; gap:8px; } .solucoes b { font-weight:600; } .solucao { padding:12px 14px; border:1px solid var(--contorno); border-radius:8px; background:var(--fundo); text-align:left; white-space:pre-wrap; overflow-wrap:anywhere; } .solucao:hover { border-color:var(--acao-texto); } .solucao span { display:block; }

.linhas > h2 { padding-bottom:8px; } .item { position:relative; display:flex; align-items:center; gap:16px; min-height:77px; padding:12px 0; border-top:1px solid var(--linha); } .linhas > .item:last-child { border-bottom:1px solid var(--linha); }
.item > time, .item > .quanto { flex:0 0 112px; font-size:24px; line-height:30px; font-weight:600; white-space:nowrap; } .quanto small { display:block; font-size:15px; line-height:22px; font-weight:400; color:var(--suave); }
.item > div { flex:1; min-width:0; overflow-wrap:anywhere; } .item h3 a { text-decoration:none; } .item h3 a::after { content:""; position:absolute; inset:0; } .item h3 a:hover { text-decoration:underline; } .item form, .item > .btn { position:relative; flex:none; } .item > .quando { flex:0 0 170px; }
.item .novo-problema { color:var(--acao-texto); font-weight:600; } .item.escolhido { box-shadow:inset 4px 0 var(--acao-texto); padding-left:16px; } .item.alto { align-items:flex-start; padding:20px 0; }
@media (prefers-reduced-motion:no-preference) { .chegou { animation:chegou 1.6s ease-out; } @keyframes chegou { from { background:var(--destaque); } } .gaveta { animation:abre .18s ease-out; } @keyframes abre { from { transform:translateX(40px); opacity:0; } } }

.lado > p { color:var(--suave); padding-bottom:20px; } .maquina { display:grid; gap:10px; justify-items:start; padding:20px 0; border-top:1px solid var(--linha); overflow-wrap:anywhere; } .maquina ul { list-style:none; padding:0; }
.medida { width:100%; height:6px; background:var(--linha); } .medida i { display:block; height:100%; background:var(--forte); } .lado .btn:not(.acao) { background:var(--fundo); } .lado .btn:not(.acao):hover { background:var(--destaque); }
.lado .total { display:flex; align-items:center; justify-content:space-between; min-height:56px; border-top:1px solid var(--linha); } .total:last-child { border-bottom:1px solid var(--linha); } .total b { font-size:24px; font-weight:600; } .lado .relogio { text-align:left; padding-bottom:24px; } .excel { display:grid; gap:12px; justify-items:start; padding-top:28px; } .excel label { display:grid; gap:8px; width:100%; font-weight:600; } .excel .campo { font-weight:400; }

.topo { display:flex; flex-wrap:wrap; align-items:flex-end; justify-content:space-between; gap:12px 32px; } .filtros { display:flex; flex-wrap:wrap; gap:8px; }
.filtro { min-height:40px; padding:0 16px; border:0; border-radius:8px; background:none; } .filtro:hover { background:var(--lateral); } .filtro[aria-pressed=true] { background:var(--destaque); color:var(--acao-texto); font-weight:600; }
.rolagem { overflow-x:auto; } table { width:100%; border-collapse:collapse; } th { padding:0 24px 8px 0; text-align:left; font-weight:400; color:var(--suave); white-space:nowrap; } td { padding:14px 24px 14px 0; border-block:1px solid var(--linha); vertical-align:middle; overflow-wrap:anywhere; } td:last-child { padding-right:0; text-align:right; } td .btn { min-width:156px; }
td small { display:block; font-size:15px; color:var(--suave); } td strong { font-size:18px; font-weight:600; } td ul { list-style:none; padding:0; } td .na-fila { font-weight:600; } td.fixo { white-space:nowrap; } td form { margin:0; }

.ajustes { max-width:1200px; } .ajustes section { display:grid; grid-template-columns:260px minmax(0,1fr); gap:12px 40px; padding:24px 0; border-top:1px solid var(--linha); } .ajustes section:last-child { border-bottom:1px solid var(--linha); } .ajustes section > div { display:grid; gap:14px; justify-items:start; } .ajustes label { font-weight:600; } .ajustes .campo { width:auto; min-width:260px; } .ajustes .campo.larga { width:min(640px,100%); } .ajustes .campo.curto { min-width:0; width:90px; text-align:center; font-weight:600; } .ajustes .recado:empty { display:none; }
.em-linha { display:flex; flex-wrap:wrap; align-items:center; gap:12px; } .marcar, .ajustes .marcar { display:flex; gap:12px; align-items:flex-start; font-weight:400; } .marcar input { flex:none; width:22px; height:22px; margin:0; accent-color:var(--acao); }
.cores { display:flex; flex-wrap:wrap; gap:8px; } .cor { display:flex; align-items:center; gap:12px; min-height:44px; padding:0 16px 0 9px; border:1px solid var(--linha); border-radius:8px; background:none; } .cor i { width:24px; height:24px; border-radius:6px; background:var(--acao); } .cor[aria-pressed=true] { font-weight:600; border-color:var(--acao-texto); box-shadow:inset 0 0 0 1px var(--acao-texto); }

.gaveta { position:fixed; z-index:5; inset:0 0 0 auto; width:min(520px,100vw); overflow:auto; padding:28px 32px 36px; background:var(--fundo); border-left:1px solid var(--linha); box-shadow:-24px 0 60px rgba(10,20,30,.28); } .gaveta header { display:flex; align-items:center; justify-content:space-between; gap:16px; margin-bottom:22px; } .gaveta header h2 { font-size:24px; line-height:30px; }
.gaveta form { display:grid; gap:18px; } .gaveta form > label { display:grid; gap:6px; font-weight:600; } .gaveta label .campo { font-weight:400; } .alta-caixa { min-height:180px !important; } .problemas { display:grid; gap:12px; padding:16px; border-radius:8px; background:var(--destaque); } .problemas small { display:block; font-size:14px; color:var(--suave); }
.entrar { display:grid; gap:16px; } .rotulo { display:grid; gap:6px; font-weight:600; } .rotulo .campo { font-weight:400; } .codigo { padding:18px; border-radius:8px; background:var(--destaque); font-size:22px; line-height:30px; font-weight:600; text-align:center; letter-spacing:.04em; user-select:all; overflow-wrap:anywhere; }
.contas { width:100%; } .conta { display:flex; flex-wrap:wrap; align-items:center; gap:10px 16px; padding:12px 0; border-top:1px solid var(--linha); } .conta:last-child { border-bottom:1px solid var(--linha); } .conta > div { flex:1 1 180px; } .ajustes .campo.curta, .ajustes .em-linha form .campo, .ajustes form.em-linha .campo { min-width:0; width:190px; } .ajustes .campo.hora { width:148px; }
.instalar { justify-content:center; padding:32px; background:var(--lateral); } .instalar .passo { display:grid; gap:18px; width:min(620px,100%); margin:auto; padding:40px 44px; border-radius:12px; background:var(--fundo); } .passo svg { width:76px; }
dialog { width:min(520px,calc(100vw - 32px)); padding:28px 32px; border:0; border-radius:12px; color:var(--texto); background:var(--fundo); } dialog::backdrop { background:rgba(10,20,30,.55); } dialog h2 { font-size:24px; line-height:30px; margin-bottom:10px; } dialog p, dialog ul { margin-bottom:20px; } dialog .botoes { justify-content:flex-end; } dialog ul { padding-left:20px; display:grid; gap:6px; }
.barra { height:8px; margin-bottom:20px; background:var(--linha); } .barra i { display:block; height:100%; background:var(--acao); }

@media (max-width:1180px) { .barra-topo { flex-wrap:wrap; gap:0 20px; padding:6px 24px 0; } .barra-topo > strong { display:none; } .barra-topo nav { min-height:46px; } .trabalho, .lado { padding:24px; } .relogio b { font-size:48px; line-height:56px; } .tela.com-lado { grid-template-columns:minmax(0,1fr) 330px; } }
@media (max-width:900px) { .tela.com-lado { grid-template-columns:minmax(0,1fr); } .foco { padding:22px; } .foco-topo { flex-direction:column-reverse; gap:12px; } .relogio { text-align:left; } .item > time, .item > .quanto { flex-basis:84px; } .item > .quando { flex-basis:120px; } .ajustes section { grid-template-columns:minmax(0,1fr); } .busca-geral { flex:1 1 200px; } }
"""

_FICHA = ("<rect width='48' height='48' rx='10' fill='#1d4ed8'/><path d='M12 13h6.5a3.5 3.5 0 0 0 7 0H36a3 3 0 0 1 3 3v16a3 3 0 0 1-3 3H25.5a3.5 3.5 0 0 0-7 0H12a3 3 0 0 1-3-3V16a3 3 0 0 1 3-3z' fill='#fff'/>"
          "<path d='M22 19v10' stroke='#1d4ed8' stroke-width='2.2' stroke-dasharray='2.6 2.6'/><path d='M27 24l3 3 5-6' fill='none' stroke='#1d4ed8' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/>")
LOGO = "<svg viewBox='0 0 48 48' aria-hidden='true'>" + _FICHA + "</svg>"
FAVICON = "data:image/svg+xml," + quote("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'>" + _FICHA + "</svg>")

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
    "memoria": "<rect x='2' y='7' width='20' height='10' rx='2'/><path d='M7 7v5M12 7v5M17 7v5M6 17v3M18 17v3'/>",
    "certo": "<path d='M4 13l5 5L20 6'/>",
    "enviar": "<path d='M4 5h16v12H9l-5 4z'/><path d='M12 8v3M12 14h.01'/>",
    "ativos": "<rect x='2' y='4' width='14' height='11' rx='2'/><path d='M6 19h6M9 15v4'/><rect x='17' y='9' width='6' height='11' rx='1.5' fill='currentColor'/>",
    "ajustes": "<circle cx='12' cy='12' r='3.2'/><path d='M12 2v4M12 18v4M2 12h4M18 12h4M4.9 4.9l2.9 2.9M16.2 16.2l2.9 2.9M19.1 4.9l-2.9 2.9M7.8 16.2l-2.9 2.9'/>",
    "mais": "<path d='M12 5v14M5 12h14'/>",
    "baixar": "<path d='M12 4v11M7 10l5 5 5-5M4 20h16'/>",
    "atualizar": "<path d='M20 11a8 8 0 1 0-2.3 6.2M20 5v6h-6'/>",
    "buscar": "<circle cx='10.5' cy='10.5' r='6.5'/><path d='M15.5 15.5L21 21'/>",
    "seta": "<path d='M4 12h15M13 6l6 6-6 6'/>",
    "conta": "<circle cx='12' cy='8' r='4'/><path d='M4 20c1-4 4-6 8-6s7 2 8 6'/>",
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
  var vivo, mudou = false, enviando = false; function ligar() { if (vivo) vivo.close(); vivo = new EventSource('/programa/vivo'); vivo.addEventListener('mudou', function () { mudou = true; trocar(); }); }
  // Chegou novidade: mostra na hora, mas nunca por cima do que a pessoa está escrevendo ou enviando.
  function trocar() {
    if (!mudou || enviando || !document.querySelector('[data-ao-vivo]') || document.querySelector('dialog[open], .gaveta') || /acao=/.test(location.search)) return;
    var escrito = [].some.call(document.querySelectorAll('input, textarea'), function (c) { return c.value !== c.defaultValue; });
    if (!escrito) location.reload();
  }
  setInterval(trocar, 3000);
  addEventListener('pagehide', function () { vivo.close(); }); addEventListener('pageshow', function (e) { if (e.persisted) location.reload(); }); ligar();
  if (document.querySelector('.modo')) document.querySelector('.modo').addEventListener('click', function () {
    raiz.dataset.modo = raiz.dataset.modo === 'escuro' ? 'claro' : 'escuro'; try { localStorage.setItem('modo', raiz.dataset.modo); } catch (e) {}
    chamar('config', { modo: raiz.dataset.modo }).catch(function () {});
  });
  document.querySelectorAll('[data-fechar]').forEach(function (b) { b.addEventListener('click', function () { b.closest('dialog').close(); }); });
  if (el('d-novidades')) el('d-novidades').showModal();
  // Um clique só em cada botão de enviar
  document.querySelectorAll('form:not([data-baixa])').forEach(function (f) { f.addEventListener('submit', function () { enviando = true; setTimeout(function () { f.querySelectorAll('button').forEach(function (b) { b.disabled = true; }); }); }); });
  document.querySelectorAll('.solucao').forEach(function (b) { b.addEventListener('click', function () { var t = document.querySelector('textarea[name=solucao]'); t.value = b.dataset.solucao; t.focus(); }); });
  addEventListener('keydown', function (e) { var x = document.querySelector('.gaveta .fechar'); if (e.key === 'Escape' && x && !document.querySelector('dialog[open]')) x.click(); });
  var chegou = document.querySelector('.chegou'); if (chegou) chegou.scrollIntoView({ block: 'nearest' });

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

# Ctrl+V na anotação usa o print que está na área de transferência.
SCRIPT_ANOTAR = """
(function () {
  var campo = document.getElementById('imagem'), aviso = document.getElementById('colar'); if (!campo) return;
  document.addEventListener('paste', function (e) {
    var f = [].filter.call(e.clipboardData.files, function (f) { return /^image\\//.test(f.type); })[0]; if (!f) return;
    e.preventDefault(); var d = new DataTransfer(); d.items.add(f); campo.files = d.files; aviso.textContent = 'Print colado. Clique em Salvar anotação.';
  });
})();
"""

# O campo do topo filtra a lista da tela enquanto a pessoa digita. Enter procura em tudo.
SCRIPT_BUSCA = """
(function () {
  var busca = document.querySelector('.busca'), filtros = [].slice.call(document.querySelectorAll('.filtro')), nada = document.querySelector('.nada');
  function simples(t) { return t.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g, ''); }
  function filtrar() {
    var termo = simples(busca.value), f = document.querySelector('.filtro[aria-pressed=true]'), qual = f ? f.dataset.situacao : '', visiveis = 0;
    document.querySelectorAll('.achavel').forEach(function (l) {
      l.hidden = simples(l.textContent).indexOf(termo) < 0 || !!qual && l.dataset.situacao !== qual; if (!l.hidden) visiveis++;
    });
    nada.hidden = visiveis > 0;
  }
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
  if (!el('dias')) return;
  el('dias').addEventListener('change', function () { salvar({ dias_sem_contato: this.value }, 'r-dias'); });
  el('expediente').addEventListener('change', function () { salvar({ expediente: this.checked ? 'sim' : 'nao' }, 'r-prazo'); });
  document.querySelectorAll('.hora').forEach(function (c) { c.addEventListener('change', function () {
    var h = document.querySelectorAll('.hora'), d = {}; if (!h[0].value || !h[1].value || h[0].value >= h[1].value) { el('r-prazo').textContent = 'O fim precisa ser depois do começo.'; return; }
    h.forEach(function (o) { d[o.dataset.chave] = o.value; }); salvar(d, 'r-prazo');
  }); });
  el('categorias').addEventListener('change', function () { salvar({ categorias: this.value }, 'r-categorias'); });
  el('rede').addEventListener('change', function () {
    var c = this; el('r-rede').textContent = 'Salvando...';
    chamar('rede', { ligar: c.checked }).then(function (r) { el('r-rede').textContent = r.reabre ? 'Salvo. O programa vai fechar e abrir de novo em alguns segundos.' : 'Salvo. Vale na próxima vez que o programa abrir.'; }, function (e) { c.checked = !c.checked; el('r-rede').textContent = 'Não deu para mudar: ' + e.message; });
  });
  document.querySelectorAll('.prazo').forEach(function (c) { c.addEventListener('change', function () { var d = {}; d[c.dataset.chave] = c.value; salvar(d, 'r-prazo'); }); });
  el('relogio').addEventListener('change', function () { salvar({ relogio: this.checked ? 'sim' : 'nao' }, 'r-inicio'); });
  el('atualizar-sozinho').addEventListener('change', function () { salvar({ atualizar_sozinho: this.checked ? 'sim' : 'nao' }, 'r-inicio'); });
  el('avisar').addEventListener('change', function () { salvar({ avisar: this.checked ? 'sim' : 'nao' }, 'r-inicio'); });
  el('copiar').addEventListener('click', function () {
    var b = this; b.disabled = true; el('r-copia').textContent = 'Copiando...';
    chamar('copiar', { pasta: el('pasta-copia').value }).then(function (r) { el('r-copia').textContent = 'Cópia feita agora em ' + r.pasta; }, function (e) { el('r-copia').textContent = 'Não deu para copiar: ' + e.message; })
      .then(function () { b.disabled = false; });
  });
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
