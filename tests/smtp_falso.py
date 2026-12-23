"""Um servidor de e-mail de mentira, para conferir o que sai sem mandar nada para fora."""

import email
import re
import socketserver
import threading
from email.policy import default


class _Conversa(socketserver.StreamRequestHandler):
    def handle(self):
        def diz(texto):
            self.wfile.write(texto.encode() + b"\r\n")
        diz("220 falso")
        para = []
        while linha := self.rfile.readline():
            comando = linha.strip().upper()
            if comando.startswith((b"EHLO", b"HELO")):
                diz("250-falso")
                diz("250 AUTH PLAIN")
            elif comando.startswith(b"AUTH"):
                diz("235 ok" if self.server.aceita else "535 senha errada")
            elif comando.startswith(b"RCPT"):
                para.append(re.search(rb"<(.*)>", linha)[1].decode())
                diz("250 ok")
            elif comando == b"DATA":
                diz("354 manda")
                corpo = b""
                while (parte := self.rfile.readline()) != b".\r\n":
                    corpo += parte
                self.server.caixa.append((para, email.message_from_bytes(corpo, policy=default)))
                diz("250 ok")
            elif comando == b"QUIT":
                diz("221 tchau")
                return
            else:
                diz("250 ok")


class Servidor(socketserver.ThreadingTCPServer):
    daemon_threads = allow_reuse_address = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), _Conversa)
        self.caixa, self.aceita = [], True
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def dados(self, de="ti@empresa.com.br"):
        """O que a pessoa escreveria no formulário para usar este servidor."""
        return {"servico": "outro", "de": de, "servidor": "127.0.0.1", "porta": self.server_address[1], "seguranca": "nenhuma", "usuario": "ti", "senha": "senha-do-email"}

    def codigo(self):
        """Os seis números do último e-mail."""
        return re.search(r"\b\d{6}\b", self.caixa[-1][1].get_body(("plain",)).get_content())[0]
