"""Liga a tela ao programa do Windows: janela, ícone ao lado do relógio, instalação, atualização e ajustes."""

import asyncio
import base64
import ipaddress
import json
import os
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import traceback
import urllib.request
from contextlib import closing
from datetime import date
from http.cookies import CookieError, SimpleCookie
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit

import anyio.to_thread
from fastapi import APIRouter, Body, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response, StreamingResponse

from .. import __version__, banco, contas, copias, estoque, feriados, maquinas, pedidos, prazos, problemas, remoto, tarefas
from . import atualizar, config, instalar, janelas
from .bandeja import Bandeja
from .fonte import WOFF2

IDENTIDADE = "sistema-de-chamados"
LOCAIS = ("127.0.0.1", "localhost")
ESPERA_ABRIR = 90   # segundos para a janela aparecer
ESPERA_FECHAR = 8   # segundos sem janela até valer como fechada (trocar de página leva menos que isso)
ESPERA_AVISO = 1    # segundos sem janela até avisar que o programa continua aberto
ENTRE_TAREFAS = 20  # segundos entre uma olhada nos pedidos e no inventário e outra
ENTRE_RECADOS = 2   # segundos entre uma olhada e outra no que o técnico pediu pelo Inventário: ele está esperando a resposta
ENTRE_BUSCAS = 6 * 3600  # segundos entre uma procura de versão nova e outra


PUBLICOS = {"/entrar", "/recuperar", "/redefinir", "/criar-conta", "/programa/identidade", "/programa/fonte.woff2", "/programa/vivo"}
# Pedidos dos programas deste computador, que não têm conta: o inventário manda as máquinas, e quem instala por cima fecha o programa aberto.
SEM_CONTA_AQUI = {("PUT", "/maquinas"), ("POST", "/programa/sair")}
SO_ADMIN = {"/programa/" + a for a in ("inicio", "instalar", "so-abrir", "copiar", "abrir-pasta", "trazer-banco", "rede", "sair")}


def _nomes_daqui():
    nome = socket.gethostname().lower()
    return {*LOCAIS, nome, socket.getfqdn().lower()}


def _e_ip(texto):
    try:
        ipaddress.ip_address(texto)
        return True
    except ValueError:
        return False


