"""Transforma uma página em PDF. Quem desenha é o Edge, que já vem no Windows."""

import subprocess
import tempfile
from pathlib import Path

from .janelas import achar_edge


def gerar(conteudo):
    """Bytes do PDF."""
    edge = achar_edge()
    if not edge:
        raise RuntimeError("o Microsoft Edge não foi encontrado para gerar o PDF")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as pasta:
        origem, destino = Path(pasta) / "pagina.html", Path(pasta) / "pagina.pdf"
        origem.write_text(conteudo, encoding="utf-8")
        subprocess.run([str(edge), "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={pasta}/perfil", "--no-pdf-header-footer",
                        f"--print-to-pdf={destino}", origem.as_uri()], capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
        if not destino.is_file():
            raise RuntimeError("o Edge não gerou o PDF")
        return destino.read_bytes()
