import json

from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    redirect,
    render_template,
    request,
    session,
)


perfil_ativo_bp = Blueprint(
    "perfil_ativo",
    __name__,
    template_folder="templates",
)


def _ler_json(nome_arquivo):
    """Lê um arquivo JSON do diretório de dados da aplicação."""
    diretorio = Path(current_app.config["DATA_DIR"])
    caminho = diretorio / nome_arquivo

    if not caminho.exists():
        return []

    with caminho.open("r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


def _registro_ativo(registro):
    """Verifica se o registro está ativo e não foi excluído logicamente."""
    return (
        str(registro.get("status", "")).upper() == "ATIVO"
        and not registro.get("excluido", False)
    )


def _perfis_ativos_associados(usuario):
    """
    Retorna somente os perfis ativos associados ao usuário.

    CT008 — RN1:
    A lista de seleção deve apresentar apenas perfis ativos
    associados à conta.
    """
    ids_associados = {
        str(perfil_id)
        for perfil_id in usuario.get("perfis", [])
    }

    todos_perfis = _ler_json("perfis.json")

    return [
        perfil
        for perfil in todos_perfis
        if (
            str(perfil.get("id")) in ids_associados
            and _registro_ativo(perfil)
        )
    ]


def _obter_usuario_autenticado():
    """
    Recupera e valida o usuário da sessão atual.

    Também verifica a versão do token da sessão, impedindo que
    uma sessão antiga continue válida após a alteração dos perfis
    associados à conta no CT004.
    """
    usuario_id = session.get("usuario_id")

    if not usuario_id:
        return None

    usuarios = _ler_json("usuarios.json")

    usuario = next(
        (
            item
            for item in usuarios
            if str(item.get("id")) == str(usuario_id)
        ),
        None,
    )

    if usuario is None or not _registro_ativo(usuario):
        session.clear()
        return None

    versao_atual = usuario.get("token_version", 0)
    versao_sessao = session.get("token_version", 0)

    try:
        versoes_compativeis = int(versao_atual) == int(versao_sessao)
    except (TypeError, ValueError):
        versoes_compativeis = False

    if not versoes_compativeis:
        session.clear()
        return None

    perfil_ativo_id = session.get("perfil_ativo")

    perfis_validos = _perfis_ativos_associados(usuario)

    perfil_ativo_valido = any(
        str(perfil.get("id")) == str(perfil_ativo_id)
        for perfil in perfis_validos
    )

    if not perfil_ativo_valido:
        session.clear()
        return None

    return usuario


@perfil_ativo_bp.route("/perfil/ativo/", methods=["GET", "POST"])
def alterar_perfil_ativo():
    """
    Apresenta e altera o perfil ativo da sessão.

    CT008 — FP:
    1. O usuário aciona a opção de alteração do perfil ativo.
    2. O sistema apresenta os perfis ativos associados à conta.
    3. O usuário seleciona outro perfil ativo.
    4. O usuário confirma a troca.
    5. O sistema atualiza o perfil ativo e as funcionalidades.
    6. O sistema encaminha o usuário à página inicial do contexto.
    """
    usuario = _obter_usuario_autenticado()

    if usuario is None:
        return redirect("/login/")

    perfis_disponiveis = _perfis_ativos_associados(usuario)

    if request.method == "POST":
        perfil_id_selecionado = request.form.get("perfil_id", "").strip()

        perfil_selecionado = next(
            (
                perfil
                for perfil in perfis_disponiveis
                if str(perfil.get("id")) == perfil_id_selecionado
            ),
            None,
        )

        if perfil_selecionado is None:
            # CT008 — A1 e A2:
            # Recusar perfil não associado ou inativo.
            # O perfil ativo anterior permanece inalterado.
            return render_template(
                "perfil_ativo.html",
                perfis=perfis_disponiveis,
                perfil_atual=session.get("perfil_ativo"),
                erro="Não foi possível selecionar esse perfil.",
            )

        # CT008 — FP, passo 5:
        # Atualizar o perfil ativo da sessão.
        session["perfil_ativo"] = str(perfil_selecionado.get("id"))

        # CT008 — FP, passos 6 e 7:
        # A página inicial buscará as funcionalidades do novo perfil.
        return redirect("/inicio/")

    return render_template(
        "perfil_ativo.html",
        perfis=perfis_disponiveis,
        perfil_atual=session.get("perfil_ativo"),
        erro=None,
    )
