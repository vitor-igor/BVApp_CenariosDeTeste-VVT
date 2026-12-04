from flask import (
    render_template,
    request,
    redirect,
    url_for,
    session,
)

from . import autenticacao_bp
from .services import (
    autenticar_usuario,
    obter_contexto_sessao,
    listar_funcionalidades_perfil,
    listar_perfis_ativos,
)


@autenticacao_bp.route("/login/", methods=["GET", "POST"])
def login():
    """
    Tela de autenticação.

    CT007 — FP:
    - Passos 1 e 2: apresentar os campos de e-mail, senha e perfil.
    - Passos 3 e 4: receber as credenciais e o perfil selecionado.
    - Passo 5: validar as credenciais, a conta e o perfil.
    """

    mensagem_erro = None

    if request.method == "POST":
        email = request.form.get("email", "")
        senha = request.form.get("senha", "")
        perfil_id = request.form.get("perfil", "")

        resultado = autenticar_usuario(email, senha, perfil_id)

        if resultado is None:
            # CT007 — A1, A2 e A3:
            # impedir a autenticação quando as credenciais, a conta ou
            # o perfil selecionado não forem válidos.
            session.clear()

            mensagem_erro = (
                "Não foi possível realizar o login. "
                "Verifique suas credenciais e o perfil selecionado."
            )

        else:
            usuario = resultado["usuario"]
            perfil = resultado["perfil"]

            # Inicia uma sessão nova, sem reaproveitar dados anteriores.
            session.clear()

            session["usuario_id"] = usuario["id"]
            session["perfil_ativo"] = perfil["id"]
            session["token_version"] = int(
                usuario.get("token_version", 0)
            )

            return redirect(url_for("autenticacao.inicio"))

    return render_template(
        "login.html",
        perfis=listar_perfis_ativos(),
        mensagem_erro=mensagem_erro,
    )


@autenticacao_bp.route("/inicio/")
def inicio():
    """
    Tela inicial após a autenticação.

    CT007 — FP, passo 6: disponibilizar somente as funcionalidades
    configuradas para o perfil selecionado.
    """

    usuario_id = session.get("usuario_id")
    perfil_id = session.get("perfil_ativo")
    token_version = session.get("token_version")

    if not usuario_id or not perfil_id:
        session.clear()
        return redirect(url_for("autenticacao.login"))

    contexto = obter_contexto_sessao(
        usuario_id,
        perfil_id,
        token_version,
    )

    # Uma sessão com token desatualizado ou perfil inválido não pode acessar
    # a aplicação.
    if contexto is None:
        session.clear()
        return redirect(url_for("autenticacao.login"))

    funcionalidades = listar_funcionalidades_perfil(
        contexto["perfil"]
    )

    return render_template(
        "inicio.html",
        usuario=contexto["usuario"],
        perfil=contexto["perfil"],
        funcionalidades=funcionalidades,
    )