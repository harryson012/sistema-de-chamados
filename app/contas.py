"""Contas de quem atende: senha protegida com scrypt, sessão por cookie e código de senha enviado por e-mail.

A primeira conta criada é a do administrador, que cadastra os técnicos. Nenhuma senha, código ou
sessão é guardada de forma que dê para ler de volta: só o resultado da conta matemática.
"""

import base64
import hashlib
import hmac
import re
import secrets
import threading
import time
from contextvars import ContextVar
from datetime import datetime, timedelta

from . import correio

ADMIN, TECNICO = "admin", "tecnico"
PAPEIS = {ADMIN: "Administrador", TECNICO: "Técnico"}
MINIMO_SENHA = 8
DIAS_LEMBRADO, HORAS_SESSAO = 30, 12
VALE_MINUTOS, MAXIMO_ERROS = 15, 5  # do código que vai por e-mail
ENTRE_ENVIOS, ENVIOS_POR_HORA = 60, 5  # segundos entre um código e outro, por conta
COOKIE = "chamados_sessao"
OBVIAS = {"12345678", "123456789", "1234567890", "senha123", "password", "qwertyui", "11111111", "00000000", "admin123", "87654321"}

ESQUEMA = """
CREATE TABLE IF NOT EXISTS contas (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    nome          TEXT NOT NULL,
    usuario       TEXT NOT NULL UNIQUE,
    senha         TEXT NOT NULL,
    recuperacao   TEXT NOT NULL DEFAULT '',
    papel         TEXT NOT NULL,
    ativa         INTEGER NOT NULL DEFAULT 1,
    criado_em     TEXT NOT NULL,
    email         TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS codigos (
    conta         INTEGER PRIMARY KEY,
    codigo        TEXT NOT NULL,
    vence_em      TEXT NOT NULL,
    erros         INTEGER NOT NULL DEFAULT 0,
    envios        TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS sessoes (
    codigo        TEXT PRIMARY KEY,
    conta         INTEGER NOT NULL,
    vence_em      TEXT NOT NULL,
    lembrada      INTEGER NOT NULL DEFAULT 0,
    aqui          INTEGER NOT NULL DEFAULT 0
);
"""

# Quem fez o pedido que está sendo atendido agora. O servidor preenche antes de chamar as telas.
pedido = ContextVar("pedido", default={"conta": None, "local": True})


def atual():
    return pedido.get()["conta"] or {"id": 0, "nome": "", "usuario": "", "papel": ""}


def e_local():
    return pedido.get()["local"]


# ---------- senha ----------

def _derivar(senha, sal):
    return hashlib.scrypt(senha.encode("utf-8"), salt=sal, n=2 ** 14, r=8, p=1, dklen=32)


def proteger(senha):
    sal = secrets.token_bytes(16)
    return base64.b64encode(sal).decode() + "$" + base64.b64encode(_derivar(senha, sal)).decode()


_FALSA = proteger(secrets.token_hex(8))  # usuário que não existe gasta o mesmo tempo de um que existe


def confere(senha, protegida):
    try:
        sal, certo = (base64.b64decode(p) for p in protegida.split("$"))
    except ValueError:
        return False
    return hmac.compare_digest(_derivar(str(senha)[:200], sal), certo)


def validar_senha(senha, usuario=""):
    if len(senha) < MINIMO_SENHA:
        raise ValueError(f"a senha precisa ter pelo menos {MINIMO_SENHA} caracteres")
    if len(senha) > 200:
        raise ValueError("a senha é longa demais")
    if senha.lower() in OBVIAS or len(set(senha)) < 3 or (usuario and senha.lower() == usuario):
        raise ValueError("essa senha é fácil de adivinhar. Escolha outra")


# ---------- tentativas ----------

