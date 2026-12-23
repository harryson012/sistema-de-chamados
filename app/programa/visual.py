"""Marca, ícones e o JavaScript das telas. As folhas de estilo ficam em estilo.py."""

from urllib.parse import quote

from .estilo import ESTILO  # noqa: F401

_FICHA = ("<rect width='48' height='48' rx='10' fill='#1d4ed8'/><path d='M12 13h6.5a3.5 3.5 0 0 0 7 0H36a3 3 0 0 1 3 3v16a3 3 0 0 1-3 3H25.5a3.5 3.5 0 0 0-7 0H12a3 3 0 0 1-3-3V16a3 3 0 0 1 3-3z' fill='#fff'/>"
          "<path d='M22 19v10' stroke='#1d4ed8' stroke-width='2.2' stroke-dasharray='2.6 2.6'/><path d='M27 24l3 3 5-6' fill='none' stroke='#1d4ed8' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/>")
LOGO = "<svg viewBox='0 0 48 48' aria-hidden='true'>" + _FICHA + "</svg>"
FAVICON = "data:image/svg+xml," + quote("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'>" + _FICHA + "</svg>")

# Roda antes de a página aparecer, para não piscar no modo errado.
SCRIPT_MODO = """
(function () { if (document.documentElement.dataset.modo) return; var m; try { m = localStorage.getItem('modo'); } catch (e) {}
document.documentElement.dataset.modo = m || (matchMedia('(prefers-color-scheme: dark)').matches ? 'escuro' : 'claro'); })();
(function () { var r = document.documentElement.dataset, n = performance.getEntriesByType('navigation')[0];
  try { r.menu = localStorage.getItem('menu') || ''; } catch (e) {}
  // A sequência de entrada é da primeira vez que a tela aparece: a fila que se atualiza sozinha e a troca de chamado não a repetem.
  try { if (n && n.type === 'navigate' && sessionStorage.getItem('tela') !== location.pathname) r.entrada = 'sim'; sessionStorage.setItem('tela', location.pathname); } catch (e) {} })();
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
    "quadro": "<path d='M4 5h7v14H4zM15 5h5M15 10h5M15 15h5M15 19h3'/>",
    "fechados": "<path d='M4 8a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v2a2 2 0 0 0 0 4v2a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-2a2 2 0 0 0 0-4z'/><path d='M9 12l2 2 4-4'/>",
    "tarefas": "<path d='M4 9a8 8 0 0 1 14-3l2 2M20 4v4h-4M20 15a8 8 0 0 1-14 3l-2-2M4 20v-4h4'/>",
    "prender": "<path d='M4 5h16v14H4zM9 5v14M13 9l3 3-3 3'/>",
    "olho": "<path d='M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z'/><circle cx='12' cy='12' r='2.8'/>",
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
  // Trilho preso aberto ou compacto, guardado neste computador
  if (el('prender')) el('prender').addEventListener('click', function () { raiz.dataset.menu = raiz.dataset.menu === 'fixo' ? '' : 'fixo'; this.setAttribute('aria-pressed', String(raiz.dataset.menu === 'fixo')); try { localStorage.setItem('menu', raiz.dataset.menu); } catch (e) {} this.blur(); });
  // Avisos entram pela direita. Os de sucesso saem sozinhos; os de erro esperam a pessoa.
  document.querySelectorAll('.avisos .nota').forEach(function (n) {
    function sair() { n.classList.add('saindo'); setTimeout(function () { n.remove(); }, 200); }
    n.querySelector('button').addEventListener('click', sair); if (!n.classList.contains('erro')) { var t = setTimeout(sair, 7000); n.addEventListener('pointerenter', function () { clearTimeout(t); }); }
  });
  // Ctrl+K ou / vai para a busca
  addEventListener('keydown', function (e) { var b = document.querySelector('.busca'), a = document.activeElement; if (!b || document.querySelector('dialog[open], .gaveta')) return;
    if ((e.ctrlKey && e.key.toLowerCase() === 'k') || (e.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(a.tagName))) { e.preventDefault(); b.focus(); b.select(); } });
  // A fila volta na mesma altura depois de escolher um chamado
  var lista = document.querySelector('.quadro .lista'); if (lista) { try { lista.scrollTop = +sessionStorage.getItem('rolagem') || 0; } catch (e) {} lista.addEventListener('scroll', function () { try { sessionStorage.setItem('rolagem', lista.scrollTop); } catch (e) {} }, { passive: true }); }
  // O ponteiro da linha do dia anda com o relógio
  var regua = document.querySelector('.regua'); if (regua) setInterval(function () {
    var d = new Date(), m = d.getHours() * 60 + d.getMinutes(), a = +regua.dataset.abre, f = +regua.dataset.fecha; regua.style.setProperty('--agora', Math.max(0, Math.min(100, 100 * (m - a) / (f - a))) + '%');
    regua.querySelector('.agora').dataset.hora = ('0' + d.getHours()).slice(-2) + ':' + ('0' + d.getMinutes()).slice(-2);
  }, 30000);
  document.querySelectorAll('[data-fechar]').forEach(function (b) { b.addEventListener('click', function () { b.closest('dialog').close(); }); });
  if (el('d-novidades')) el('d-novidades').showModal();
  // Um clique só em cada botão de enviar
  document.querySelectorAll('form:not([data-baixa])').forEach(function (f) { f.addEventListener('submit', function (ev) { enviando = true; var b = ev.submitter; if (b && b.classList.contains('btn')) b.classList.add('enviando'); if (f.closest('.bilhete-grande')) f.closest('.bilhete-grande').classList.add('rasgou'); setTimeout(function () { f.querySelectorAll('button').forEach(function (b) { b.disabled = true; }); }); }); });
  document.querySelectorAll('.solucao').forEach(function (b) { b.addEventListener('click', function () { var t = document.querySelector('textarea[name=solucao]'); t.value = b.dataset.solucao; t.focus(); }); });
  addEventListener('keydown', function (e) { var x = document.querySelector('.gaveta .fechar'); if (e.key === 'Escape' && x && !document.querySelector('dialog[open]')) x.click(); });
  var chegou = document.querySelector('.chegou'); if (chegou) chegou.scrollIntoView({ block: 'nearest' });

  // Atualizar
  var botao = el('b-atualizar'); if (!botao) return;
  var texto = function (t) { el('t-atualizar').textContent = t; }, instalar = el('instalar-versao'), barra = el('barra-atualizar'), nova = '';
  function mostrarVersao(v) {
    nova = v.nova ? v.versao : '';
    if (nova) { botao.classList.add('nova'); botao.querySelector('span').textContent = botao.title = 'Atualizar para ' + nova; if (!botao.querySelector('.aviso-novo')) { var p = document.createElement('i'); p.className = 'aviso-novo'; botao.appendChild(p); } }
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
  var mais = document.getElementById('mais-peca'); if (mais) mais.addEventListener('click', function () {
    var linha = mais.previousElementSibling.cloneNode(true); linha.querySelector('select').value = ''; linha.querySelector('input').value = 1; mais.before(linha); linha.querySelector('select').focus();
  });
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
  var busca = document.querySelector('.busca'), filtros = [].slice.call(document.querySelectorAll('button.filtro')), nada = document.querySelector('.nada');
  function simples(t) { return t.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g, ''); }
  function filtrar() {
    var termo = simples(busca.value), f = document.querySelector('button.filtro[aria-pressed=true]'), qual = f ? f.dataset.situacao : '', visiveis = 0;
    document.querySelectorAll('.achavel').forEach(function (l) {
      l.hidden = simples(l.textContent).indexOf(termo) < 0 || !!qual && l.dataset.situacao !== qual; if (!l.hidden) visiveis++;
    });
    nada.hidden = visiveis > 0;
  }
  busca.addEventListener('input', filtrar);
  filtros.forEach(function (c) { c.addEventListener('click', function () { filtros.forEach(function (o) { o.setAttribute('aria-pressed', String(o === c)); }); filtrar(); }); });
})();
"""

