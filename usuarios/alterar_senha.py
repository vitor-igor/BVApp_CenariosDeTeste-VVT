import json
import os

from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from autenticacao.authorization import exigir_perfis

from werkzeug.security import (
    check_password_hash,
    generate_password_hash,
)


alterar_senha_bp = Blueprint(
    "alterar_senha",
    __name__,
    template_folder="templates",
)


def _caminho_usuarios():
    return Path(current_app.config["DATA_DIR"]) / "usuarios.json"


def _ler_usuarios():
    caminho = _caminho_usuarios()

    if not caminho.exists():
        return []

    with caminho.open("r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


def _obter_usuario_autenticado():
    """
    Recupera o usuário da sessão e verifica se ela continua válida.

    A verificação de token_version também impede que uma sessão
    invalidada pelo CT004 ou CT009 continue sendo utilizada.
    """
    usuario_id = session.get("usuario_id")

    if not usuario_id:
        return None, None

    usuarios = _ler_usuarios()

    # É importante recuperar o usuário diretamente da lista que
    # será persistida, evitando o problema de alterar uma cópia.
    usuario = next(
        (
            item
            for item in usuarios
            if str(item.get("id")) == str(usuario_id)
        ),
        None,
    )

    if usuario is None:
        session.clear()
        return None, None

    conta_ativa = (
        str(usuario.get("status", "")).upper() == "ATIVO"
        and not usuario.get("excluido", False)
    )

    if not conta_ativa:
        session.clear()
        return None, None

    try:
        versao_atual = int(usuario.get("token_version", 0))
        versao_sessao = int(session.get("token_version", 0))
    except (TypeError, ValueError):
        session.clear()
        return None, None

    if versao_atual != versao_sessao:
        session.clear()
        return None, None

    return usuarios, usuario


def _validar_complexidade(senha):
    """
    CT006 — RN1:
    A nova senha deve possuir:
    - Pelo menos 8 caracteres;
    - Letras;
    - Números;
    - Caracteres especiais.
    """
    tem_letra = any(caractere.isalpha() for caractere in senha)
    tem_numero = any(caractere.isdigit() for caractere in senha)

    tem_especial = any(
        not caractere.isalnum() and not caractere.isspace()
        for caractere in senha
    )

    return (
        len(senha) >= 8
        and tem_letra
        and tem_numero
        and tem_especial
    )


def _persistir_usuarios(usuarios):
    """Persiste a lista de usuários usando substituição do arquivo."""
    caminho = _caminho_usuarios()
    temporario = caminho.with_name(caminho.name + ".tmp")

    try:
        with temporario.open("w", encoding="utf-8") as arquivo:
            json.dump(
                usuarios,
                arquivo,
                ensure_ascii=False,
                indent=4,
            )

        os.replace(temporario, caminho)

    finally:
        temporario.unlink(missing_ok=True)


def _renderizar_formulario(erro=None):
    return render_template(
        "alterar_senha.html",
        erro=erro,
        sucesso=request.args.get("sucesso") == "1",
    )


@alterar_senha_bp.route("/minha-senha/", methods=["GET", "POST"])
@exigir_perfis(funcionalidade="rf02028-alterar-senha")
def alterar_propria_senha():
    """
    Permite ao usuário alterar a própria senha.

    CT006 — FP:
    1. O usuário acessa a opção de alteração de senha.
    2. O sistema apresenta os três campos.
    3. O usuário informa a senha atual.
    4. Informa uma nova senha que atende à complexidade.
    5. Repete a nova senha na confirmação.
    6. Confirma a operação.
    7. O sistema valida os dados.
    8. O sistema atualiza a senha e apresenta sucesso.
    """
    usuarios, usuario = _obter_usuario_autenticado()

    if usuario is None:
        return redirect("/login/")

    if request.method == "GET":
        return _renderizar_formulario()

    senha_atual = request.form.get("senha_atual", "")
    nova_senha = request.form.get("nova_senha", "")
    confirmacao_senha = request.form.get("confirmacao_senha", "")

    # CT006 — RN3 / A1:
    # A senha atual precisa corresponder à senha cadastrada.
    senha_hash_atual = usuario.get("senha_hash", "")

    if not senha_hash_atual or not check_password_hash(
        senha_hash_atual,
        senha_atual,
    ):
        return _renderizar_formulario(
            erro="A senha atual está incorreta."
        )

    # CT006 — RN1 / A2:
    # Verifica comprimento, letras, números e caracteres especiais.
    if not _validar_complexidade(nova_senha):
        return _renderizar_formulario(
            erro=(
                "A nova senha deve possuir pelo menos 8 caracteres, "
                "incluindo letras, números e caracteres especiais."
            )
        )

    # CT006 — RN2 / A3:
    # A confirmação precisa ser idêntica à nova senha.
    if nova_senha != confirmacao_senha:
        return _renderizar_formulario(
            erro="A confirmação deve ser idêntica à nova senha."
        )

    # Todas as validações passaram.
    # Só agora o hash anterior será substituído.
    usuario["senha_hash"] = generate_password_hash(nova_senha)

    try:
        _persistir_usuarios(usuarios)
    except OSError:
        return _renderizar_formulario(
            erro="Não foi possível salvar a nova senha. Tente novamente."
        )

    # CT006 — FP, passo 8:
    # A senha foi atualizada e o sistema apresenta sucesso.
    return redirect(
        url_for("alterar_senha.alterar_propria_senha", sucesso=1)
    )
