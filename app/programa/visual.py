"""Aparência do programa: o mesmo visual de peças de montar do Inventário de Máquinas."""

ESTILO = """
:root { --tinta:#1b1d2e; --amarelo:#ffc928; --vermelho:#e8322a; --laranja:#ff8a00; --verde:#19b36b;
  --fundo:#fff7e3; --superficie:#fff; --superficie-2:#fff1cc; --texto:#1b1d2e; --texto-2:#34374f; --mudo:#6e6a7c;
  --cor:#e8322a; --barra:#ffc928;
  --titulo:"Segoe UI Black","Segoe UI Variable Display","Arial Black",system-ui,sans-serif; }
[data-amostra=padrao] { --cor:#e8322a; --barra:#ffc928; }
html[data-cor=roxo], [data-amostra=roxo] { --cor:#6c4df6; --barra:#b9a9fb; } html[data-cor=azul], [data-amostra=azul] { --cor:#2563eb; --barra:#93b4f8; }
html[data-cor=verde], [data-amostra=verde] { --cor:#15803d; --barra:#86d9a5; } html[data-cor=vermelho], [data-amostra=vermelho] { --cor:#dc2626; --barra:#f2a0a0; }
html[data-cor=laranja], [data-amostra=laranja] { --cor:#c2410c; --barra:#f7b48c; } html[data-cor=rosa], [data-amostra=rosa] { --cor:#db2777; --barra:#f0a1c6; }
html[data-modo=escuro] { --tinta:#05060c; --vermelho:#e23b32; --fundo:#1c1615; --superficie:#2a2120;
  --superficie-2:#382c2a; --texto:#f7f1e6; --texto-2:#e2d8cc; --mudo:#b5a89e; color-scheme:dark; }
* { box-sizing:border-box; }
body { margin:0; min-height:100vh; font:14px/1.45 "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;
  color:var(--texto); background:var(--fundo) radial-gradient(color-mix(in srgb,var(--texto) 9%,transparent) 1.2px,transparent 1.3px) 0 0/22px 22px; }
h1,h2,h3 { margin:0; font-family:var(--titulo); font-weight:900; text-transform:uppercase; letter-spacing:-.01em; }
button,input { font:inherit; color:inherit; } button { cursor:pointer; }
:focus-visible { outline:3px solid var(--laranja); outline-offset:2px; }
.ic { width:18px; height:18px; flex:none; fill:none; stroke:currentColor; stroke-width:2.2; stroke-linecap:round; stroke-linejoin:round; }

.nav { position:sticky; top:0; z-index:5; display:flex; align-items:center; gap:18px; padding:12px 26px 14px;
  background:var(--barra); color:#1b1d2e; border-bottom:3px solid var(--tinta); }
.marca { display:flex; align-items:center; gap:10px; }
.marca strong { display:block; font:900 20px/1.1 var(--titulo); text-transform:uppercase; letter-spacing:-.02em; }
.marca span { color:#34303a; font-weight:600; font-size:12.5px; }
.bloco { width:54px; height:46px; overflow:visible; }
.bloco rect { fill:var(--cor); stroke:#1b1d2e; stroke-width:2.5; }
.bloco text { font:900 17px "Segoe UI Black","Arial Black",sans-serif; fill:#fff; }
.abas { display:flex; gap:8px; margin:0 auto; }
.aba { display:flex; align-items:center; gap:8px; padding:8px 15px; border-radius:12px; border:2.5px solid transparent;
  background:none; font-weight:800; white-space:nowrap; }
.aba:hover { background:rgba(255,255,255,.45); }
.aba[aria-selected=true] { background:#fff; border-color:#1b1d2e; box-shadow:3px 3px 0 #1b1d2e; transform:translate(-1px,-1px); }
.aba b { background:#e8322a; color:#fff; border:2px solid #1b1d2e; border-radius:99px; padding:0 7px; font-size:12px; }
.acoes { display:flex; gap:10px; }
.acao { display:flex; align-items:center; gap:8px; height:40px; padding:0 14px; border:2.5px solid #1b1d2e; border-radius:12px; background:#fff;
  font-weight:800; white-space:nowrap; }
.acao.nova { background:var(--cor); color:#fff; box-shadow:3px 3px 0 #1b1d2e; }
.modo { display:grid; place-items:center; width:40px; height:40px; border-radius:12px; border:2.5px solid #1b1d2e; background:#fff; }

main { max-width:1320px; margin:0 auto; padding:28px 36px 20px; }
.vista[hidden] { display:none; }
.vista > * + * { margin-top:22px; }
.vista-topo h1 { font-size:30px; } .vista-topo p { margin:4px 0 0; color:var(--texto-2); max-width:75ch; }
.cartao { background:var(--superficie); border:2.5px solid var(--tinta); border-radius:14px; box-shadow:4px 4px 0 var(--tinta); padding:20px; }
.cartao h3 { font-size:14px; letter-spacing:.02em; margin-bottom:14px; }

.destaque { position:relative; display:flex; align-items:center; justify-content:space-between; gap:28px; padding:32px 36px;
  background:var(--cor); color:#fff; border:3px solid var(--tinta); border-radius:14px; box-shadow:6px 6px 0 var(--tinta); }
.destaque .sobre { font-weight:700; font-size:13px; }
.destaque h1 { font-size:clamp(28px,4vw,42px); line-height:1.1; margin:4px 0 8px; overflow-wrap:anywhere; }
.selo { flex:none; text-align:center; background:var(--barra); color:#1b1d2e; border:3px solid var(--tinta); border-radius:14px;
  box-shadow:4px 4px 0 var(--tinta); padding:14px 24px; transform:rotate(-2deg); font-weight:700; }
.selo b { display:block; font:900 44px/1 var(--titulo); }

.numeros { display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:18px; }
.numero { display:grid; grid-template-columns:auto 1fr; column-gap:14px; align-items:center; padding:16px 18px; text-align:left; }
.numero .caixa { grid-row:span 2; display:grid; place-items:center; width:46px; height:46px; border-radius:12px; border:2.5px solid var(--tinta); }
.numero strong { font:900 26px/1.1 var(--titulo); } .numero > span:last-child { color:var(--texto-2); }
.c-verm { background:var(--vermelho); color:#fff; } .c-lar { background:var(--laranja); color:#1b1d2e; }
.c-verd { background:var(--verde); color:#1b1d2e; } .c-ama { background:var(--barra); color:#1b1d2e; }

.duas { display:grid; grid-template-columns:1.25fr 1fr; gap:22px; align-items:start; }
.lista { list-style:none; margin:0; padding:0; display:grid; gap:10px; }
.lista li { display:flex; gap:12px; align-items:center; padding:10px 14px; border:2px solid var(--tinta); border-radius:10px;
  background:var(--superficie-2); font-weight:600; overflow-wrap:anywhere; }
.lista .ponto { width:14px; height:14px; border-radius:4px; border:2px solid var(--tinta); flex:none; }
dl { margin:0; display:grid; grid-template-columns:auto 1fr; gap:9px 18px; }
dt { color:var(--mudo); font-weight:600; } dd { margin:0; font-weight:600; overflow-wrap:anywhere; }

.barra { height:16px; border:2px solid var(--tinta); border-radius:99px; background:var(--superficie-2); overflow:hidden; }
.barra i { display:block; height:100%; border-right:2px solid var(--tinta); }
.ok { background:var(--verde); } .atencao { background:var(--amarelo); } .critico { background:var(--vermelho); }
.discos { display:grid; grid-template-columns:repeat(auto-fill,minmax(320px,1fr)); gap:20px; }
.disco-topo { display:flex; justify-content:space-between; align-items:baseline; margin-bottom:12px; }
.disco-topo strong { font:900 24px/1 var(--titulo); } .disco p { margin:10px 0 0; color:var(--texto-2); }

.etiqueta { display:inline-block; padding:2px 10px; border:2px solid var(--tinta); border-radius:99px; font-weight:800; font-size:12px;
  white-space:nowrap; background:var(--superficie); color:var(--texto); }
.s-problema { background:var(--vermelho); color:#fff; } .s-desatualizado { background:var(--laranja); color:#1b1d2e; }
.s-conferir { background:var(--superficie-2); }
.s-antigo { background:var(--amarelo); color:#1b1d2e; } .s-ok { background:var(--verde); color:#1b1d2e; }

.aviso { display:flex; gap:14px; align-items:center; padding:14px 18px; border:2.5px solid var(--tinta); border-radius:14px;
  box-shadow:4px 4px 0 var(--tinta); background:var(--superficie); font-weight:600; }
.aviso .ic { width:26px; height:26px; } .aviso.bom { background:var(--verde); color:#1b1d2e; } .aviso.duvida { background:var(--amarelo); color:#1b1d2e; }
.pecas { display:grid; grid-template-columns:repeat(auto-fill,minmax(360px,1fr)); gap:18px; }
.peca { padding:16px 18px; } .peca.s-t-problema { border-top:9px solid var(--vermelho); } .peca.s-t-desatualizado { border-top:9px solid var(--laranja); }
.peca h2 { font:800 16px/1.3 "Segoe UI",system-ui,sans-serif; text-transform:none; margin:8px 0 10px; letter-spacing:0; overflow-wrap:anywhere; }
.peca h2 small { display:block; color:var(--mudo); font-weight:600; font-size:12.5px; }
.troca { display:flex; align-items:center; gap:10px; }
.troca div { flex:1; min-width:0; padding:8px 12px; border:2px solid var(--tinta); border-radius:10px; background:var(--superficie-2); overflow-wrap:anywhere; }
.troca div:last-child { background:var(--verde); color:#1b1d2e; } .troca small { display:block; } .troca b { font-size:15px; }
.peca p { margin:0 0 10px; color:var(--texto-2); }
.passos { margin:0; padding-left:20px; display:grid; gap:6px; }
.btn { display:inline-flex; align-items:center; gap:8px; margin-top:14px; padding:9px 16px; background:var(--cor); color:#fff; text-decoration:none;
  border:2.5px solid var(--tinta); border-radius:10px; box-shadow:3px 3px 0 var(--tinta); font-weight:800; }
.btn:hover { transform:translate(-1px,-1px); box-shadow:4px 4px 0 var(--tinta); } .btn:active { transform:translate(2px,2px); box-shadow:1px 1px 0 var(--tinta); }

.ferramentas { display:flex; flex-wrap:wrap; gap:10px; align-items:center; }
.busca { flex:1 1 260px; max-width:380px; padding:9px 14px; border:2px solid var(--tinta); border-radius:10px; background:var(--superficie); }
.chip { padding:6px 14px; border:2px solid var(--tinta); border-radius:99px; background:var(--superficie); font-weight:700; }
.chip[aria-pressed=true] { background:var(--cor); color:#fff; }
.tabela { padding:0; overflow:auto; } table { width:100%; border-collapse:collapse; }
th { text-align:left; background:var(--barra); color:#1b1d2e; font-weight:900; padding:11px 16px; border-bottom:2.5px solid var(--tinta); }
td { padding:10px 16px; border-bottom:2px solid color-mix(in srgb,var(--texto) 13%,transparent); overflow-wrap:anywhere; }
tr:last-child td { border-bottom:0; } td small { color:var(--mudo); display:block; }
td a { color:inherit; font-weight:700; }
td.fixo { white-space:nowrap; }
.nada { padding:18px; margin:0; color:var(--texto-2); font-weight:600; }
input, select, textarea { font:inherit; }
.campo { width:100%; padding:9px 12px; color:inherit; background:var(--superficie-2); border:2px solid var(--tinta); border-radius:10px; }
.campos { display:grid; grid-template-columns:1fr 1fr; gap:12px 16px; margin-bottom:14px; } .campos label { font-weight:700; } .campos small { font-weight:400; color:var(--mudo); }
.ajustes { display:grid; grid-template-columns:1fr 1fr; gap:22px; align-items:start; } .ajustes p { margin:0 0 12px; color:var(--texto-2); } .ajustes .larga { grid-column:1/-1; }
.cores { display:flex; flex-wrap:wrap; gap:12px; }
.cor { display:flex; align-items:center; gap:9px; padding:7px 14px 7px 8px; font-weight:700; background:var(--superficie-2); border:2px solid var(--tinta); border-radius:99px; }
.cor[aria-pressed=true] { box-shadow:3px 3px 0 var(--tinta); outline:3px solid var(--cor); outline-offset:1px; }
.cor i { width:26px; height:26px; border:2px solid var(--tinta); border-radius:50%; background:linear-gradient(135deg,var(--cor) 50%,var(--barra) 50%); }
.linha { display:flex; flex-wrap:wrap; gap:12px; align-items:center; } .linha .campo { flex:1 1 300px; } .linha .btn { margin:0; }
.marcar { display:flex; gap:10px; align-items:center; font-weight:600; margin:0 0 12px; } .marcar input { width:20px; height:20px; accent-color:var(--cor); }
.recado { font-weight:700; min-height:1.4em; margin:10px 0 0 !important; }
ul.avisos { margin:0; padding-left:18px; } .col-disco { min-width:170px; } .col-disco .barra { height:12px; }
td.qtd { font:900 18px/1 var(--titulo); text-align:right; } th.qtd { text-align:right; } .velho { color:var(--laranja); font-weight:700; }
.btn.mini { margin:0; padding:4px 11px; border-width:2px; box-shadow:2px 2px 0 var(--tinta); font-size:12.5px; }
.palco { min-height:calc(100vh - 150px); display:grid; place-items:center; } .palco .cartao { width:min(560px,100%); padding:34px 38px; }
.palco h1 { font-size:27px; margin-bottom:8px; } .palco p { margin:0 0 18px; color:var(--texto-2); }
.montagem { display:flex; align-items:flex-end; gap:6px; height:74px; margin-bottom:20px; }
.montagem i { position:relative; width:54px; height:32px; border:2.5px solid var(--tinta); border-radius:7px; background:var(--cor); animation:pular 1.5s ease-in-out infinite; }
.montagem i:nth-child(even) { background:var(--barra); animation-delay:.18s; } .montagem i:nth-child(3) { animation-delay:.36s; } .montagem i:nth-child(4) { animation-delay:.54s; }
.montagem i::before, .montagem i::after { content:""; position:absolute; top:-9px; width:12px; height:8px; border:2.5px solid var(--tinta); border-bottom:0; border-radius:4px 4px 0 0; background:inherit; }
.montagem i::before { left:7px; } .montagem i::after { right:7px; }
@keyframes pular { 0%,55%,100% { transform:none; } 25% { transform:translateY(-28px); } }
@media (prefers-reduced-motion:reduce) { .montagem i { animation:none; } }
.etapas { list-style:none; margin:0; padding:0; display:grid; gap:7px; font-weight:600; } .etapas li::before { content:"✓ "; color:var(--verde); font-weight:900; }
.etapas li:last-child::before { content:"… "; color:var(--mudo); }
@media (max-width:820px) { .ajustes,.campos { grid-template-columns:1fr; } }
.acoes-driver { margin-top:14px; gap:9px; } .acoes-driver .btn { margin:0; } a.btn.claro { color:var(--texto); }
.fabricantes li { justify-content:space-between; flex-wrap:wrap; } .fabricantes small { display:block; font-weight:400; color:var(--texto-2); } .fabricantes li > div:first-child { flex:1 1 300px; }
dialog { width:min(620px,calc(100vw - 32px)); max-height:calc(100vh - 40px); overflow:auto; padding:24px; color:var(--texto); background:var(--superficie);
  border:3px solid var(--tinta); border-radius:14px; box-shadow:8px 8px 0 var(--tinta); }
dialog::backdrop { background:rgba(10,10,20,.55); }
dialog h2 { font-size:20px; margin-bottom:10px; } dialog p, dialog ul { margin:0 0 14px; } dialog label { font-weight:800; display:block; margin-bottom:6px; }
dialog textarea { width:100%; min-height:96px; padding:10px 12px; font:inherit; color:inherit; background:var(--superficie-2); border:2px solid var(--tinta); border-radius:10px; resize:vertical; }
dialog img { display:block; width:100%; max-height:230px; object-fit:cover; object-position:top; border:2px solid var(--tinta); border-radius:10px; margin:14px 0 6px; }
.botoes { display:flex; justify-content:flex-end; gap:12px; margin-top:6px; } .btn.claro { background:var(--superficie); color:var(--texto); }
.btn:disabled { opacity:.5; pointer-events:none; }
[hidden] { display:none !important; }
footer { max-width:1320px; margin:0 auto; padding:6px 36px 30px; color:var(--mudo); font-size:12.5px; }

@media (max-width:1420px) { .acao span { display:none; } .acao { padding:0 10px; } }
@media (max-width:1200px) { .aba span { display:none; } .duas { grid-template-columns:1fr; } }
@media (max-width:640px) { .nav { padding:10px 14px; gap:10px; flex-wrap:wrap; } main { padding:18px 16px; } .abas { order:3; margin:0; } .aba { padding:8px 11px; }
  .acoes { margin-left:auto; } .destaque { flex-direction:column; align-items:flex-start; padding:24px 22px; } .numeros,.pecas,.discos { grid-template-columns:1fr; }
  .troca { gap:6px; } .troca div { padding:8px; } .troca b { font-size:13px; } }
@media print { .abas,.acoes,.ferramentas,.btn { display:none; } .nav { position:static; } .vista[hidden] { display:block; } .vista { margin-bottom:26px; } }
.linhas { display:grid; grid-template-columns:350px 1fr; gap:22px; align-items:start; } .linhas > div { display:grid; gap:18px; }
.formulario label { display:block; font-weight:700; margin-bottom:12px; } .formulario .campo { margin-top:4px; font-weight:400; } textarea.campo { min-height:104px; resize:vertical; }
.formulario .btn { width:100%; justify-content:center; margin:4px 0 0; }
.trilho { display:grid; grid-template-columns:52px 1fr 26px; gap:10px; align-items:center; margin-bottom:10px; font-weight:600; } .trilho b { text-align:right; }
.abas-lista { display:flex; flex-wrap:wrap; gap:10px; } a.chip { color:inherit; text-decoration:none; } a.chip.ativa { background:var(--cor); color:#fff; }
a.aba, a.acao { color:inherit; text-decoration:none; } a.aba[aria-current] { background:#fff; border-color:#1b1d2e; box-shadow:3px 3px 0 #1b1d2e; transform:translate(-1px,-1px); }
.problemas { display:grid; gap:9px; margin:0 0 14px; padding:12px 14px; border:2px solid var(--tinta); border-radius:10px; background:var(--superficie-2); }
.problemas legend, .problemas b { font-weight:800; } .formulario .problemas .marcar { display:flex; font-weight:600; margin:0; align-items:flex-start; } .problemas .marcar input { flex:none; } .problemas small { display:block; color:var(--mudo); font-weight:400; }
.aviso .texto { flex:1; min-width:0; } .aviso .texto small { display:block; font-weight:500; } .aviso form { margin:0; } .aviso .btn { margin:0; } .aviso.grave { background:var(--vermelho); color:#fff; } .aviso.grave .btn { background:#fff; color:#1b1d2e; }
td form { margin:0 0 6px; } td .btn.mini { white-space:nowrap; }
.chamado { padding:18px 20px; border-left-width:10px; } .chamado.alta { border-left-color:var(--vermelho); } .chamado.media { border-left-color:var(--laranja); } .chamado.baixa { border-left-color:var(--verde); }
.chamado-topo { display:flex; flex-wrap:wrap; gap:9px; align-items:center; } .chamado-topo h2 { flex:1; min-width:200px; font:800 16px/1.3 "Segoe UI",system-ui,sans-serif; text-transform:none; letter-spacing:0; overflow-wrap:anywhere; }
.chamado p { margin:8px 0; white-space:pre-wrap; overflow-wrap:anywhere; } .chamado .meta { color:var(--mudo); } .chamado:target { box-shadow:8px 8px 0 var(--cor); }
.chamado form { display:flex; flex-wrap:wrap; gap:10px; margin-top:12px; } .chamado form .campo { flex:1 1 220px; } .chamado form .btn { margin:0; }
.maquina { padding:8px 12px; margin-top:10px; background:var(--superficie-2); border:2px solid var(--tinta); border-radius:10px; font-weight:600; }
.p-alta { background:var(--vermelho); color:#fff; } .p-media { background:var(--laranja); color:#1b1d2e; } .p-baixa { background:var(--verde); color:#1b1d2e; }
@media (max-width:980px) { .linhas { grid-template-columns:1fr; } }
"""


FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 40'%3E%3Cg fill='%23e8322a' stroke='%231b1d2e' stroke-width='2.5'%3E"
           "%3Crect x='6' y='2' width='12' height='7' rx='2.5'/%3E%3Crect x='30' y='2' width='12' height='7' rx='2.5'/%3E%3Crect x='1' y='7' width='46' height='31' rx='6'/%3E%3C/g%3E"
           "%3Ctext x='24' y='29' text-anchor='middle' font-family='Arial Black' font-weight='900' font-size='17' fill='%23fff'%3ETI%3C/text%3E%3C/svg%3E")

SCRIPT_MODO = """
(function () { if (document.documentElement.dataset.modo) return; var m; try { m = localStorage.getItem('modo'); } catch (e) {}
document.documentElement.dataset.modo = m || (matchMedia('(prefers-color-scheme: dark)').matches ? 'escuro' : 'claro'); })();
"""

LOGO = ("<svg viewBox='0 0 48 40' class='bloco' aria-hidden='true'><rect x='6' y='2' width='12' height='7' rx='2.5'/>"
        "<rect x='30' y='2' width='12' height='7' rx='2.5'/><rect x='1' y='7' width='46' height='31' rx='6'/>"
        "<text x='24' y='29' text-anchor='middle'>TI</text></svg>")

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
  new EventSource('/programa/vivo');
  document.querySelector('.modo').addEventListener('click', function () {
    raiz.dataset.modo = raiz.dataset.modo === 'escuro' ? 'claro' : 'escuro';
    chamar('config', { modo: raiz.dataset.modo }).catch(function () {});
  });
  document.querySelectorAll('[data-fechar]').forEach(function (b) { b.addEventListener('click', function () { b.closest('dialog').close(); }); });
  if (el('d-novidades')) el('d-novidades').showModal();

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
    caixa.innerHTML = ''; caixa.hidden = !m.problemas.length;
    if (m.problemas.length) { var b = document.createElement('b'); b.textContent = 'Problemas encontrados pelo inventário'; caixa.appendChild(b); }
    m.problemas.forEach(function (p) {
      var l = document.createElement('label'), i = document.createElement('input'), t = document.createElement('span');
      l.className = 'marcar'; i.type = 'checkbox'; i.name = 'problemas'; i.value = p.codigo; i.checked = !p.chamado; t.textContent = p.texto;
      if (p.chamado) { var s = document.createElement('small'); s.textContent = 'já está no chamado #' + p.chamado; t.appendChild(s); }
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
  document.querySelectorAll('.filtravel').forEach(function (area) {
    var busca = area.querySelector('.busca'), chips = [].slice.call(area.querySelectorAll('.chip')), nada = area.querySelector('.nada');
    function filtrar() {
      var termo = busca.value.toLowerCase(), situacao = area.querySelector('.chip[aria-pressed=true]').dataset.situacao, visiveis = 0;
      area.querySelectorAll('tbody tr').forEach(function (l) {
        l.hidden = l.textContent.toLowerCase().indexOf(termo) < 0 || !!situacao && l.dataset.situacao !== situacao; if (!l.hidden) visiveis++;
      });
      nada.hidden = visiveis > 0;
    }
    busca.addEventListener('input', filtrar);
    chips.forEach(function (c) { c.addEventListener('click', function () { chips.forEach(function (o) { o.setAttribute('aria-pressed', String(o === c)); }); filtrar(); }); });
  });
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