class Tentativas:
    """Depois de cinco erros seguidos, cada novo erro faz esperar mais, até quinze minutos."""

    def __init__(self):
        self.erros, self.trava = {}, threading.Lock()

    def espera(self, *chaves):
        agora = time.monotonic()
        with self.trava:
            return max(0, *(int(self.erros.get(c, (0, 0))[1] - agora + 0.999) for c in chaves))

    def errou(self, *chaves):
        agora = time.monotonic()
        with self.trava:
            if len(self.erros) > 5000:
                self.erros = {c: v for c, v in self.erros.items() if v[1] > agora}
            for c in chaves:
                n = self.erros.get(c, (0, 0))[0] + 1
                self.erros[c] = (n, agora + (min(900, 30 * 2 ** (n - 5)) if n >= 5 else 0))

    def acertou(self, *chaves):
        with self.trava:
            for c in chaves:
                self.erros.pop(c, None)


tentativas = Tentativas()


class Bloqueado(ValueError):
    pass


class MuitosCodigos(ValueError):
    pass


def _barrar(*chaves):
    falta = tentativas.espera(*chaves)
    if falta:
        raise Bloqueado(f"muitas tentativas erradas. Espere {falta} segundos" if falta < 90 else f"muitas tentativas erradas. Espere {falta // 60 + 1} minutos")


# ---------- contas ----------

def _limpa(linha):
    return {k: linha[k] for k in ("id", "nome", "usuario", "papel", "ativa", "criado_em", "email")} if linha else None


def listar(conexao):
    return [_limpa(l) for l in conexao.execute("SELECT * FROM contas ORDER BY ativa DESC, nome COLLATE NOCASE")]


def tem_conta(conexao):
    return conexao.execute("SELECT 1 FROM contas LIMIT 1").fetchone() is not None


def _livre(conexao, menos=0, **campos):
    for campo, valor in campos.items():
        if valor and conexao.execute("SELECT 1 FROM contas WHERE (usuario = ? OR email = ?) AND id <> ?", (valor, valor, menos)).fetchone():
            raise ValueError("já existe uma conta com esse e-mail" if campo == "email" else "já existe uma conta com esse usuário")


def criar(conexao, nome, usuario, senha, papel=TECNICO, email=""):
    nome, usuario = " ".join(str(nome).split())[:80], str(usuario).strip().lower()
    if len(nome) < 2:
        raise ValueError("escreva o nome")
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{1,39}", usuario):
        raise ValueError("o usuário precisa ter de 2 a 40 letras sem acento, números, ponto ou traço")
    if papel not in PAPEIS:
        raise ValueError("escolha administrador ou técnico")
    validar_senha(senha, usuario)
    email = correio.endereco(email) if email else ""
    _livre(conexao, email=email, usuario=usuario)
    cursor = conexao.execute("INSERT INTO contas (nome, usuario, senha, papel, criado_em, email) VALUES (?, ?, ?, ?, ?, ?)",
                             (nome, usuario, proteger(senha), papel, datetime.now().isoformat(timespec="seconds"), email))
    conexao.commit()
    return buscar(conexao, cursor.lastrowid)


def _ativa(conexao, quem):
    """Por usuário ou por e-mail."""
    return conexao.execute("SELECT * FROM contas WHERE (usuario = ? OR email = ?) AND ativa = 1", (quem, quem)).fetchone() if quem else None


def _quem(texto):
    return str(texto or "").strip().lower()[:120]


def buscar(conexao, conta_id):
    return _limpa(conexao.execute("SELECT * FROM contas WHERE id = ?", (conta_id,)).fetchone())


def conferir_acesso(conexao, usuario, senha, origem=""):
    """A conta, ou ValueError sem dizer se o errado foi o usuário ou a senha."""
    usuario = _quem(usuario)
    chaves = (f"u:{usuario}:{origem}", f"o:{origem}") if origem != "127.0.0.1" else (f"u:{usuario}:{origem}",)
    _barrar(*chaves)
    linha = _ativa(conexao, usuario)
    if not confere(senha, linha["senha"] if linha else _FALSA) or not linha:
        tentativas.errou(*chaves)
        raise ValueError("usuário ou senha errados")
    tentativas.acertou(*chaves)
    return _limpa(linha)


