import json
from pathlib import Path

from flask import current_app


def _caminho(arquivo):
    diretorio = Path(current_app.config["DATA_DIR"])
    diretorio.mkdir(parents=True, exist_ok=True)
    return diretorio / arquivo


def ler_json(arquivo):
    caminho = _caminho(arquivo)

    if not caminho.exists():
        return []

    with caminho.open("r", encoding="utf-8") as arquivo_json:
        return json.load(arquivo_json)


def salvar_json(arquivo, dados):
    caminho = _caminho(arquivo)
    temporario = caminho.with_suffix(".tmp")

    with temporario.open("w", encoding="utf-8") as arquivo_json:
        json.dump(dados, arquivo_json, ensure_ascii=False, indent=4)

    temporario.replace(caminho)


def listar_perfis():
    return ler_json("perfis.json")


def listar_usuarios():
    return ler_json("usuarios.json")


def salvar_usuarios(usuarios):
    salvar_json("usuarios.json", usuarios)


def listar_cooperados():
    return ler_json("cooperados.json")


def salvar_cooperados(cooperados):
    salvar_json("cooperados.json", cooperados)
