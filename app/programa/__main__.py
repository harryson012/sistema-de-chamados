"""O programa do Windows: um só aberto por vez, na porta 8000, com janela própria e ícone ao lado do relógio."""

import os
import socket
import sys
import threading
import time
import traceback
from pathlib import Path

from .. import banco, contas
from . import atualizar, config, instalar, janelas

PORTAS_REDE = range(8443, 8450)  # para os outros técnicos, com criptografia
PORTAS = range(8000, 8010)  # o inventário procura na primeira; as outras são para quando ela está ocupada
TESTE = "CHAMADOS_TESTE"    # o teste automático recebe o endereço neste arquivo, sem abrir janela


def preparar_banco():
    """O banco fica na pasta de dados. Até a versão 1.2.0 ele ficava ao lado do .exe: na primeira vez, é copiado."""
    if os.environ.get("CHAMADOS_DB"):
        return
    destino = config.pasta_dados() / "chamados.db"
    os.environ["CHAMADOS_DB"] = str(destino)
    antigo = Path(sys.executable).parent / "chamados.db"
    if instalar.no_exe() and antigo.is_file() and not destino.exists():
        con = banco.conectar()
        try:
            banco.copiar(antigo, con)
        except ValueError:
            pass  # não era um banco nosso: começa vazio
        finally:
            con.close()


def _reservar(porta):
    """Com a rede ligada, a porta comum também escuta fora, mas só para mandar quem chega para a segura."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE if sys.platform == "win32" else socket.SO_REUSEADDR, 1)
    try:
        s.bind(("0.0.0.0" if config.carregar()["rede"] == "sim" else "127.0.0.1", porta))
        s.listen(128)
        return s
    except OSError:
        s.close()
        return None


def reservar_porta(esperar):
    """Quem acabou de atualizar ou instalar espera a versão anterior soltar a porta."""
    fim = time.monotonic() + (20 if esperar else 0)
    while True:
        tomada = _reservar(PORTAS[0])
        if tomada or time.monotonic() >= fim:
            break
        time.sleep(0.5)
    tomada = tomada or next((s for s in map(_reservar, PORTAS[1:]) if s), None)
    if not tomada:
        raise RuntimeError("as portas de 8000 a 8009 estão ocupadas por outros programas")
    return tomada


def abrir_para_a_rede(app, programa):
    """Um segundo servidor, só com HTTPS. Se não der, o programa continua neste computador e Ajustes mostra o motivo."""
    import uvicorn
    from . import seguro
    try:
        certificado, chave = seguro.preparar()
        tomada = next((s for s in map(_reservar, PORTAS_REDE) if s), None)
        if not tomada:
            raise RuntimeError("as portas de 8443 a 8449 estão ocupadas por outros programas")
        servidor = uvicorn.Server(uvicorn.Config(app, log_config=None, lifespan="off", ssl_certfile=certificado, ssl_keyfile=chave))
    except Exception as erro:  # qualquer falha precisa aparecer na tela
        programa.erro_rede = str(erro)
        return
    programa.porta_segura = tomada.getsockname()[1]
    threading.Thread(target=servidor.run, kwargs={"sockets": [tomada]}, daemon=True).start()


def abrir_programa(fundo=False):
    from .servidor import ja_aberto, programa
    atualizar.limpar_antigo()
    veio_de = os.environ.pop(atualizar.VARIAVEL, None)  # existe (mesmo vazio) quando foi o próprio programa que abriu este
    perguntar = instalar.no_exe() and not instalar.esta_instalado()
    if veio_de is not None:
        janelas.fechar_anteriores()
    elif not perguntar:
        aberto = ja_aberto(PORTAS)
        if aberto:
            return None if fundo else janelas.mostrar_ou_abrir(aberto)
    if instalar.esta_instalado():
        instalar.registrar(sys.executable)  # mantém a versão certa em Aplicativos instalados
    preparar_banco()
    if veio_de is None:  # quem se atualizou ou reabriu sozinho não faz a pessoa entrar de novo
        con = banco.conectar()
        contas.esquecer_daqui(con)
        con.close()

    import uvicorn
    from ..main import app
    tomada = reservar_porta(esperar=veio_de is not None)
    programa.endereco = f"http://127.0.0.1:{tomada.getsockname()[1]}/"
    programa.perguntar_instalar, programa.veio_de = perguntar, veio_de or ""
    servidor = uvicorn.Server(uvicorn.Config(app, log_config=None, lifespan="off"))
    threading.Thread(target=servidor.run, kwargs={"sockets": [tomada]}, daemon=True).start()
    if config.carregar()["rede"] == "sim":
        abrir_para_a_rede(app, programa)

    teste = os.environ.get(TESTE)
    if teste:
        programa.esperar_janela()
        Path(teste).write_text(programa.endereco, encoding="utf-8")
    elif not fundo:
        programa.abrir_janela()
    programa.cuidar()
    return None


def rodar():
    argumentos = sys.argv[1:]
    fundo = instalar.SEGUNDO_PLANO in argumentos
    try:
        if "--desinstalar" in argumentos:
            instalar.desinstalar(perguntar="--sem-perguntar" not in argumentos)
        else:
            abrir_programa(fundo)
    except Exception as erro:  # sem a tela preta, o erro precisa aparecer em algum lugar
        (config.pasta_dados() / "erro.log").write_text(traceback.format_exc(), encoding="utf-8")
        if sys.platform == "win32" and not os.environ.get(TESTE) and not fundo:
            instalar.mensagem(f"O programa não conseguiu continuar.\n\n{erro}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(rodar())
