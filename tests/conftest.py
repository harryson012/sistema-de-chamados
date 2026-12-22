import pytest


@pytest.fixture(autouse=True)
def pastas_de_teste(tmp_path, monkeypatch):
    """Nenhum teste usa os ajustes nem o inventário de verdade deste computador."""
    monkeypatch.setenv("CHAMADOS_DADOS", str(tmp_path / "dados"))
    monkeypatch.setenv("INVENTARIO_DADOS", str(tmp_path / "inventario"))
