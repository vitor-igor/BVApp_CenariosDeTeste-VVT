import json
from pathlib import Path

from flask import current_app


def _caminho(nome_arquivo):
    diretorio = Path(current_app.config["DATA_DIR"])

    diretorio.mkdir(parents=True, exist_ok=True)
    return diretorio / nome_arquivo


def _ler_json(nome_arquivo):
    caminho = _caminho(nome_arquivo)

    if not caminho.exists():
        return []

    with caminho.open("r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


def _salvar_json(nome_arquivo, dados):
    caminho = _caminho(nome_arquivo)
    temporario = caminho.with_suffix(".tmp")

    with temporario.open("w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=4)

    temporario.replace(caminho)


def listar():
    return _ler_json("perfis.json")


def salvar(perfis):
    _salvar_json("perfis.json", perfis)


def listar_funcionalidades():
    return _ler_json("funcionalidades.json")
