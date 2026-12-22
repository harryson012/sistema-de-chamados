"""Gera dados_do_exe.txt: nome, versão e autor que aparecem nas Propriedades do .exe (usado pelo PyInstaller)."""

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
versao = re.search(r'__version__ = "([\d.]+)"', (RAIZ / "app/__init__.py").read_text(encoding="utf-8")).group(1)
numeros = tuple((list(map(int, versao.split("."))) + [0, 0, 0, 0])[:4])
textos = {
    "CompanyName": "harryson012", "FileDescription": "Sistema de Chamados", "ProductName": "Sistema de Chamados",
    "FileVersion": versao, "ProductVersion": versao, "OriginalFilename": "SistemaDeChamados.exe",
    "InternalName": "SistemaDeChamados", "LegalCopyright": "Copyright (c) 2026 harryson012, licença MIT",
}
campos = ", ".join(f"StringStruct({k!r}, {v!r})" for k, v in textos.items())
destino = Path(sys.argv[1] if len(sys.argv) > 1 else RAIZ / "dados_do_exe.txt")
destino.write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={numeros}, prodvers={numeros}, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('041604B0', [{campos}])]), VarFileInfo([VarStruct('Translation', [1046, 1200])])]
)
""", encoding="utf-8")
print(destino, versao)
