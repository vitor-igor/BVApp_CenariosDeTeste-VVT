from flask import (
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from . import perfis_bp
from . import services
from autenticacao.authorization import exigir_perfis


@perfis_bp.route("/novo/", methods=["GET", "POST"])
@exigir_perfis("Administrador do sistema", funcionalidade="rf02013-gestao-perfis")
def novo_perfil():
    if request.method == "POST":
        dados = {
            "nome": request.form.get("nome", ""),
            "descricao": request.form.get("descricao", ""),
            "status": request.form.get("status", ""),
        }

        sucesso, mensagem = services.cadastrar_perfil(dados)

        if sucesso:
            flash(mensagem, "sucesso")
            return redirect(url_for("perfis.consultar_perfis"))

        return (
            render_template(
                "perfis/cadastro.html",
                erro=mensagem,
            ),
            400,
        )

    return render_template("perfis/cadastro.html", erro=None)


@perfis_bp.get("/")
@exigir_perfis("Administrador do sistema", funcionalidade="rf02013-gestao-perfis")
def consultar_perfis():
    termo = request.args.get("q", "")
    perfis = services.pesquisar_perfis(termo)

    return render_template(
        "perfis/lista.html",
        perfis=perfis,
        termo=termo,
    )


@perfis_bp.route("/<perfil_id>/editar/", methods=["GET", "POST"])
@exigir_perfis("Administrador do sistema", funcionalidade="rf02013-gestao-perfis")
def editar_perfil(perfil_id):
    perfil = services.obter_perfil(perfil_id)

    if perfil is None:
        abort(404)

    if request.method == "POST":
        dados = {
            "nome": request.form.get("nome", ""),
            "descricao": request.form.get("descricao", ""),
            "status": request.form.get("status", ""),
        }

        sucesso, mensagem = services.atualizar_perfil(
            perfil_id,
            dados,
        )

        if sucesso:
            flash(mensagem, "sucesso")
            return redirect(url_for("perfis.consultar_perfis"))

        return (
            render_template(
                "perfis/editar.html",
                perfil=perfil,
                erro=mensagem,
            ),
            400,
        )

    return render_template(
        "perfis/editar.html",
        perfil=perfil,
        erro=None,
    )


@perfis_bp.post("/<perfil_id>/excluir/")
@exigir_perfis("Administrador do sistema", funcionalidade="rf02013-gestao-perfis")
def excluir_perfil_rota(perfil_id):
    sucesso, mensagem = services.excluir_perfil(perfil_id)

    if not sucesso:
        if mensagem == "Perfil não encontrado.":
            abort(404)
        abort(400, description=mensagem)

    flash(mensagem, "sucesso")
    return redirect(url_for("perfis.consultar_perfis"))


@perfis_bp.get("/configurar-funcionalidades/")
@exigir_perfis(
    "Administrador do sistema",
    funcionalidade="rf02014-configurar-funcionalidades",
)
def selecionar_perfil_funcionalidades():
    return render_template(
        "perfis/selecionar_funcionalidades.html",
        perfis=services.listar_perfis(),
    )


@perfis_bp.route(
    "/<perfil_id>/funcionalidades/",
    methods=["GET", "POST"],
)
@exigir_perfis("Administrador do sistema", funcionalidade="rf02014-configurar-funcionalidades")
def configurar_funcionalidades(perfil_id):
    configuracao = services.obter_configuracao_funcionalidades(
        perfil_id
    )

    if configuracao is None:
        abort(404)

    perfil, funcionalidades, selecionadas = configuracao

    if request.method == "POST":
        novas_selecionadas = request.form.getlist("funcionalidades")

        try:
            sucesso, mensagem = services.salvar_funcionalidades(
                perfil_id,
                novas_selecionadas,
            )
        except services.FalhaPersistenciaFuncionalidades:
            return (
                render_template(
                    "perfis/funcionalidades.html",
                    perfil=perfil,
                    funcionalidades=funcionalidades,
                    selecionadas=selecionadas,
                    erro="Não foi possível salvar a configuração. "
                         "A seleção anterior foi preservada.",
                ),
                500,
            )

        if sucesso:
            flash(mensagem, "sucesso")
            return redirect(
                url_for(
                    "perfis.configurar_funcionalidades",
                    perfil_id=perfil_id,
                )
            )

        return (
            render_template(
                "perfis/funcionalidades.html",
                perfil=perfil,
                funcionalidades=funcionalidades,
                selecionadas=selecionadas,
                erro=mensagem,
            ),
            400,
        )

    return render_template(
        "perfis/funcionalidades.html",
        perfil=perfil,
        funcionalidades=funcionalidades,
        selecionadas=selecionadas,
        erro=None,
    )
