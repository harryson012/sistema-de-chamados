"""Instala o programa para o usuário atual, sem pedir administrador: atalhos, início com o Windows e remoção."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

from .. import __version__
from . import atualizar
from .config import NOME, pasta_dados
from .powershell import executar

CHAVE_INICIO = r"Software\Microsoft\Windows\CurrentVersion\Run"
CHAVE_REMOVER = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\SistemaDeChamados"
VALOR = "SistemaDeChamados"
SEGUNDO_PLANO = "--segundo-plano"
INICIOS = {"nao": "Não iniciar", "fundo": "Ao lado do relógio, sem abrir janela", "janela": "Abrir a janela do programa"}


def pasta_programa():
    return Path(os.environ["LOCALAPPDATA"]) / "Programs" / "SistemaDeChamados"


def exe_instalado():
    return pasta_programa() / atualizar.ARQUIVO


def no_exe():
    return sys.platform == "win32" and getattr(sys, "frozen", False)


def esta_instalado():
    """Este programa aberto é o instalado?"""
    return no_exe() and os.path.normcase(sys.executable) == os.path.normcase(exe_instalado())


# ---------- início com o Windows ----------

def ler_inicio():
    if sys.platform != "win32":
        return "nao"
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CHAVE_INICIO) as chave:
            comando = winreg.QueryValueEx(chave, VALOR)[0]
    except OSError:
        return "nao"
    return "fundo" if SEGUNDO_PLANO in comando else "janela"


def mudar_inicio(quando, exe=None):
    if quando not in INICIOS:
        raise ValueError("opção inválida")
    if sys.platform != "win32":
        raise RuntimeError("essa opção só existe no Windows")
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CHAVE_INICIO) as chave:
        if quando == "nao":
            try:
                winreg.DeleteValue(chave, VALOR)
            except FileNotFoundError:
                pass
        else:
            comando = f'"{exe or sys.executable}"' + (f" {SEGUNDO_PLANO}" if quando == "fundo" else "")
            winreg.SetValueEx(chave, VALOR, 0, winreg.REG_SZ, comando)


# ---------- instalar ----------

SCRIPT_ATALHOS = r"""
$ErrorActionPreference = 'Stop'
$w = New-Object -ComObject WScript.Shell
$pastas = @([Environment]::GetFolderPath('Programs'))
if ($env:INV_AREA -eq '1') { $pastas += [Environment]::GetFolderPath('Desktop') }
foreach ($p in $pastas) {
  $a = $w.CreateShortcut((Join-Path $p ($env:INV_NOME + '.lnk')))
  $a.TargetPath = $env:INV_EXE; $a.WorkingDirectory = (Split-Path $env:INV_EXE); $a.IconLocation = $env:INV_EXE + ',0'
  $a.Save()
}
"""
SCRIPT_REMOVER_ATALHOS = r"""
foreach ($p in @('Programs', 'Desktop')) {
  $a = Join-Path ([Environment]::GetFolderPath($p)) ($env:INV_NOME + '.lnk')
  if (Test-Path -LiteralPath $a) { Remove-Item -LiteralPath $a -Force }
}
"""


def _ambiente(**extra):
    return dict(os.environ, INV_NOME=NOME, **extra)


def instalar(area_de_trabalho=True, inicio="nao"):
    """Copia o programa, cria os atalhos e registra em Aplicativos instalados. Devolve o .exe instalado."""
    if not no_exe():
        raise RuntimeError("a instalação só funciona no .exe do Windows")
    destino = exe_instalado()
    destino.parent.mkdir(parents=True, exist_ok=True)
    if not esta_instalado():
        novo = destino.with_suffix(".novo.exe")
        shutil.copyfile(sys.executable, novo)
        if destino.exists():
            atualizar.trocar(destino, novo)
        else:
            novo.rename(destino)
    executar(SCRIPT_ATALHOS, 60, _ambiente(INV_EXE=str(destino), INV_AREA="1" if area_de_trabalho else "0"))
    mudar_inicio(inicio, destino)
    registrar(destino)
    return destino


def registrar(exe):
    """Aparece em Configurações > Aplicativos, com o botão Desinstalar."""
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CHAVE_REMOVER) as chave:
        for nome, valor in {
            "DisplayName": NOME, "DisplayVersion": __version__, "Publisher": "harryson012",
            "DisplayIcon": str(exe), "InstallLocation": str(Path(exe).parent),
            "UninstallString": f'"{exe}" --desinstalar', "QuietUninstallString": f'"{exe}" --desinstalar --sem-perguntar',
        }.items():
            winreg.SetValueEx(chave, nome, 0, winreg.REG_SZ, valor)
        for nome, valor in {"NoModify": 1, "NoRepair": 1, "EstimatedSize": Path(exe).stat().st_size // 1024}.items():
            winreg.SetValueEx(chave, nome, 0, winreg.REG_DWORD, valor)


# ---------- desinstalar ----------

def mensagem(texto, pergunta=False):
    """Caixa de mensagem do Windows. Com pergunta, devolve True para Sim."""
    import ctypes
    return ctypes.windll.user32.MessageBoxW(None, texto, NOME, 0x24 if pergunta else 0x40) == 6


def desinstalar(perguntar=True):
    if not esta_instalado():
        raise RuntimeError("o programa não está instalado")
    if perguntar and not mensagem("Remover o Sistema de Chamados deste computador?\n\nOs chamados "
                                  "não serão apagados.", pergunta=True):
        return
    import winreg
    from .servidor import fechar_outro
    fechar_outro("")  # aberto ao lado do relógio, ele não deixaria apagar o arquivo
    mudar_inicio("nao")
    executar(SCRIPT_REMOVER_ATALHOS, 60, _ambiente())
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, CHAVE_REMOVER)
    except FileNotFoundError:
        pass
    (pasta_dados() / "config.json").unlink(missing_ok=True)
    if perguntar:
        mensagem("Sistema de Chamados foi removido. Os chamados continuam guardados.")
    # Um programa não consegue apagar a si mesmo: o cmd espera ele fechar e apaga a pasta.
    subprocess.Popen('cmd /c ping 127.0.0.1 -n 5 >nul & rmdir /s /q "%INV_PASTA%"',
                     env=_ambiente(INV_PASTA=str(pasta_programa())), cwd=os.environ["SystemRoot"],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=subprocess.CREATE_NO_WINDOW)
