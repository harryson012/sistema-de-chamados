"""Preferências do programa e a pasta onde ele guarda os dados."""

import json
import os
import sys
from pathlib import Path

NOME = "Sistema de Chamados"
CORES = {"padrao": "Azul", "petroleo": "Petróleo", "roxo": "Roxo", "verde": "Verde", "vermelho": "Vermelho", "laranja": "Laranja", "rosa": "Rosa"}
MODOS = {"": "Igual ao Windows", "claro": "Claro", "escuro": "Escuro"}
PADRAO = {"cor": "padrao", "modo": "", "dias_sem_contato": "30", "atualizar_sozinho": "sim", "relogio": "sim",
          "tecnico": "", "avisar": "sim", "pasta_copia": "",
          "prazo_alta": "4", "prazo_media": "24", "prazo_baixa": "72"}  # horas até resolver; 0 é sem prazo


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


def carregar():
    salvo = ler_json(pasta_dados() / "config.json")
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
    return config


def salvar(**mudancas):
    config = carregar()
    config.update({k: v for k, v in mudancas.items() if k in PADRAO})
    gravar_json(pasta_dados() / "config.json", config)
    return carregar()