# Dica das colunas e exportação em Excel, com o andamento de verdade.
SCRIPT_GRAFICOS = """
(function () {
  var colunas = document.querySelector('.colunas'); if (colunas) {
    var dica = document.createElement('div'); dica.className = 'dica'; dica.hidden = true; colunas.appendChild(dica);
    var mostrar = function (ev) { var c = ev.target.closest('.coluna'); dica.hidden = !c; if (!c) return; dica.textContent = c.dataset.dica; var x = c.offsetLeft + c.offsetWidth / 2, m = dica.offsetWidth / 2; dica.style.left = Math.max(0, Math.min(colunas.offsetWidth - 2 * m, x - m)) + 'px'; };
    colunas.addEventListener('pointermove', mostrar); colunas.addEventListener('focusin', mostrar); ['pointerleave', 'focusout'].forEach(function (n) { colunas.addEventListener(n, function () { dica.hidden = true; }); });
  }
  document.querySelectorAll('[data-abrir]').forEach(function (b) { b.addEventListener('click', function () { document.getElementById(b.dataset.abrir).showModal(); }); });
  var f = document.querySelector('form[data-baixa]'); if (!f) return;
  var opcoes = f.querySelectorAll('[name=formato]'), escolhido = function () { return f.querySelector('[name=formato]:checked').value; };
  opcoes.forEach(function (o) { o.addEventListener('change', function () { var tudo = f.mes.querySelector('option[value=""]'); tudo.disabled = !/xlsx$/.test(escolhido()); if (tudo.disabled && !f.mes.value) f.mes.selectedIndex = 0; }); });
  f.addEventListener('submit', function (ev) {
    ev.preventDefault(); var caixa = f.querySelector('.andamento'), barra = caixa.querySelector('i'), texto = caixa.querySelector('p'), botao = f.querySelector('.acao'), nome = 'chamados.xlsx';
    caixa.hidden = false; caixa.className = 'andamento'; barra.style.width = '8%'; texto.textContent = /pdf$/.test(escolhido()) ? 'Montando a página, leva alguns segundos...' : 'Juntando os chamados...'; botao.disabled = true;
    fetch(escolhido() + '?mes=' + encodeURIComponent(f.mes.value)).then(function (r) {
      if (!r.ok) return r.json().catch(function () { return {}; }).then(function (j) { throw new Error(r.status === 401 ? 'entre de novo na sua conta' : j.detail || 'o programa respondeu com erro'); }); nome = (/filename="([^"]+)"/.exec(r.headers.get('Content-Disposition') || '') || [0, nome])[1];
      var total = +r.headers.get('Content-Length') || 0, leitor = r.body.getReader(), partes = [], lido = 0; texto.textContent = 'Baixando...';
      return (function ler() { return leitor.read().then(function (p) { if (p.done) return new Blob(partes); partes.push(p.value); lido += p.value.length; if (total) barra.style.width = Math.max(8, 100 * lido / total) + '%'; return ler(); }); })();
    }).then(function (b) {
      var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = nome; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 10000);
      barra.style.width = '100%'; caixa.classList.add('pronto'); texto.textContent = 'Pronto. ' + nome + ' está na pasta Downloads.';
    }).catch(function (e) { caixa.classList.add('falhou'); texto.textContent = 'Não deu para exportar: ' + (e.message === 'Failed to fetch' ? 'o programa foi fechado' : e.message) + '.'; }).then(function () { botao.disabled = false; });
  });
})();
"""

