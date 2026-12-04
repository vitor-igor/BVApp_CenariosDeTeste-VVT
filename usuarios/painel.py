import json
import unicodedata
from pathlib import Path

from flask import Blueprint, current_app, redirect, render_template, session


painel_bp = Blueprint(
    "painel_usuario",
    __name__,
    template_folder="templates",
)

from autenticacao.authorization import exigir_perfis


def _ler_registros(nome_arquivo):
    """Lê um arquivo JSON da pasta de dados da aplicação."""
    caminho = Path(current_app.config["DATA_DIR"]) / nome_arquivo

    if not caminho.exists():
        return []

    with caminho.open("r", encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    if isinstance(dados, list):
        return dados

    if isinstance(dados, dict):
        for chave in ("registros", "dados", "items"):
            if isinstance(dados.get(chave), list):
                return dados[chave]

        return list(dados.values())

    return []


def _registro_ativo(registro):
    if registro.get("excluido", False):
        return False

    if registro.get("ativo") is False:
        return False

    status = registro.get("status")
    if status and str(status).upper() not in ("ATIVO", "ACTIVE"):
        return False

    return True


def _normalizar(texto):
    texto = str(texto or "").strip().lower()
    return "".join(
        caractere
        for caractere in unicodedata.normalize("NFD", texto)
        if unicodedata.category(caractere) != "Mn"
    )


def _buscar_perfil(perfil_id, perfis):
    return next(
        (
            perfil
            for perfil in perfis
            if perfil.get("id") == perfil_id and _registro_ativo(perfil)
        ),
        None,
    )


def _buscar_cooperado(usuario, cooperados):
    """
    Localiza somente o registro de Cooperado associado à conta autenticada.
    Não retorna registros vinculados a outra conta.
    """

    usuario_id = usuario.get("id")
    cooperado_id = usuario.get("cooperado_id")
    cpf = usuario.get("cpf")

    # Primeiro, tenta localizar pela referência direta armazenada na conta.
    if cooperado_id:
        for cooperado in cooperados:
            if cooperado.get("id") != cooperado_id:
                continue

            vinculo_usuario = cooperado.get("usuario_id")

            if vinculo_usuario and vinculo_usuario != usuario_id:
                return None

            if _registro_ativo(cooperado):
                return cooperado

    # Depois, tenta localizar pelo vínculo armazenado no registro Cooperado.
    for cooperado in cooperados:
        if cooperado.get("usuario_id") == usuario_id:
            if _registro_ativo(cooperado):
                return cooperado

    # Como último recurso, tenta relacionar pelo CPF.
    # Um registro vinculado a outra conta nunca será exibido.
    if cpf:
        for cooperado in cooperados:
            if cooperado.get("cpf") != cpf:
                continue

            vinculo_usuario = cooperado.get("usuario_id")

            if vinculo_usuario and vinculo_usuario != usuario_id:
                continue

            if _registro_ativo(cooperado):
                return cooperado

    return None


@painel_bp.route("/painel/", methods=["GET"])
@exigir_perfis(funcionalidade="rf02029-meu-painel")
def painel():
    usuario_id = session.get("usuario_id")
    perfil_id = session.get("perfil_ativo")

    if not usuario_id or not perfil_id:
        return redirect("/login/")

    usuarios = _ler_registros("usuarios.json")
    perfis = _ler_registros("perfis.json")
    cooperados = _ler_registros("cooperados.json")

    usuario = next(
        (
            registro
            for registro in usuarios
            if registro.get("id") == usuario_id
            and _registro_ativo(registro)
        ),
        None,
    )

    if not usuario:
        session.clear()
        return redirect("/login/")

    # Impede o uso de uma sessão invalidada por alteração de token_version.
    versao_sessao = session.get("token_version")
    versao_usuario = usuario.get("token_version", 0)

    if versao_sessao is not None and versao_sessao != versao_usuario:
        session.clear()
        return redirect("/login/")

    # O perfil ativo precisa continuar associado à conta e estar ativo.
    perfis_usuario = usuario.get("perfis", [])

    if perfil_id not in perfis_usuario:
        return redirect("/login/")

    perfil_ativo = _buscar_perfil(perfil_id, perfis)

    if not perfil_ativo:
        return redirect("/login/")

    # Resolve os nomes dos perfis associados à conta.
    nomes_perfis = []

    for id_perfil in perfis_usuario:
        perfil = _buscar_perfil(id_perfil, perfis)

        if perfil:
            nomes_perfis.append(perfil.get("nome", ""))

    nome_perfil_ativo = _normalizar(perfil_ativo.get("nome"))

    tipo_painel = "geral"
    cooperado = None

    if nome_perfil_ativo == "cooperado":
        tipo_painel = "cooperado"
        cooperado = _buscar_cooperado(usuario, cooperados)

    elif "administrador" in nome_perfil_ativo:
        tipo_painel = "administrativo"

    return render_template(
        "painel_usuario.html",
        usuario=usuario,
        perfil_ativo=perfil_ativo,
        nomes_perfis=nomes_perfis,
        tipo_painel=tipo_painel,
        cooperado=cooperado,
    )
