"""Preferências do programa e a pasta onde ele guarda os dados."""

import json
import os
import re
import sys
from pathlib import Path

NOME = "Sistema de Chamados"
CORES = {"padrao": "Azul", "petroleo": "Petróleo", "roxo": "Roxo", "verde": "Verde", "vermelho": "Vermelho", "laranja": "Laranja", "rosa": "Rosa"}
MODOS = {"": "Igual ao Windows", "claro": "Claro", "escuro": "Escuro"}
PADRAO = {"cor": "padrao", "modo": "", "dias_sem_contato": "30", "atualizar_sozinho": "sim", "relogio": "sim",
          "tecnico": "", "avisar": "sim", "pasta_copia": "",
          "prazo_alta": "4", "prazo_media": "10", "prazo_baixa": "30",  # horas até resolver; 0 é sem prazo
          "expediente": "sim", "expediente_inicio": "08:00", "expediente_fim": "18:00", "categorias": "", "rede": "",
          "feriados": "sim", "feriados_proprios": ""}


def pasta_dados():
    if os.environ.get("CHAMADOS_DADOS"):
        pasta = Path(os.environ["CHAMADOS_DADOS"])
    elif sys.platform == "win32":
        pasta = Path(os.environ["LOCALAPPDATA"]) / "SistemaDeChamados"
    else:
        pasta = Path.home() / ".sistema-de-chamados"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def gravar_json(caminho, dados):
    """Grava num arquivo provisório e troca, para ninguém ler um arquivo pela metade."""
    caminho = Path(caminho)
    provisorio = caminho.with_name(f"{caminho.name}.{os.getpid()}.tmp")
    provisorio.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    provisorio.replace(caminho)


def ler_json(caminho):
    """Conteúdo do arquivo, ou {} se ele não existe ou está estragado."""
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8-sig"))
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def _hora(texto):
    return bool(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", texto))


_lido = {"marca": None, "config": None}


def carregar():
    """As preferências. O arquivo só é lido de novo quando muda: as telas perguntam centenas de vezes."""
    caminho = pasta_dados() / "config.json"
    try:
        estado = caminho.stat()
        marca = (str(caminho), estado.st_mtime_ns, estado.st_size, estado.st_ino)
    except OSError:
        marca = (str(caminho), None)
    if _lido["marca"] != marca:
        _lido.update(marca=None, config=_ler(caminho))
        _lido["marca"] = marca
    return dict(_lido["config"])


def _ler(caminho):
    salvo = ler_json(caminho)
    if "expediente" not in salvo:  # até a 1.8.0 a noite contava: 24 horas viram um dia de trabalho, e 72 viram três
        for chave, antes in (("prazo_media", "24"), ("prazo_baixa", "72")):
            if salvo.get(chave) == antes:
                salvo.pop(chave)
    config = {k: salvo[k] if isinstance(salvo.get(k), str) else v for k, v in PADRAO.items()}
    if config["cor"] not in CORES:
        config["cor"] = "padrao"
    config["tecnico"] = config["tecnico"].strip()[:80]
    if config["modo"] not in MODOS:
        config["modo"] = ""
    if not (config["dias_sem_contato"].isdigit() and 1 <= int(config["dias_sem_contato"]) <= 3650):
        config["dias_sem_contato"] = PADRAO["dias_sem_contato"]
    for chave in ("prazo_alta", "prazo_media", "prazo_baixa"):
        if not (config[chave].isdigit() and int(config[chave]) <= 999):
            config[chave] = PADRAO[chave]
    if not (_hora(config["expediente_inicio"]) and _hora(config["expediente_fim"]) and config["expediente_inicio"] < config["expediente_fim"]):
        config["expediente_inicio"], config["expediente_fim"] = PADRAO["expediente_inicio"], PADRAO["expediente_fim"]
    return config


def salvar(**mudancas):
    config = carregar()
    config.update({k: v for k, v in mudancas.items() if k in PADRAO})
    gravar_json(pasta_dados() / "config.json", config)
    return carregar()