# Ajustes: o índice acompanha a parte que está na tela.
SCRIPT_INDICE = """
(function () {
  var links = [].slice.call(document.querySelectorAll('.indice a')); if (!links.length) return;
  function marcar(id) { links.forEach(function (a) { if (a.hash === '#' + id) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); }); }
  var partes = links.map(function (a) { return document.getElementById(a.hash.slice(1)); }), clicado = 0;
  function olhar() { if (Date.now() - clicado < 700) return; var atual = partes[0]; partes.forEach(function (p) { if (p.getBoundingClientRect().top < innerHeight * .35) atual = p; }); if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4) atual = partes[partes.length - 1]; marcar(atual.id); }
  links.forEach(function (a) { a.addEventListener('click', function () { clicado = Date.now(); marcar(a.hash.slice(1)); }); });
  addEventListener('scroll', olhar, { passive: true }); if (location.hash && document.getElementById(location.hash.slice(1))) { clicado = Date.now(); marcar(location.hash.slice(1)); } else olhar();
})();
"""

# Busca: pinta onde o termo aparece, sem ligar para acento.
SCRIPT_MARCAR = """
(function () {
  var simples = function (t) { return t.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g, ''); }, palavras = simples(document.querySelector('[data-termo]').dataset.termo).split(/\\s+/).filter(function (p) { return p.length > 1; });
  if (!palavras.length) return; var andar = document.createTreeWalker(document.querySelector('.trabalho'), NodeFilter.SHOW_TEXT), nos = [];
  while (andar.nextNode()) if (andar.currentNode.parentNode.closest('.achavel') && !andar.currentNode.parentNode.closest('button, .btn')) nos.push(andar.currentNode);
  nos.forEach(function (no) {
    var t = no.data, s = simples(t); if (s.length !== t.length) return; var onde = [];
    palavras.forEach(function (p) { for (var i = s.indexOf(p); i >= 0; i = s.indexOf(p, i + p.length)) onde.push([i, i + p.length]); });
    onde.sort(function (a, b) { return b[0] - a[0]; }); var limite = Infinity;
    onde.forEach(function (o) { if (o[1] > limite) return; limite = o[0]; var resto = no.splitText(o[0]); resto.splitText(o[1] - o[0]); var m = document.createElement('mark'); resto.parentNode.replaceChild(m, resto); m.appendChild(resto); });
  });
})();
"""

