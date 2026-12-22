from app.relatorio import gerar, minutos_entre


def test_minutos_entre():
    assert minutos_entre("2026-12-22T10:00:00", "2026-12-22T11:30:00") == 90


def test_relatorio_vazio():
    assert gerar([])["tempo_medio_resolucao_min"] is None
