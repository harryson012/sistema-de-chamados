"""Envio de e-mail pelo endereço que o administrador configurou. Hoje serve para o código de trocar a senha.

A configuração fica só neste computador, e a senha é protegida pelo Windows para este usuário: copiada para outro
computador, ela não abre. Se o outro programa deste computador já tem um e-mail configurado, ele vale para os dois.
"""

import base64
import html
import re
import smtplib
import socket
import ssl
import sys
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

from .programa import config


def do_outro_programa():
    """A pasta do Inventário de Máquinas deste computador."""
    from .maquinas import caminho_do_inventario  # aqui dentro porque as máquinas usam o banco, e o banco usa as contas
    return caminho_do_inventario().parent

ARQUIVO = "correio.json"
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@(?:[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?\.)+[A-Za-z]{2,24}")
SERVICOS = {"gmail": ("Gmail", "smtp.gmail.com", 587, "starttls"), "microsoft": ("Microsoft 365", "smtp.office365.com", 587, "starttls"), "outro": ("Outro", "", 587, "starttls")}
SEGURANCAS = {"starttls": "STARTTLS, porta 587", "ssl": "SSL, porta 465", "nenhuma": "Sem criptografia, só para servidor interno"}
ESPERA = 20  # segundos


def endereco(texto):
    """O e-mail em minúsculas, ou ValueError."""
    texto = str(texto or "").strip().lower()
    if len(texto) > 120 or not EMAIL.fullmatch(texto):
        raise ValueError("esse e-mail não parece certo")
    return texto


# ---------- a senha do e-mail, guardada pelo Windows ----------

def _windows(funcao, dados):
    import ctypes
    from ctypes import wintypes

    class Bloco(ctypes.Structure):
        _fields_ = [("tamanho", wintypes.DWORD), ("dados", ctypes.POINTER(ctypes.c_char))]
    entrada, saida = Bloco(len(dados), ctypes.cast(ctypes.create_string_buffer(dados, len(dados)), ctypes.POINTER(ctypes.c_char))), Bloco()
    if not getattr(ctypes.WinDLL("crypt32"), funcao)(ctypes.byref(entrada), None, None, None, None, 1, ctypes.byref(saida)):  # 1: sem perguntar nada na tela
        raise OSError("o Windows não abriu a senha do e-mail")
    try:
        return ctypes.string_at(saida.dados, saida.tamanho)
    finally:
        livre = ctypes.WinDLL("kernel32").LocalFree
        livre.argtypes = [ctypes.c_void_p]
        livre(saida.dados)


def _guardar(senha):
    if sys.platform == "win32":
        return "windows:" + base64.b64encode(_windows("CryptProtectData", senha.encode())).decode()
    return "simples:" + base64.b64encode(senha.encode()).decode()


def _abrir(guardada):
    tipo, _, valor = str(guardada).partition(":")
    dados = base64.b64decode(valor)
    return (_windows("CryptUnprotectData", dados) if tipo == "windows" else dados).decode()


# ---------- configuração ----------

def _valida(c):
    return isinstance(c.get("servidor"), str) and c["servidor"] and isinstance(c.get("porta"), int) and c.get("seguranca") in SEGURANCAS and EMAIL.fullmatch(str(c.get("de")))


def ler():
    """A configuração com a senha aberta, ou None."""
    for pasta in (config.pasta_dados(), do_outro_programa()):
        c = config.ler_json(pasta / ARQUIVO)
        if _valida(c):
            try:
                return {**{k: c[k] for k in ("servidor", "porta", "seguranca", "de")}, "servico": c.get("servico") if c.get("servico") in SERVICOS else "outro", "usuario": str(c.get("usuario") or ""),
                        "senha": _abrir(c["senha"]) if c.get("senha") else "", "emprestada": pasta != config.pasta_dados()}
            except (OSError, ValueError):
                continue  # veio de outro computador ou de outro usuário do Windows
    return None


def configurado():
    return ler() is not None


def montar(dados):
    """Confere o que a pessoa escreveu. Senha vazia mantém a que já estava."""
    servico = dados.get("servico") if dados.get("servico") in SERVICOS else "outro"
    de, antes = endereco(dados.get("de")), ler() or {}
    _, servidor, porta, seguranca = SERVICOS[servico]
    usuario = de
    if servico == "outro":
        servidor, seguranca = str(dados.get("servidor") or "").strip().lower(), dados.get("seguranca")
        usuario = str(dados.get("usuario") or "").strip()[:120]
        if not re.fullmatch(r"[a-z0-9]([a-z0-9.\-]{0,250}[a-z0-9])?", servidor):
            raise ValueError("escreva o servidor, como smtp.suaempresa.com.br")
        if seguranca not in SEGURANCAS:
            raise ValueError("escolha a segurança")
        try:
            porta = int(dados.get("porta") or 0)
        except (TypeError, ValueError):
            porta = 0
        if not 1 <= porta <= 65535:
            raise ValueError("a porta precisa ser um número, como 587")
    senha = str(dados.get("senha") or "")
    if servico == "gmail":
        senha = senha.replace(" ", "")  # o Google mostra a senha de app em quatro grupos
    if not senha and antes.get("servidor") == servidor and antes.get("usuario") == usuario:
        senha = antes["senha"]
    if servico != "outro" and not senha:
        raise ValueError("escreva a senha de app" if servico == "gmail" else "escreva a senha do e-mail")
    return {"servico": servico, "de": de, "servidor": servidor, "porta": porta, "seguranca": seguranca, "usuario": usuario, "senha": senha}


def salvar(c):
    config.gravar_json(config.pasta_dados() / ARQUIVO, dict(c, senha=_guardar(c["senha"]) if c["senha"] else ""))


def apagar():
    (config.pasta_dados() / ARQUIVO).unlink(missing_ok=True)


# ---------- envio ----------

def mandar(para, assunto, texto, pagina="", c=None):
    """Envia, ou RuntimeError com o motivo em português."""
    c = c or ler()
    if not c:
        raise RuntimeError("o e-mail ainda não foi configurado")
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = formataddr((config.NOME, c["de"])), endereco(para), " ".join(assunto.split())
    m.set_content(texto)
    if pagina:
        m.add_alternative(pagina, subtype="html")
    try:
        if c["seguranca"] == "ssl":
            servidor = smtplib.SMTP_SSL(c["servidor"], c["porta"], timeout=ESPERA, context=ssl.create_default_context())
        else:
            servidor = smtplib.SMTP(c["servidor"], c["porta"], timeout=ESPERA)
        with servidor:
            if c["seguranca"] == "starttls":
                servidor.starttls(context=ssl.create_default_context())
            if c["usuario"] and c["senha"]:
                servidor.login(c["usuario"], c["senha"])
            servidor.send_message(m)
    except smtplib.SMTPAuthenticationError as erro:
        ajuda = {"smtp.gmail.com": ". No Gmail, use uma senha de app, e não a senha da conta", "smtp.office365.com": ". No Microsoft 365, o administrador precisa permitir SMTP autenticado nessa caixa"}
        raise RuntimeError("o servidor recusou o usuário ou a senha" + ajuda.get(c["servidor"], "")) from erro
    except smtplib.SMTPRecipientsRefused as erro:
        raise RuntimeError(f"o servidor não aceitou o destinatário {para}") from erro
    except smtplib.SMTPNotSupportedError as erro:
        raise RuntimeError("esse servidor não aceita login com essa segurança. Confira a porta") from erro
    except ssl.SSLError as erro:
        raise RuntimeError("a conexão segura falhou. Confira a porta e a segurança") from erro
    except (socket.gaierror, TimeoutError, ConnectionError) as erro:
        raise RuntimeError(f"não deu para falar com {c['servidor']}. Confira o endereço, a porta e a internet") from erro
    except (smtplib.SMTPException, OSError) as erro:
        raise RuntimeError("o servidor de e-mail recusou o envio") from erro


def _pagina(titulo, corpo):
    return (f"<div style='font-family:Segoe UI,Arial,sans-serif;font-size:16px;line-height:1.5;color:#17212b;max-width:480px'><h1 style='font-size:22px;margin:0 0 12px'>{html.escape(titulo)}</h1>{corpo}"
            f"<p style='margin:24px 0 0;font-size:13px;color:#5b6773'>{html.escape(config.NOME)}</p></div>")


def mandar_codigo(para, nome, codigo, minutos):
    primeiro = nome.split(" ")[0]
    texto = f"Olá, {primeiro}.\n\nSeu código para trocar a senha é {codigo}. Ele vale por {minutos} minutos.\n\nSe não foi você que pediu, ignore este e-mail: a sua senha continua a mesma.\n"
    corpo = (f"<p>Olá, {html.escape(primeiro)}. Use este código para trocar a sua senha:</p><p style='margin:16px 0;font-size:34px;font-weight:700;letter-spacing:8px'>{codigo}</p>"
             f"<p>Ele vale por {minutos} minutos. Se não foi você que pediu, ignore este e-mail: a sua senha continua a mesma.</p>")
    mandar(para, f"{codigo} é o seu código para trocar a senha", texto, _pagina("Trocar a senha", corpo))


def mandar_teste(para, c):
    mandar(para, "O envio de e-mail está funcionando", "Este é um teste. A partir de agora, os códigos para trocar a senha saem por este e-mail.\n",
           _pagina("O envio está funcionando", "<p>Este é um teste. A partir de agora, os códigos para trocar a senha saem por este e-mail.</p>"), c)
