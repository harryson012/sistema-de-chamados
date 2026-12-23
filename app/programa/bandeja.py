"""Ícone ao lado do relógio (área de notificação do Windows), feito direto com a API do Windows."""

import ctypes
import sys
import threading
import time

AVISO = 0x8001          # mensagem que o Windows manda quando alguém clica no ícone
CLIQUE, CLIQUE_DIREITO, CLIQUE_BALAO = 0x0202, 0x0205, 0x0405
ADICIONAR, MUDAR, TIRAR = 0, 1, 2
F_MENSAGEM, F_ICONE, F_TEXTO, F_BALAO = 1, 2, 4, 16


class Bandeja:
    """Mostra o ícone e chama 'abrir' ou 'sair' conforme o clique. As ações rodam em outra linha de execução."""

    def __init__(self, nome, classe, abrir, sair):
        self.nome, self.classe, self.abrir, self.sair = nome, classe, abrir, sair
        self.visivel = False
        self.ultimo_aviso = ""  # título do último aviso que o Windows aceitou
        self._avisando = threading.Lock()
        self.janela = self._proc = None
        self._pronta = threading.Event()

    def mostrar(self):
        """Devolve True se o ícone apareceu."""
        if sys.platform != "win32":
            return False
        if not self.visivel:
            self._pronta.clear()
            threading.Thread(target=self._rodar, daemon=True).start()
            self._pronta.wait(15)
        return self.visivel

    def esconder(self):
        if self.janela:
            self._user.PostMessageW(self.janela, 0x0010, 0, 0)  # WM_CLOSE

    def avisar(self, titulo, texto):
        """Balão do Windows ao lado do relógio."""
        if self.visivel:
            with self._avisando:
                self._dados.uFlags = F_BALAO
                self._dados.szInfoTitle, self._dados.szInfo, self._dados.dwInfoFlags = titulo[:63], texto[:255], 1
                if self._shell.Shell_NotifyIconW(MUDAR, ctypes.byref(self._dados)):
                    self.ultimo_aviso = titulo

    def _rodar(self):
        try:
            self._criar()
        except OSError:
            self._pronta.set()
            return
        self._pronta.set()
        mensagem = self._w.MSG()
        while self._user.GetMessageW(ctypes.byref(mensagem), None, 0, 0) > 0:
            self._user.TranslateMessage(ctypes.byref(mensagem))
            self._user.DispatchMessageW(ctypes.byref(mensagem))
        self.visivel, self.janela = False, None

    def _criar(self):
        from ctypes import wintypes as w
        self._w = w
        ponteiro = ctypes.c_ssize_t
        self._user = u = ctypes.WinDLL("user32", use_last_error=True)
        self._shell = s = ctypes.WinDLL("shell32")
        tipo_proc = ctypes.WINFUNCTYPE(ponteiro, w.HWND, w.UINT, w.WPARAM, w.LPARAM)

        class Classe(ctypes.Structure):
            _fields_ = [("style", w.UINT), ("lpfnWndProc", tipo_proc), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                        ("hInstance", w.HINSTANCE), ("hIcon", w.HICON), ("hCursor", w.HANDLE), ("hbrBackground", w.HBRUSH),
                        ("lpszMenuName", w.LPCWSTR), ("lpszClassName", w.LPCWSTR)]

        class Dados(ctypes.Structure):
            _fields_ = [("cbSize", w.DWORD), ("hWnd", w.HWND), ("uID", w.UINT), ("uFlags", w.UINT), ("uCallbackMessage", w.UINT),
                        ("hIcon", w.HICON), ("szTip", w.WCHAR * 128), ("dwState", w.DWORD), ("dwStateMask", w.DWORD),
                        ("szInfo", w.WCHAR * 256), ("uVersion", w.UINT), ("szInfoTitle", w.WCHAR * 64), ("dwInfoFlags", w.DWORD),
                        ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", w.HICON)]

        u.DefWindowProcW.restype, u.DefWindowProcW.argtypes = ponteiro, [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        u.DispatchMessageW.restype = ponteiro
        u.CreateWindowExW.restype = w.HWND
        u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                      w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
        u.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        u.LoadIconW.restype, u.LoadIconW.argtypes = w.HICON, [w.HINSTANCE, ctypes.c_void_p]
        u.CreatePopupMenu.restype = w.HMENU
        u.AppendMenuW.argtypes = [w.HMENU, w.UINT, ctypes.c_size_t, w.LPCWSTR]
        u.TrackPopupMenu.argtypes = [w.HMENU, w.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND, w.LPVOID]
        u.SetForegroundWindow.argtypes = u.DestroyWindow.argtypes = [w.HWND]
        u.DestroyMenu.argtypes = [w.HMENU]
        u.SetMenuDefaultItem.argtypes = [w.HMENU, w.UINT, w.UINT]
        s.ExtractIconExW.argtypes = [w.LPCWSTR, ctypes.c_int, ctypes.POINTER(w.HICON), ctypes.POINTER(w.HICON), w.UINT]
        s.Shell_NotifyIconW.argtypes = [w.DWORD, ctypes.POINTER(Dados)]
        modulo = ctypes.WinDLL("kernel32").GetModuleHandleW
        modulo.restype, modulo.argtypes = w.HMODULE, [w.LPCWSTR]

        # O Windows guarda a classe da janela até o programa fechar: criada uma vez, serve para todas.
        self._recriada = u.RegisterWindowMessageW("TaskbarCreated")  # o Explorador reiniciou: põe o ícone de volta
        if not self._proc:
            self._proc = tipo_proc(self._receber)  # guardado para não ser apagado enquanto o Windows usa
            u.RegisterClassW(ctypes.byref(Classe(lpfnWndProc=self._proc, hInstance=modulo(None), lpszClassName=self.classe)))
        self.janela = u.CreateWindowExW(0, self.classe, self.nome, 0, 0, 0, 0, 0, None, None, modulo(None), None)
        if not self.janela:
            raise OSError("não foi possível criar o ícone")

        icone = w.HICON()
        s.ExtractIconExW(sys.executable, 0, None, ctypes.byref(icone), 1)
        if not icone:
            icone = u.LoadIconW(None, 32512)
        self._dados = Dados(cbSize=ctypes.sizeof(Dados), hWnd=self.janela, uID=1, uFlags=F_MENSAGEM | F_ICONE | F_TEXTO,
                            uCallbackMessage=AVISO, hIcon=icone, szTip=self.nome)
        for _ in range(6):  # logo depois de ligar, a barra de tarefas pode demorar a responder
            self.visivel = bool(s.Shell_NotifyIconW(ADICIONAR, ctypes.byref(self._dados)))
            if self.visivel:
                break
            time.sleep(2)
        if not self.visivel:
            u.DestroyWindow(self.janela)

    def _receber(self, janela, mensagem, wparam, lparam):
        if mensagem == AVISO:
            if lparam in (CLIQUE, CLIQUE_BALAO):
                threading.Thread(target=self.abrir, daemon=True).start()
            elif lparam == CLIQUE_DIREITO:
                self._menu(janela)
            return 0
        if mensagem == self._recriada and self.visivel:
            self._dados.uFlags = F_MENSAGEM | F_ICONE | F_TEXTO
            self._shell.Shell_NotifyIconW(ADICIONAR, ctypes.byref(self._dados))
            return 0
        if mensagem == 0x0010:  # WM_CLOSE
            self._user.DestroyWindow(janela)
            return 0
        if mensagem == 0x0002:  # WM_DESTROY
            if self.visivel:
                self._shell.Shell_NotifyIconW(TIRAR, ctypes.byref(self._dados))
            self._user.PostQuitMessage(0)
            return 0
        return self._user.DefWindowProcW(janela, mensagem, wparam, lparam)

    def _menu(self, janela):
        menu = self._user.CreatePopupMenu()
        self._user.AppendMenuW(menu, 0, 1, f"Abrir o {self.nome}")
        self._user.AppendMenuW(menu, 0x800, 0, None)
        self._user.AppendMenuW(menu, 0, 2, "Sair")
        self._user.SetMenuDefaultItem(menu, 1, 0)
        ponto = self._w.POINT()
        self._user.GetCursorPos(ctypes.byref(ponto))
        self._user.SetForegroundWindow(janela)  # sem isto o menu não fecha ao clicar fora
        escolha = self._user.TrackPopupMenu(menu, 0x0100 | 0x0002, ponto.x, ponto.y, 0, janela, None)
        self._user.DestroyMenu(menu)
        if escolha:
            threading.Thread(target=self.abrir if escolha == 1 else self.sair, daemon=True).start()