def trocar_senha(conexao, conta_id, nova, manter=""):
    """Troca a senha e encerra as outras sessões da conta."""
    conta = buscar(conexao, conta_id)
    if not conta:
        raise ValueError("essa conta não existe mais")
    validar_senha(nova, conta["usuario"])
    conexao.execute("UPDATE contas SET senha = ?, recuperacao = '' WHERE id = ?", (proteger(nova), conta_id))
    conexao.execute("DELETE FROM codigos WHERE conta = ?", (conta_id,))
    conexao.execute("DELETE FROM sessoes WHERE conta = ? AND codigo <> ?", (conta_id, _marca(manter) if manter else ""))
    conexao.commit()


def mudar_email(conexao, conta_id, email):
    email = correio.endereco(email)
    _livre(conexao, conta_id, email=email)
    conexao.execute("UPDATE contas SET email = ? WHERE id = ?", (email, conta_id))
    conexao.commit()


# ---------- código por e-mail ----------

def preparar_codigo(conexao, conta_id):
    """Seis números, que valem por alguns minutos. Só o último enviado serve."""
    codigo, agora = f"{secrets.randbelow(10 ** 6):06d}", datetime.now()
    antes = conexao.execute("SELECT envios FROM codigos WHERE conta = ?", (conta_id,)).fetchone()
    envios = [e for e in (antes["envios"] if antes else "").split() if e > (agora - timedelta(hours=1)).isoformat()]
    if envios and envios[-1] > (agora - timedelta(seconds=ENTRE_ENVIOS)).isoformat() or len(envios) >= ENVIOS_POR_HORA:
        raise MuitosCodigos("um código acabou de ser enviado. Espere um pouco para pedir outro")
    conexao.execute("INSERT OR REPLACE INTO codigos (conta, codigo, vence_em, erros, envios) VALUES (?, ?, ?, 0, ?)",
                    (conta_id, proteger(codigo), (agora + timedelta(minutes=VALE_MINUTOS)).isoformat(), " ".join([*envios, agora.isoformat()])))
    conexao.commit()
    return codigo


def enviar_codigo(conexao, quem):
    """Manda o código para o e-mail da conta. Se ela não existe, não faz nada e não conta isso a ninguém."""
    quem = _quem(quem)
    if not quem:
        raise ValueError("escreva o seu e-mail ou usuário")
    if not correio.configurado():
        raise RuntimeError("o envio de e-mail ainda não foi configurado. Peça ao administrador para trocar a sua senha")
    conta = _ativa(conexao, quem)
    if not conta or not conta["email"]:
        return
    try:
        codigo = preparar_codigo(conexao, conta["id"])
    except MuitosCodigos:
        return  # o último ainda vale, e a tela já diz para esperar
    correio.mandar_codigo(conta["email"], conta["nome"], codigo, VALE_MINUTOS)


def usar_codigo(conexao, quem, codigo, nova, origem="", manter=""):
    """Troca a senha com o código do e-mail. Cinco erros, e ele deixa de valer.

    Quem ainda não cadastrou o e-mail pode usar, uma última vez, o código que anotou até a versão 2.2.0.
    """
    quem, antigo = _quem(quem), re.sub(r"[^A-Z0-9]", "", str(codigo or "").upper())
    codigo, chaves = re.sub(r"\D", "", antigo), (f"r:{quem}", f"r:{origem}")
    _barrar(*chaves)
    conta = _ativa(conexao, quem)
    if len(antigo) == 20 and conta and not conta["email"] and conta["recuperacao"]:
        certo = confere(antigo, conta["recuperacao"])
    else:
        r = conexao.execute("SELECT * FROM codigos WHERE conta = ?", (conta["id"] if conta else 0,)).fetchone()
        vale = bool(r) and r["vence_em"] > datetime.now().isoformat() and r["erros"] < MAXIMO_ERROS
        certo = confere(codigo, r["codigo"] if vale else _FALSA) and vale
        if vale and not certo:
            conexao.execute("UPDATE codigos SET erros = erros + 1 WHERE conta = ?", (conta["id"],))
            conexao.commit()
    if not certo:
        tentativas.errou(*chaves)
        raise ValueError("código errado ou vencido. Confira o último e-mail, ou peça outro")
    trocar_senha(conexao, conta["id"], nova, manter)
    tentativas.acertou(*chaves)
    return buscar(conexao, conta["id"])


