"""Janela própria do programa, feita com o Edge: abre, traz para a frente e fecha."""

import os
import subprocess
import sys
import webbrowser
from pathlib import Path

CLASSE = "Chrome_WidgetWin_1"  # janelas do Edge
FECHAR = 0x0010  # WM_CLOSE, o mesmo que clicar no X


def titulos():
    """Títulos exatos das janelas do programa. Uma aba comum do navegador tem mais texto no título e não é tocada."""
    return {"Sistema de Chamados", "Instalar o Sistema de Chamados"}


def abertas():
    if sys.platform != "win32":
        return []
    import ctypes
    from ctypes import wintypes
    usuario = ctypes.WinDLL("user32")
    achadas, procurados = [], titulos()

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def ver(janela, _):
        texto, classe = ctypes.create_unicode_buffer(300), ctypes.create_unicode_buffer(100)
        usuario.GetClassNameW(janela, classe, 100)
        if classe.value == CLASSE and usuario.IsWindowVisible(janela):
            usuario.GetWindowTextW(janela, texto, 300)
            if texto.value in procurados:
                achadas.append(janela)
        return True
    usuario.EnumWindows(ver, 0)
    return achadas


def fechar_anteriores():
    janelas = abertas()
    if janelas:
        import ctypes
        from ctypes import wintypes
        enviar = ctypes.WinDLL("user32").PostMessageW
        enviar.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        for janela in janelas:
            enviar(janela, FECHAR, 0, 0)
    return len(janelas)


def mostrar():
    """Traz para a frente a janela que já está aberta. Devolve False se não há nenhuma."""
    janelas = abertas()
    if not janelas:
        return False
    import ctypes
    from ctypes import wintypes
    usuario = ctypes.WinDLL("user32")
    for funcao in (usuario.IsIconic, usuario.SetForegroundWindow):
        funcao.argtypes = [wintypes.HWND]
    usuario.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    if usuario.IsIconic(janelas[0]):
        usuario.ShowWindow(janelas[0], 9)  # SW_RESTORE
    usuario.SetForegroundWindow(janelas[0])
    return True


def achar_edge():
    if sys.platform != "win32":
        return None
    for variavel in ("ProgramFiles(x86)", "ProgramFiles"):
        caminho = Path(os.environ.get(variavel, "")) / "Microsoft/Edge/Application/msedge.exe"
        if caminho.is_file():
            return caminho
    return None


def abrir(endereco):
    """Janela do Edge sem abas. Sem Edge, usa o navegador padrão."""
    edge = achar_edge()
    if edge:
        try:
            subprocess.Popen([str(edge), f"--app={endereco}", "--window-size=1440,900"], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except OSError:
            pass
    webbrowser.open(endereco)


def mostrar_ou_abrir(endereco):
    if not mostrar():
        abrir(endereco)