# A porta: hora que anda, mostrar a senha, força da senha e o código para copiar.
SCRIPT_ENTRAR = """
(function () {
  var el = function (i) { return document.getElementById(i); }, hora = document.querySelector('.hora-grande time'), dia = document.querySelector('.dia-inteiro');
  function andar() { var a = new Date(); hora.textContent = ('0' + a.getHours()).slice(-2) + ':' + ('0' + a.getMinutes()).slice(-2); dia.style.setProperty('--agora', (a.getHours() * 60 + a.getMinutes()) / 14.4 + '%'); }
  setInterval(andar, 5000);
  document.querySelectorAll('.ver').forEach(function (b) { b.addEventListener('click', function () { var c = b.previousElementSibling, mostrar = c.type === 'password'; c.type = mostrar ? 'text' : 'password'; b.setAttribute('aria-pressed', String(mostrar)); b.setAttribute('aria-label', mostrar ? 'Esconder a senha' : 'Mostrar a senha'); c.focus(); }); });
  document.querySelectorAll('.maiusculas').forEach(function (p) { var c = p.parentNode.querySelector('input'); ['keydown', 'keyup'].forEach(function (n) { c.addEventListener(n, function (ev) { if (ev.getModifierState) p.hidden = !ev.getModifierState('CapsLock'); }); }); c.addEventListener('blur', function () { p.hidden = true; }); });
  document.querySelectorAll('[data-forca]').forEach(function (q) { el(q.dataset.forca).addEventListener('input', function () {
    var s = this.value, n = s.length < 8 ? 0 : Math.min(3, 1 + (s.length >= 12) + (/[a-z]/i.test(s) && /[^a-z]/i.test(s) && s.length >= 10)); q.dataset.nivel = s ? n : ''; q.querySelector('b').style.width = (s ? [12, 40, 72, 100][n] : 0) + '%'; q.querySelector('span').textContent = !s ? 'Use 8 caracteres ou mais' : ['Curta demais', 'Serve, mas pode ser maior', 'Boa', 'Forte'][n];
  }); });
  if (el('copiar-codigo')) el('copiar-codigo').addEventListener('click', function () { var b = this; function mao() { getSelection().selectAllChildren(el('codigo')); b.textContent = 'Aperte Ctrl+C para copiar'; } if (!navigator.clipboard) return mao(); navigator.clipboard.writeText(el('codigo').textContent).then(function () { b.textContent = 'Copiado'; }, mao); });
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
  el('feriados').addEventListener('change', function () { salvar({ feriados: this.checked ? 'sim' : 'nao' }, 'r-prazo'); });
  el('feriados-proprios').addEventListener('change', function () { salvar({ feriados_proprios: this.value }, 'r-prazo'); });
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
