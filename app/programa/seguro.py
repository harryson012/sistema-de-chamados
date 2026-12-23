"""Certificado próprio para o acesso pela rede: o que passa entre os computadores vai embaralhado (HTTPS).

O certificado é criado neste computador e vale só para ele. Como nenhuma empresa certificadora o assina, o navegador
avisa na primeira vez. Quem instala o arquivo .cer no Windows para de ver o aviso. Ele não pode assinar outros
certificados, então instalar não abre brecha para sites falsos.
"""

import ipaddress
import os
import socket
from datetime import datetime, timedelta, timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from . import config

CERTIFICADO, CHAVE = "rede.pem", "rede.key"
DIAS = 820        # alguns aparelhos recusam certificado que vale por mais de 825 dias
RENOVA_ANTES = 30


def nomes():
    """Como os outros computadores chamam este."""
    curto = socket.gethostname()
    return list(dict.fromkeys([curto, curto.lower(), socket.getfqdn().lower()]))


def enderecos():
    try:
        achados = {i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
    except OSError:
        achados = set()
    return sorted(e for e in achados if not e.startswith("127."))


def _criar():
    chave = ec.generate_private_key(ec.SECP256R1())
    agora = datetime.now(timezone.utc)
    nome = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, socket.gethostname()[:64]), x509.NameAttribute(NameOID.ORGANIZATION_NAME, config.NOME)])
    outros = [x509.DNSName(n) for n in nomes() + ["localhost"] if n.isascii()] + [x509.IPAddress(ipaddress.ip_address(e)) for e in ["127.0.0.1", *enderecos()]]
    certificado = (x509.CertificateBuilder().subject_name(nome).issuer_name(nome).public_key(chave.public_key()).serial_number(x509.random_serial_number())
                   .not_valid_before(agora - timedelta(days=1)).not_valid_after(agora + timedelta(days=DIAS))
                   .add_extension(x509.SubjectAlternativeName(outros), critical=False)
                   .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
                   .add_extension(x509.KeyUsage(True, False, False, False, False, False, False, False, False), critical=True)
                   .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
                   .sign(chave, hashes.SHA256()))
    pasta = config.pasta_dados()
    segredo = chave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    for arquivo, dados in ((CHAVE, segredo), (CERTIFICADO, certificado.public_bytes(serialization.Encoding.PEM))):
        provisorio = pasta / f"{arquivo}.tmp"
        with os.fdopen(os.open(provisorio, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
            f.write(dados)
        provisorio.replace(pasta / arquivo)
    return certificado


def _ler():
    """O certificado guardado, se ainda serve: não está vencendo, é deste nome e combina com a chave."""
    pasta = config.pasta_dados()
    try:
        certificado = x509.load_pem_x509_certificate((pasta / CERTIFICADO).read_bytes())
        chave = serialization.load_pem_private_key((pasta / CHAVE).read_bytes(), None)
        certos = certificado.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName)
    except (OSError, ValueError, TypeError, x509.ExtensionNotFound):
        return None
    if certificado.not_valid_after_utc - datetime.now(timezone.utc) < timedelta(days=RENOVA_ANTES) or chave.public_key() != certificado.public_key():
        return None
    return certificado if not socket.gethostname().isascii() or socket.gethostname() in certos else None


def preparar():
    """(arquivo do certificado, arquivo da chave). Só cria outro quando o de antes não serve mais: trocar faz o aviso voltar."""
    _ler() or _criar()
    pasta = config.pasta_dados()
    return str(pasta / CERTIFICADO), str(pasta / CHAVE)


def impressao():
    """O código que identifica o certificado, para conferir com o que o navegador mostra."""
    certificado = _ler()
    return certificado.fingerprint(hashes.SHA256()).hex(" ").upper() if certificado else ""


def para_instalar():
    certificado = _ler()
    return certificado.public_bytes(serialization.Encoding.DER) if certificado else b""