class Porteiro:
    """Confere de onde veio cada pedido e quem está pedindo, antes de qualquer tela ou rota.

    De fora deste computador, só com o acesso pela rede ligado, e nunca aos comandos do programa.
    O nome no endereço também é conferido: um site malicioso não consegue se passar por este sistema.
    """

    def __init__(self, app, conexao):
        self.app, self.conexao = app, conexao

    def _quem(self, scope, cabecalhos):
        con = scope["app"].dependency_overrides.get(self.conexao, self.conexao)()
        cookie = SimpleCookie()
        try:
            cookie.load(cabecalhos.get("cookie", ""))
        except CookieError:
            pass
        if contas.COOKIE in cookie:
            conta = contas.da_sessao(con, cookie[contas.COOKIE].value)
            if conta:
                return conta
        tipo, _, valor = cabecalhos.get("authorization", "").partition(" ")
        if tipo.lower() == "basic":  # para programas que usam a API
            try:
                usuario, _, senha = base64.b64decode(valor).decode().partition(":")
                return contas.conferir_acesso(con, usuario, senha, scope["client"][0] if scope.get("client") else "")
            except ValueError:
                pass
        return None

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        cabecalhos = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        caminho, metodo = scope["path"], scope["method"]
        destino, origem = cabecalhos.get("host", ""), cabecalhos.get("origin")
        nome = destino.rsplit(":", 1)[0].lower()
        local = (scope.get("client") or ("127.0.0.1",))[0] in ("127.0.0.1", "::1", "testclient")

        async def recusar(motivo, codigo=403):
            await JSONResponse({"detail": motivo}, codigo)(scope, receive, send)
        if local:
            conhecido = nome in _nomes_daqui()
        else:
            conhecido = config.carregar()["rede"] == "sim" and (nome in _nomes_daqui() or _e_ip(nome))
        if not conhecido or (origem is not None and urlsplit(origem).netloc.lower() != destino.lower() and metodo not in ("GET", "HEAD")):
            return await recusar("Este sistema só atende o próprio computador")
        if not local and scope.get("scheme") != "https":  # senha e cookie nunca passam abertos pela rede
            if metodo == "GET" and programa.porta_segura:
                consulta = "?" + scope["query_string"].decode("latin-1") if scope["query_string"] else ""
                return await RedirectResponse(f"https://{nome}:{programa.porta_segura}{quote(caminho)}{consulta}", 307)(scope, receive, send)
            return await recusar(f"Use o endereço seguro: https://{nome}:{programa.porta_segura}/" if programa.porta_segura else "O acesso seguro pela rede não está funcionando neste computador")
        if not local and caminho.startswith("/programa/") and caminho not in PUBLICOS:
            return await recusar("Isso só pode ser feito no computador onde o sistema está")

        instalando = local and programa.perguntar_instalar and (caminho == "/" or caminho in ("/programa/instalar", "/programa/so-abrir"))
        conta = await anyio.to_thread.run_sync(self._quem, scope, cabecalhos)
        contas.pedido.set({"conta": conta, "local": local})
        if not conta and not (instalando or caminho in PUBLICOS or (local and (metodo, caminho) in SEM_CONTA_AQUI)):
            if metodo == "GET" and "text/html" in cabecalhos.get("accept", ""):
                pedido = caminho + ("?" + scope["query_string"].decode("latin-1") if scope["query_string"] else "")
                return await RedirectResponse("/entrar?" + urlencode({"ir": pedido}) if pedido != "/" else "/entrar", 303)(scope, receive, send)
            return await recusar("Entre com a sua conta", 401)
        if conta and conta["papel"] != contas.ADMIN and caminho in SO_ADMIN:
            return await recusar("Só o administrador pode fazer isso")

        async def enviar(mensagem):
            if mensagem["type"] == "http.response.start" and metodo != "GET" and mensagem["status"] < 400 and not caminho.startswith("/programa/"):
                programa.mudancas += 1  # as telas dos outros técnicos se atualizam
            await send(mensagem)
        await self.app(scope, receive, enviar)