def _sobra_admin(conexao, conta_id):
    if not conexao.execute("SELECT 1 FROM contas WHERE papel = 'admin' AND ativa = 1 AND id <> ?", (conta_id,)).fetchone():
        raise ValueError("precisa sobrar pelo menos um administrador ativo")


def excluir(conexao, conta_id, quem_pede):
    """Apaga a conta de vez. O nome continua nos chamados que ela atendeu."""
    if conta_id == quem_pede:
        raise ValueError("você não pode excluir a sua própria conta. Peça a outro administrador")
    conta = buscar(conexao, conta_id)
    if not conta:
        raise ValueError("essa conta não existe mais")
    _sobra_admin(conexao, conta_id)
    for tabela, coluna in (("sessoes", "conta"), ("codigos", "conta"), ("contas", "id")):
        conexao.execute(f"DELETE FROM {tabela} WHERE {coluna} = ?", (conta_id,))
    conexao.commit()
    return conta


def mudar(conexao, conta_id, papel=None, ativa=None):
    """Muda o papel ou desativa. Sempre sobra um administrador que consegue entrar."""
    conta = buscar(conexao, conta_id)
    if not conta or (papel is not None and papel not in PAPEIS):
        raise ValueError("essa conta não existe mais")
    novo_papel, nova_ativa = papel or conta["papel"], conta["ativa"] if ativa is None else int(bool(ativa))
    if novo_papel != ADMIN or not nova_ativa:
        _sobra_admin(conexao, conta_id)
    conexao.execute("UPDATE contas SET papel = ?, ativa = ? WHERE id = ?", (novo_papel, nova_ativa, conta_id))
    if not nova_ativa:
        conexao.execute("DELETE FROM sessoes WHERE conta = ?", (conta_id,))
    conexao.commit()


# ---------- sessões ----------

def _marca(codigo):
    return hashlib.sha256(codigo.encode()).hexdigest()


def abrir_sessao(conexao, conta_id, lembrar=False):
    """Devolve o código que vai no cookie."""
    codigo, agora = secrets.token_urlsafe(32), datetime.now()
    vence = agora + (timedelta(days=DIAS_LEMBRADO) if lembrar else timedelta(hours=HORAS_SESSAO))
    conexao.execute("DELETE FROM sessoes WHERE vence_em < ?", (agora.isoformat(timespec="seconds"),))
    conexao.execute("INSERT INTO sessoes (codigo, conta, vence_em, lembrada, aqui) VALUES (?, ?, ?, ?, ?)",
                    (_marca(codigo), conta_id, vence.isoformat(timespec="seconds"), int(lembrar), int(e_local())))
    conexao.commit()
    return codigo


def da_sessao(conexao, codigo):
    if not codigo:
        return None
    linha = conexao.execute("SELECT contas.* FROM sessoes JOIN contas ON contas.id = sessoes.conta WHERE sessoes.codigo = ? AND sessoes.vence_em > ? AND contas.ativa = 1",
                            (_marca(codigo), datetime.now().isoformat(timespec="seconds"))).fetchone()
    return _limpa(linha)


def fechar_sessao(conexao, codigo):
    conexao.execute("DELETE FROM sessoes WHERE codigo = ?", (_marca(codigo or ""),))
    conexao.commit()


def esquecer_daqui(conexao):
    """A janela deste computador fechou: quem não pediu para continuar conectado entra de novo na próxima vez."""
    conexao.execute("DELETE FROM sessoes WHERE aqui = 1 AND lembrada = 0")
    conexao.commit()


# ---------- cópias do banco ----------

TABELAS = ("contas", "sessoes", "codigos")


def guardar(conexao):
    return [[dict(l) for l in conexao.execute(f"SELECT * FROM {t}")] for t in TABELAS]


def devolver(conexao, guardadas):
    """Depois de trazer os chamados de outro arquivo, valem as contas deste computador."""
    for tabela, linhas in zip(TABELAS, guardadas):
        conexao.execute(f"DELETE FROM {tabela}")
        for linha in linhas:
            conexao.execute(f"INSERT INTO {tabela} ({', '.join(linha)}) VALUES ({', '.join('?' * len(linha))})", tuple(linha.values()))
    conexao.commit()
