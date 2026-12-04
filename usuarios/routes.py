from flask import (
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from . import usuarios_bp
from . import services
from autenticacao.authorization import exigir_perfis


@usuarios_bp.route("/novo/", methods=["GET", "POST"])
@exigir_perfis("Administrador do sistema", "Gestor", funcionalidade="rf02025-gestao-usuarios")
def pagina_novo_usuario():
    perfis = services.listar_perfis_ativos()

    if request.method == "POST":
        dados = {
            "nome": request.form.get("nome", ""),
            "email": request.form.get("email", ""),
            "senha": request.form.get("senha", ""),
            "cpf": request.form.get("cpf", ""),
            "status": request.form.get("status", ""),
            "perfis": request.form.getlist("perfis"),
        }

        sucesso, mensagem = services.cadastrar_usuario(dados)

        if sucesso:
            flash(mensagem, "sucesso")
            return redirect(url_for("usuarios.pagina_novo_usuario"))

        return (
            render_template(
                "usuarios/cadastro.html",
                perfis=perfis,
                erro=mensagem,
            ),
            400,
        )

    return render_template(
        "usuarios/cadastro.html",
        perfis=perfis,
        erro=None,
    )


@usuarios_bp.get("/")
@exigir_perfis("Administrador do sistema", "Gestor", funcionalidade="rf02025-gestao-usuarios")
def consultar_usuarios():
    termo = request.args.get("q", "")
    status = request.args.get("status", "")
    cooperado = request.args.get("cooperado", "")
    perfil = request.args.get("perfil", "")
    ordenar_por = request.args.get("ordenar_por", "")
    ordem = request.args.get("ordem", "asc")
    usuarios = services.pesquisar_usuarios(
        termo,
        status=status,
        cooperado=cooperado,
        perfil=perfil,
        ordenar_por=ordenar_por,
        ordem=ordem,
    )

    return render_template(
        "usuarios/lista.html",
        usuarios=usuarios,
        termo=termo,
        status=status,
        cooperado=cooperado,
        perfil=perfil,
        ordenar_por=ordenar_por,
        ordem=ordem,
        perfis=services.listar_perfis(),
    )


@usuarios_bp.route("/<usuario_id>/editar/", methods=["GET", "POST"])
@exigir_perfis("Administrador do sistema", "Gestor", funcionalidade="rf02025-gestao-usuarios")
def editar_usuario(usuario_id):
    usuario = services.obter_usuario(usuario_id)

    if usuario is None:
        abort(404)

    if request.method == "POST":
        dados = {
            "nome": request.form.get("nome", ""),
            "email": request.form.get("email", ""),
        }

        sucesso, mensagem = services.atualizar_usuario(usuario_id, dados)

        if sucesso:
            flash(mensagem, "sucesso")
            return redirect(url_for("usuarios.consultar_usuarios"))

        return (
            render_template(
                "usuarios/editar.html",
                usuario=usuario,
                erro=mensagem,
            ),
            400,
        )

    return render_template(
        "usuarios/editar.html",
        usuario=usuario,
        erro=None,
    )


@usuarios_bp.post("/<usuario_id>/status/")
@exigir_perfis("Administrador do sistema", "Gestor", funcionalidade="rf02025-gestao-usuarios")
def alterar_status(usuario_id):
    status = request.form.get("status", "")
    sucesso, mensagem = services.alterar_status_usuario(
        usuario_id,
        status,
    )

    if not sucesso:
        abort(400, description=mensagem)

    flash(mensagem, "sucesso")
    return redirect(url_for("usuarios.consultar_usuarios"))


@usuarios_bp.post("/<usuario_id>/excluir/")
@exigir_perfis("Administrador do sistema", "Gestor", funcionalidade="rf02025-gestao-usuarios")
def excluir(usuario_id):
    sucesso, mensagem = services.excluir_usuario(usuario_id)

    if not sucesso:
        abort(404, description=mensagem)

    flash(mensagem, "sucesso")
    return redirect(url_for("usuarios.consultar_usuarios"))


@usuarios_bp.route("/<usuario_id>/perfis/", methods=["GET", "POST"])
@exigir_perfis("Administrador do sistema", "Gestor", funcionalidade="rf02026-perfis-associados")
def gerenciar_perfis_usuario(usuario_id):
    usuario = services.obter_usuario(usuario_id)

    if usuario is None:
        abort(404)

    perfis = services.listar_perfis_ativos()

    if request.method == "POST":
        selecionados = request.form.getlist("perfis")
        perfil_ativo = next(
            (p for p in services.listar_perfis_ativos()
             if str(p.get("id")) == str(session.get("perfil_ativo"))),
            None,
        )
        if (
            perfil_ativo
            and perfil_ativo.get("nome", "").strip().casefold() == "gestor"
            and any(
                p.get("nome", "").strip().casefold() == "administrador do sistema"
                and str(p.get("id")) in {str(value) for value in selecionados}
                for p in perfis
            )
        ):
            abort(403)

        try:
            sucesso, mensagem = services.substituir_perfis_usuario(
                usuario_id,
                selecionados,
            )
        except services.FalhaPersistenciaPerfis:
            return (
                render_template(
                    "usuarios/perfis.html",
                    usuario=usuario,
                    perfis=perfis,
                    selecionados=selecionados,
                    erro="Não foi possível salvar os perfis associados.",
                ),
                500,
            )

        if sucesso:
            flash(mensagem, "sucesso")
            return redirect(
                url_for(
                    "usuarios.gerenciar_perfis_usuario",
                    usuario_id=usuario_id,
                )
            )

        return (
            render_template(
                "usuarios/perfis.html",
                usuario=usuario,
                perfis=perfis,
                selecionados=selecionados,
                erro=mensagem,
            ),
            400,
        )

    return render_template(
        "usuarios/perfis.html",
        usuario=usuario,
        perfis=perfis,
        selecionados=usuario.get("perfis", []),
        erro=None,
    )