class Programa:
    """Estado do programa aberto. Existe também quando o sistema roda pelo código, mas aí só os ajustes funcionam."""

    def __init__(self):
        self.endereco = "http://127.0.0.1:8000/"
        self.perguntar_instalar = False
        self.veio_de = ""
        self.estado = {"fase": "parado", "pct": 0, "mensagem": ""}
        self.trava = threading.Lock()
        self.janelas = 0
        self.avisar_ao_fechar = False  # ligado quando a janela abre, para avisar uma vez a cada vez que ela fecha
        self.porta_segura, self.erro_rede = 0, ""  # acesso dos outros técnicos, com HTTPS
        self.esquecer = False  # a janela abriu: quando fechar, acaba a sessão de quem não pediu para continuar
        self.mudancas = 0  # a janela aberta se atualiza quando este número anda
        self.erro_copia = ""
        self.ocupado_com_tarefas = threading.Lock()
        self.ocupado_com_recados = threading.Lock()
        self.sem_janela_desde = time.monotonic()
        self.fim = threading.Event()
        self.bandeja = Bandeja(config.NOME, "SistemaDeChamadosRelogio", self.abrir_janela, self.fim.set)

    # ---------- janela e relógio ----------

    def esperar_janela(self):
        self.sem_janela_desde = time.monotonic() + ESPERA_ABRIR - ESPERA_FECHAR

    def abrir_janela(self):
        self.esperar_janela()
        janelas.mostrar_ou_abrir(self.endereco)

    def janela_abriu(self):
        with self.trava:
            self.janelas += 1
            self.avisar_ao_fechar = self.esquecer = True

    def janela_fechou(self):
        with self.trava:
            self.janelas -= 1
            self.sem_janela_desde = time.monotonic()

    def sem_janela(self):
        return not self.janelas and time.monotonic() - self.sem_janela_desde > ESPERA_FECHAR

    def fica_no_relogio(self):
        return config.carregar()["relogio"] == "sim" and not self.perguntar_instalar

    def cuidar(self):
        """Segura o programa aberto: até a janela fechar, ou até 'Sair' se ele fica ao lado do relógio."""
        if self.fica_no_relogio():
            self.bandeja.mostrar()
        proxima_busca, proxima_tarefa, proximo_recado = time.monotonic() + 60, time.monotonic() + 3, time.monotonic() + 3
        while not self.fim.wait(1):
            if time.monotonic() > proxima_tarefa and not self.perguntar_instalar:
                proxima_tarefa = time.monotonic() + ENTRE_TAREFAS
                threading.Thread(target=self.fazer_tarefas, daemon=True).start()
            if time.monotonic() > proximo_recado and not self.perguntar_instalar:
                proximo_recado = time.monotonic() + ENTRE_RECADOS
                threading.Thread(target=self.fazer_recados, daemon=True).start()
            if self.estado["fase"] in ("baixando", "pronto"):
                continue
            self._avisar_que_continua()
            if not self.sem_janela():
                continue
            if self.esquecer:
                self.esquecer = False
                with closing(banco.conectar()) as con:
                    contas.esquecer_daqui(con)
            if not self.bandeja.visivel:
                break
            if time.monotonic() > proxima_busca:
                proxima_busca = time.monotonic() + ENTRE_BUSCAS
                self._atualizar_sozinho()
        self.bandeja.esconder()
        janelas.fechar_anteriores()
        time.sleep(0.5)  # dá tempo de o ícone sumir

    def _avisar_que_continua(self):
        """Toda vez que a pessoa fecha a janela. Trocar de tela também derruba a conexão, mas aí a janela continua lá."""
        if (self.avisar_ao_fechar and self.bandeja.visivel and not self.janelas
                and time.monotonic() - self.sem_janela_desde > ESPERA_AVISO and not janelas.abertas()):
            self.avisar_ao_fechar = False
            self.bandeja.avisar("O Sistema de Chamados ainda está aberto",
                                "Ele continua aberto, minimizado aqui ao lado do relógio.\n"
                                "Clique no ícone para abrir. Para sair de vez: botão direito no ícone > Sair.")

    # ---------- o que acontece sozinho ----------

    def fazer_tarefas(self):
        """Recebe os pedidos da equipe, avisa o que é novo e faz a cópia do dia."""
        if not self.ocupado_com_tarefas.acquire(blocking=False):
            return  # a rede está lenta e a vez anterior ainda não terminou
        try:
            with closing(banco.conectar()) as con:
                avisos, tem_chamados = self._novidades_da_equipe(con), bool(banco.listar(con))
            try:
                if tem_chamados:
                    copias.diaria(os.environ.get("CHAMADOS_DB", banco.CAMINHO_PADRAO))
                self.erro_copia = ""
            except (OSError, RuntimeError, sqlite3.Error) as erro:
                self.erro_copia = str(erro) or "a pasta não está acessível"
        except Exception:  # uma falha aqui não pode derrubar o programa
            (config.pasta_dados() / "erro.log").write_text(traceback.format_exc(), encoding="utf-8")
            avisos = []
        finally:
            self.ocupado_com_tarefas.release()
        if config.carregar()["avisar"] == "sim":
            for titulo, texto in avisos[:3]:
                self.bandeja.avisar(titulo, texto)
                self.fim.wait(7)  # o Windows mostra um aviso por vez
            if len(avisos) > 3:
                self.bandeja.avisar(f"E mais {len(avisos) - 3} avisos", "Abra o Sistema de Chamados para ver tudo.")

    def fazer_recados(self):
        """Fecha, edita e reabre o que os técnicos pediram pelo Inventário, e já devolve a lista nova."""
        if not self.ocupado_com_recados.acquire(blocking=False):
            return
        try:
            with closing(banco.conectar()) as con:
                avisos = remoto.receber(con, depois=lambda: (pedidos.responder(con), remoto.publicar(con)))
            if avisos:
                self.mudancas += 1
        except Exception:  # uma falha aqui não pode derrubar o programa
            (config.pasta_dados() / "erro.log").write_text(traceback.format_exc(), encoding="utf-8")
            avisos = []
        finally:
            self.ocupado_com_recados.release()
        if config.carregar()["avisar"] == "sim":
            for titulo, texto in avisos[:2]:
                self.bandeja.avisar(titulo, texto)

    def _novidades_da_equipe(self, con):
        limite = int(config.carregar()["dias_sem_contato"])
        mudou = maquinas.sincronizar(con)
        avisos = [("Pedido de ajuda urgente" if c["prioridade"] == "alta" else "Novo pedido de ajuda", f"{c['solicitante']}: {c['titulo']}")
                  for c in pedidos.receber(con, limite)]
        avisos += [("Tarefa de hoje", c["titulo"]) for c in tarefas.abrir_as_de_hoje(con)]
        avisos += pedidos.avaliacoes(con)
        pedidos.responder(con)
        remoto.publicar(con)
        remoto.limpar()
        pedidos.contar_por_maquina(con)
        estoque.atualizar()
        fila = problemas.na_fila(banco.listar_maquinas(con), limite)
        agora = {f"{m['identidade']}|{p['codigo']}": (m, p) for m, novos in fila for p in novos}
        arquivo = config.pasta_dados() / "avisados.json"
        salvo = config.ler_json(arquivo)
        antes, prazos_antes = salvo.get("fila"), salvo.get("prazos")
        vencendo = self._prazos(con)
        if antes is None or set(antes) != set(agora) or prazos_antes != vencendo["marcas"]:
            config.gravar_json(arquivo, {"fila": sorted(agora), "prazos": vencendo["marcas"]})
            mudou = True
        if prazos_antes is not None:  # na primeira vez, todo chamado antigo seria aviso
            avisos += [texto for marca, texto in vencendo["avisos"].items() if marca not in prazos_antes]
        if antes is not None:  # na primeira vez, a fila inteira seria novidade
            novos = [agora[k] for k in agora if k not in antes]
            nomes = {m["identidade"]: m["nome"] or m["modelo"] for m, _ in novos}
            if len(nomes) == 1:
                avisos.append((f"Problema em {next(iter(nomes.values()))}"[:63], "; ".join(p["texto"].split(". ")[0] for _, p in novos)))
            elif nomes:
                avisos.append((f"{len(nomes)} máquinas com problema novo", ", ".join(nomes.values())))
        if avisos or mudou:
            self.mudancas += 1
        return avisos

    @staticmethod
    def _prazos(con):
        """O que está perto de vencer ou já venceu. A marca leva a hora do vencimento: mudou o prazo, avisa de novo."""
        ajustes, avisos = config.carregar(), {}
        for c in banco.listar(con):
            como = prazos.situacao(c, ajustes) if c["status"] != "fechado" else ""
            if como in ("perto", "atrasado"):
                fim = prazos.vence(c, ajustes)
                titulo = "Chamado atrasado" if como == "atrasado" else f"Chamado vence às {fim:%H:%M}"
                avisos[f"{c['id']}|{como}|{fim:%Y-%m-%dT%H:%M}"] = (titulo, f"{c['titulo']}\nChamado {c['id']}, {c['solicitante']}")
            pausa = prazos.pausa(c)
            if pausa and pausa["previsao"] and pausa["previsao"] <= date.today().isoformat():
                avisos[f"{c['id']}|previsao|{pausa['previsao']}"] = ("Chegou o dia previsto", f"{pausa['motivo']}\nChamado {c['id']}: {c['titulo']}")
        for p in estoque.baixo():
            avisos[f"peca|{p['id']}|baixo"] = ("Estoque baixo", f"{p['nome']}: {p['quantidade']} no estoque, o mínimo é {p['minimo']}")
        for compra in maquinas.compras():
            if compra.tipo == "licenca":
                avisos[f"compra|{compra.codigo}"] = ("Licença precisa de atenção", compra.texto)
        return {"marcas": sorted(avisos), "avisos": avisos}

    def copiar_agora(self, dados):
        if "pasta" in dados:
            copias.escolher(dados["pasta"])
        copias.copiar(os.environ.get("CHAMADOS_DB", banco.CAMINHO_PADRAO))
        self.erro_copia = ""
        return {"pasta": str(copias.pasta())}

    # ---------- atualização ----------

    def _atualizar_sozinho(self):
        """Com a janela fechada, troca de versão sem incomodar. Sem internet, tenta de novo mais tarde."""
        if config.carregar()["atualizar_sozinho"] == "sim" and instalar.esta_instalado():
            self.atualizar({})

    def versao(self, _dados):
        info = atualizar.procurar()
        return {"versao": info["versao"], "nova": info["nova"]}

    def atualizar(self, _dados):
        with self.trava:
            if self.estado["fase"] in ("baixando", "pronto"):
                return self.estado
            self.estado = {"fase": "baixando", "pct": 0, "mensagem": ""}
        reabrir_com = [] if self.janelas else [instalar.SEGUNDO_PLANO]  # a janela se fecha sozinha antes do fim
        threading.Thread(target=self._instalar_versao, args=(reabrir_com,), daemon=True).start()
        return self.estado

    def _instalar_versao(self, reabrir_com):
        try:
            nova = atualizar.instalar(lambda pct: self.estado.update(pct=pct))
        except Exception as erro:  # qualquer falha precisa aparecer na tela
            self.estado = {"fase": "erro", "pct": 0, "mensagem": str(erro)}
            return
        if nova is None:
            self.estado = {"fase": "em-dia", "pct": 100, "mensagem": ""}
            return
        self.estado = {"fase": "pronto", "pct": 100, "mensagem": nova}
        time.sleep(2.5)  # dá tempo de a página mostrar o aviso
        self.bandeja.esconder()
        time.sleep(0.5)
        atualizar.reabrir(argumentos=reabrir_com)
        os._exit(0)

    def progresso(self, _dados):
        return self.estado

    # ---------- ajustes e instalação ----------

    def mudar_config(self, dados):
        podem = ("cor", "modo")
        if contas.atual()["papel"] == contas.ADMIN:
            podem += ("relogio", "atualizar_sozinho", "dias_sem_contato", "avisar", "prazo_alta", "prazo_media", "prazo_baixa", "expediente", "expediente_inicio", "expediente_fim", "categorias", "feriados", "feriados_proprios")
        aceitos = {k: str(v)[:3000] for k, v in dados.items() if k in podem}
        if "feriados_proprios" in aceitos:
            feriados.conferir(aceitos["feriados_proprios"])
        novo = config.salvar(**aceitos)
        if "relogio" in aceitos and instalar.no_exe():
            self.bandeja.mostrar() if self.fica_no_relogio() else self.bandeja.esconder()
        return novo

    def mudar_rede(self, dados):
        """O programa precisa abrir de novo para passar a escutar (ou parar de escutar) a rede."""
        config.salvar(rede="sim" if dados.get("ligar") else "")
        if instalar.no_exe():
            threading.Thread(target=self._abrir_de_novo, daemon=True).start()
        return {"reabre": instalar.no_exe()}

    def _abrir_de_novo(self):
        self.estado = {"fase": "pronto", "pct": 100, "mensagem": __version__}
        com = [] if self.janelas else [instalar.SEGUNDO_PLANO]
        time.sleep(1.5)
        self.bandeja.esconder()
        time.sleep(0.5)
        atualizar.reabrir(veio_de="", argumentos=com)
        os._exit(0)

    def mudar_inicio(self, dados):
        if not instalar.esta_instalado():
            raise RuntimeError("instale o programa primeiro")
        instalar.mudar_inicio(dados.get("quando"))
        return {"ok": True}

    def instalar_programa(self, dados):
        fechar_outro(self.endereco)
        exe = instalar.instalar(bool(dados.get("area")), str(dados.get("inicio", "nao")))
        atualizar.reabrir(exe, self.veio_de)
        threading.Timer(3, self.fim.set).start()
        return {"ok": True}

    def so_abrir(self, _dados):
        self.perguntar_instalar = False
        if self.fica_no_relogio():
            self.bandeja.mostrar()
        return {"ok": True}

    def sair(self, _dados):
        self.fim.set()
        return {"ok": True}

    def abrir_pasta(self, _dados):
        if not hasattr(os, "startfile"):
            raise RuntimeError(f"os dados estão em {config.pasta_dados()}")
        os.startfile(config.pasta_dados())
        return {"ok": True}


