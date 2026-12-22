"""Roda scripts do PowerShell sem abrir janela e lê a resposta em JSON."""

import subprocess



def executar(script, limite_segundos, ambiente=None):
    processo = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-STA", "-Command", script],
        capture_output=True, stdin=subprocess.DEVNULL, timeout=limite_segundos, env=ambiente,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if processo.returncode != 0:
        erro = processo.stderr.decode("utf-8", "replace").strip()
        raise RuntimeError(erro.splitlines()[0] if erro else "o PowerShell falhou")
    return processo.stdout.decode("ascii", "replace")
