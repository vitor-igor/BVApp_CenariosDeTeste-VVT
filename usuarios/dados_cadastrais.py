import json
import os
import re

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


dados_cadastrais_bp = Blueprint(
    "dados_cadastrais",
    __name__,
    template_folder="templates",
)


def _caminho(nome_arquivo):
    return Path(current_app.config["DATA_DIR"]) / nome_arquivo


def _ler_json(nome_arquivo):
    caminho = _caminho(nome_arquivo)

    if not caminho.exists():
        return []

    with caminho.open("r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


def _normalizar_cpf(cpf):
    """Remove caracteres de formatação do CPF."""
    return re.sub(r"\D", "", str(cpf or ""))


def _email_valido(email):
    return bool(
        re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
    )


def _registro_ativo(registro):
    return (
        str(registro.get("status", "")).upper() == "ATIVO"
        and not registro.get("excluido", False)
    )


def _obter_usuario_autenticado():
    """
    Recupera e valida o usuário da sessão.

    Verifica também token_version, impedindo que uma sessão
    invalidada pelo CT004 ou CT009 continue sendo utilizada.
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

    try:
        versao_atual = int(usuario.get("token_version", 0))
        versao_sessao = int(session.get("token_version", 0))
    except (TypeError, ValueError):
        session.clear()
        return None

    if versao_atual != versao_sessao:
        session.clear()
        return None

    return usuario


def _obter_cooperado_associado(usuario, cooperados):
    """
    Localiza o cooperado já associado ao usuário.

    Considera tanto o vínculo cooperado_id do usuário quanto
    o vínculo inverso usuario_id do cooperado.
    """
    usuario_id = str(usuario.get("id"))
    cooperado_id = usuario.get("cooperado_id")

    if cooperado_id:
        cooperado = next(
            (
                item
                for item in cooperados
                if str(item.get("id")) == str(cooperado_id)
            ),
            None,
        )

        if cooperado:
            return cooperado

    return next(
        (
            item
            for item in cooperados
            if str(item.get("usuario_id") or "") == usuario_id
        ),
        None,
    )


def _persistir_jsons(atualizacoes):
    """
    Persiste um ou mais arquivos JSON.

    Prepara os arquivos temporários antes de substituir os originais.
    Se ocorrer erro durante a substituição, tenta restaurar os
    conteúdos anteriores.
    """
    originais = {}
    temporarios = {}

    try:
        # Guarda o conteúdo anterior para permitir restauração.
        for caminho, dados in atualizacoes.items():
            caminho.parent.mkdir(parents=True, exist_ok=True)

            if caminho.exists():
                originais[caminho] = caminho.read_bytes()
            else:
                originais[caminho] = None

            temporario = caminho.with_name(caminho.name + ".tmp")

            with temporario.open("w", encoding="utf-8") as arquivo:
                json.dump(
                    dados,
                    arquivo,
                    ensure_ascii=False,
                    indent=4,
                )

            temporarios[caminho] = temporario

        # Só substitui os originais depois que todos os temporários
        # foram gravados com sucesso.
        substituidos = []

        try:
            for caminho, temporario in temporarios.items():
                os.replace(temporario, caminho)
                substituidos.append(caminho)

        except OSError:
            # Restaura os arquivos que já tinham sido substituídos.
            for caminho in substituidos:
                conteudo_anterior = originais[caminho]

                if conteudo_anterior is None:
                    caminho.unlink(missing_ok=True)
                else:
                    caminho.write_bytes(conteudo_anterior)

            raise

    finally:
        for temporario in temporarios.values():
            temporario.unlink(missing_ok=True)


def _renderizar_formulario(usuario, cooperado, erro=None, dados=None):
    dados = dados or {}

    return render_template(
        "dados_cadastrais.html",
        usuario=usuario,
        cooperado=cooperado,
        possui_cooperado=cooperado is not None,
        erro=erro,
        sucesso=request.args.get("sucesso") == "1",
        nome_formulario=dados.get("nome", usuario.get("nome", "")),
        email_formulario=dados.get("email", usuario.get("email", "")),
    )


@dados_cadastrais_bp.route("/meus-dados/", methods=["GET", "POST"])
@exigir_perfis(funcionalidade="rf02027-meus-dados")
def atualizar_proprios_dados():
    """
    Permite ao usuário atualizar nome, e-mail e associação opcional.

    CT005 — FP:
    1. O usuário acessa a atualização dos próprios dados.
    2. O sistema apresenta nome, e-mail e opção de CPF quando aplicável.
    3. O usuário altera nome e e-mail.
    4. O usuário informa CPF de cooperado disponível.
    5. Confirma a atualização.
    6. O sistema valida os dados.
    7. Atualiza os dados e associa o cooperado.
    8. Apresenta sucesso.
    9. O usuário consulta os dados atualizados.
    """
    usuario_sessao = _obter_usuario_autenticado()

    if usuario_sessao is None:
        return redirect("/login/")

    usuarios = _ler_json("usuarios.json")
    cooperados = _ler_json("cooperados.json")

    usuario_id = str(session.get("usuario_id"))

    usuario = next(
        (
            item
            for item in usuarios
            if str(item.get("id")) == usuario_id
        ),
        None,
    )

    if usuario is None:
        session.clear()
        return redirect("/login/")

    cooperado_atual = _obter_cooperado_associado(usuario, cooperados)

    if request.method == "GET":
        return _renderizar_formulario(
            usuario,
            cooperado_atual,
        )

    nome = request.form.get("nome", "").strip()
    email = request.form.get("email", "").strip()
    cpf_informado = request.form.get("cpf", "").strip()
    cpf = _normalizar_cpf(cpf_informado)

    # CT005 — RN1:
    # Nome e e-mail devem permanecer preenchidos.
    if not nome or not email:
        return _renderizar_formulario(
            usuario,
            cooperado_atual,
            erro="Nome e e-mail são obrigatórios.",
            dados={"nome": nome, "email": email},
        )

    if not _email_valido(email):
        return _renderizar_formulario(
            usuario,
            cooperado_atual,
            erro="Informe um endereço de e-mail válido.",
            dados={"nome": nome, "email": email},
        )

    # CT005 — RN2:
    # O e-mail deve ser único, desconsiderando a própria conta.
    email_duplicado = any(
        str(outro.get("id")) != usuario_id
        and str(outro.get("email", "")).strip().casefold()
        == email.casefold()
        and not outro.get("excluido", False)
        for outro in usuarios
    )

    if email_duplicado:
        return _renderizar_formulario(
            usuario,
            cooperado_atual,
            erro="Este e-mail já está associado a outra conta.",
            dados={"nome": nome, "email": email},
        )

    # CT005 — A4 / RN4:
    # Uma associação existente não pode ser substituída.
    if cooperado_atual is not None and cpf:
        cpf_atual = _normalizar_cpf(
            cooperado_atual.get("cpf", usuario.get("cpf", ""))
        )

        if cpf != cpf_atual:
            return _renderizar_formulario(
                usuario,
                cooperado_atual,
                erro="A associação existente com cooperado não pode ser substituída.",
                dados={"nome": nome, "email": email},
            )

    cooperado_para_associar = None

    # CT005 — RN2:
    # CPF é opcional somente se ainda não existe associação.
    # Quando informado, precisa corresponder a cooperado disponível.
    if cooperado_atual is None and cpf:
        if len(cpf) != 11:
            return _renderizar_formulario(
                usuario,
                cooperado_atual,
                erro="Informe um CPF válido.",
                dados={"nome": nome, "email": email},
            )

        cooperado_para_associar = next(
            (
                item
                for item in cooperados
                if _normalizar_cpf(item.get("cpf")) == cpf
            ),
            None,
        )

        # CT005 — A3:
        # CPF inexistente deve ser recusado.
        if cooperado_para_associar is None:
            return _renderizar_formulario(
                usuario,
                cooperado_atual,
                erro="Não foi encontrado um cooperado com esse CPF.",
                dados={"nome": nome, "email": email},
            )

        # CT005 — RN2 / A3:
        # Só permite cooperado ativo, não excluído e ainda disponível.
        outro_usuario = cooperado_para_associar.get("usuario_id")

        disponivel = (
            _registro_ativo(cooperado_para_associar)
            and (
                outro_usuario is None
                or str(outro_usuario).strip() == ""
                or str(outro_usuario) == usuario_id
            )
        )

        if not disponivel:
            return _renderizar_formulario(
                usuario,
                cooperado_atual,
                erro="Este cooperado não está disponível para associação.",
                dados={"nome": nome, "email": email},
            )
    usuario_original = dict(usuario)

    cooperado_original = (
        dict(cooperado_para_associar)
        if cooperado_para_associar is not None
        else None
    )

    # Todas as validações foram concluídas.
    # Agora atualiza os dados do próprio usuário.

    usuario["nome"] = nome
    usuario["email"] = email

    atualizacoes = {
        _caminho("usuarios.json"): usuarios,
    }

    if cooperado_para_associar is not None:
        # CT005 — FP, passo 7:
        # Cria o vínculo nos dois sentidos.
        cooperado_para_associar["usuario_id"] = usuario_id

        usuario["cooperado_id"] = cooperado_para_associar["id"]
        usuario["cpf"] = _normalizar_cpf(
            cooperado_para_associar.get("cpf")
        )

        atualizacoes[_caminho("cooperados.json")] = cooperados

    try:
        _persistir_jsons(atualizacoes)
    except OSError:
        # CT005 — RN3:
        # Em caso de falha, os dados anteriores devem ser preservados.
        usuario.clear()
        usuario.update(usuario_original)

        if cooperado_para_associar is not None and cooperado_original is not None:
            cooperado_para_associar.clear()
            cooperado_para_associar.update(cooperado_original)
        return _renderizar_formulario(
            usuario,
            cooperado_atual,
            erro="Não foi possível salvar os dados. Tente novamente.",
            dados={"nome": nome, "email": email},
        )

    # CT005 — FP, passos 8 e 9:
    # Redireciona para consultar os dados já atualizados.
    return redirect(
        url_for("dados_cadastrais.atualizar_proprios_dados", sucesso=1)
    )