programa = Programa()


def criar_rotas(obter_conexao):
    rotas = APIRouter(prefix="/programa", include_in_schema=False)
    acoes = {"config": programa.mudar_config, "inicio": programa.mudar_inicio, "instalar": programa.instalar_programa,
             "so-abrir": programa.so_abrir, "sair": programa.sair, "versao": programa.versao, "atualizar": programa.atualizar,
             "progresso": programa.progresso, "abrir-pasta": programa.abrir_pasta, "copiar": programa.copiar_agora, "rede": programa.mudar_rede}

    @rotas.get("/identidade")
    def identidade():
        return {"programa": IDENTIDADE, "versao": __version__, "aviso": programa.bandeja.ultimo_aviso}

    @rotas.get("/fonte.woff2")
    def fonte():
        return Response(WOFF2, media_type="font/woff2", headers={"Cache-Control": "max-age=31536000, immutable"})

    @rotas.get("/vivo")
    async def vivo():
        """Conexão que fica aberta enquanto a janela existir. Quando ela cai, a janela fechou."""
        aqui = contas.e_local()  # a tela de outro computador não conta como janela deste

        async def acompanhar():
            if aqui:
                programa.janela_abriu()
            visto = programa.mudancas
            try:
                while not programa.fim.is_set():
                    yield ": aberto\n\n" if visto == programa.mudancas else "event: mudou\ndata: 1\n\n"
                    visto = programa.mudancas
                    await asyncio.sleep(1.5)
            finally:
                if aqui:
                    programa.janela_fechou()
        return StreamingResponse(acompanhar(), media_type="text/event-stream", headers={"Cache-Control": "no-store"})

    @rotas.post("/trazer-banco")
    async def trazer_banco(pedido: Request, con=Depends(obter_conexao)):
        """Traz os chamados de um chamados.db de outra pasta, enquanto este ainda não tem nenhum."""
        if banco.listar(con):
            raise HTTPException(409, "já existem chamados aqui")
        arquivo = Path(tempfile.mkdtemp(prefix="chamados-")) / "chamados.db"
        try:
            arquivo.write_bytes(await pedido.body())
            guardadas = contas.guardar(con)
            try:
                banco.copiar(arquivo, con)
            finally:
                contas.devolver(con, guardadas)
        except ValueError as erro:
            raise HTTPException(400, str(erro)) from erro
        finally:
            arquivo.unlink(missing_ok=True)
            arquivo.parent.rmdir()
        maquinas.sincronizar(con, de_novo=True)
        return {"chamados": len(banco.listar(con))}

    @rotas.post("/{acao}")
    def executar(acao: str, dados: dict = Body(default={})):
        if acao not in acoes:
            raise HTTPException(404, "ação desconhecida")
        try:
            return acoes[acao](dados)
        except Exception as erro:
            raise HTTPException(500, str(erro)) from erro

    return rotas


# ---------- um programa só ----------

def _chamar(endereco, caminho, dados=None):
    pedido = urllib.request.Request(endereco + "programa/" + caminho, json.dumps(dados).encode() if dados is not None else None,
                                    {"Content-Type": "application/json"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(pedido, timeout=3) as resposta:
        return json.load(resposta)


def e_o_programa(endereco):
    try:
        return _chamar(endereco, "identidade").get("programa") == IDENTIDADE
    except (OSError, ValueError, AttributeError):
        return False


def ja_aberto(portas):
    return next((e for e in (f"http://127.0.0.1:{p}/" for p in portas) if e_o_programa(e)), "")


def fechar_outro(meu, portas=range(8000, 8010)):
    """Antes de instalar por cima ou remover, fecha o programa que estiver aberto."""
    for porta in portas:
        endereco = f"http://127.0.0.1:{porta}/"
        if endereco != meu and e_o_programa(endereco):
            _chamar(endereco, "sair", {})
            for _ in range(20):
                time.sleep(0.5)
                if not e_o_programa(endereco):
                    break
            time.sleep(2)  # o arquivo do programa ainda demora um pouco para ser solto
