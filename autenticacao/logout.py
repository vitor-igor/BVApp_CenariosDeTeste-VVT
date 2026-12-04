import json
from pathlib import Path

from flask import Blueprint, current_app, redirect, session


logout_bp = Blueprint("logout", __name__)


def _incrementar_versao_sessao(usuario_id):
    """
    Incrementa a versão persistida do usuário.

    A versão nova invalida sessões antigas que ainda carreguem
    a versão anterior em seus cookies.
    """
    diretorio = Path(current_app.config["DATA_DIR"])
    caminho = diretorio / "usuarios.json"

    if not caminho.exists():
        return

    with caminho.open("r", encoding="utf-8") as arquivo:
        usuarios = json.load(arquivo)

    usuario_encontrado = None

    for usuario in usuarios:
        if str(usuario.get("id")) == str(usuario_id):
            usuario_encontrado = usuario
            break

    if usuario_encontrado is None:
        return

    try:
        versao_atual = int(usuario_encontrado.get("token_version", 0))
    except (TypeError, ValueError):
        versao_atual = 0

    usuario_encontrado["token_version"] = versao_atual + 1

    # Grava a versão nova no arquivo de usuários.
    caminho_temporario = caminho.with_suffix(".tmp")

    with caminho_temporario.open("w", encoding="utf-8") as arquivo:
        json.dump(usuarios, arquivo, ensure_ascii=False, indent=4)

    caminho_temporario.replace(caminho)


@logout_bp.route("/logout/", methods=["GET", "POST"])
def encerrar_sessao():
    """
    Encerra a sessão atual e invalida sua versão.

    CT009 — FP:
    1. O usuário aciona a opção Sair.
    2. O sistema encerra a sessão ativa.
    3. O sistema invalida o token utilizado.
    4. O sistema encaminha o usuário à tela de login.
    """
    usuario_id = session.get("usuario_id")

    if usuario_id:
        # CT009 — FP, passo 3:
        # Invalida a versão que estava armazenada na sessão.
        _incrementar_versao_sessao(usuario_id)

    # CT009 — FP, passos 2 e 4:
    # Remove os dados da sessão atual e redireciona ao login.
    session.clear()

    return redirect("/login/")
