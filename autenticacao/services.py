import json
from pathlib import Path

from flask import current_app
from werkzeug.security import check_password_hash


def _caminho_arquivo(nome):
    """Retorna o caminho de um arquivo dentro do diretório de dados."""
    return Path(current_app.config["DATA_DIR"]) / nome


def _ler_lista(nome, chave):
    """Lê uma lista JSON, aceitando tanto arquivos em formato de lista quanto de objeto."""
    caminho = _caminho_arquivo(nome)

    if not caminho.exists():
        return []

    with caminho.open("r", encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    if isinstance(dados, list):
        return dados

    if isinstance(dados, dict):
        return dados.get(chave, [])

    return []


def _esta_ativo(registro):
    """Verifica se um usuário ou perfil está ativo e não foi excluído."""
    if not isinstance(registro, dict):
        return False

    status = str(registro.get("status", "")).upper()

    return status == "ATIVO" and not registro.get("excluido", False)


def _obter_ids_perfis(usuario):
    """Obtém os identificadores dos perfis associados ao usuário."""
    perfis = usuario.get("perfis", [])

    if not isinstance(perfis, list):
        return []

    ids = []

    for perfil in perfis:
        if isinstance(perfil, dict):
            identificador = perfil.get("id")
        else:
            identificador = perfil

        if identificador is not None:
            ids.append(str(identificador))

    return ids


def _verificar_senha(usuario, senha_informada):
    """Compara a senha informada com o hash armazenado."""
    senha_armazenada = (
        usuario.get("senha_hash")
        or usuario.get("password_hash")
        or usuario.get("senha")
        or usuario.get("password")
    )

    if not senha_armazenada:
        return False

    try:
        return check_password_hash(senha_armazenada, senha_informada)
    except (ValueError, TypeError):
        return False


def autenticar_usuario(email, senha, perfil_id):
    """
    Valida as credenciais, a situação da conta e o perfil selecionado.

    Retorna os dados do usuário e do perfil quando a autenticação é válida.
    Retorna None quando qualquer validação falha.
    """
    usuarios = _ler_lista("usuarios.json", "usuarios")
    perfis = _ler_lista("perfis.json", "perfis")

    email = (email or "").strip().lower()
    perfil_id = str(perfil_id or "")

    usuario = next(
        (
            item
            for item in usuarios
            if isinstance(item, dict)
            and str(item.get("email", "")).strip().lower() == email
        ),
        None,
    )

    # CT007 — FP, passo 5: verificar as credenciais e a situação da conta.
    if not usuario or not _esta_ativo(usuario):
        return None

    if not _verificar_senha(usuario, senha or ""):
        return None

    # CT007 — FP, passos 3 e 5; RN2: o perfil precisa estar associado
    # à conta e também precisa estar ativo.
    perfis_associados = _obter_ids_perfis(usuario)

    if perfil_id not in perfis_associados:
        return None

    perfil = next(
        (
            item
            for item in perfis
            if isinstance(item, dict)
            and str(item.get("id")) == perfil_id
        ),
        None,
    )

    if not perfil or not _esta_ativo(perfil):
        return None

    return {
        "usuario": usuario,
        "perfil": perfil,
    }


def obter_contexto_sessao(usuario_id, perfil_id, token_version):
    """
    Valida uma sessão existente.

    A versão do token armazenada na sessão precisa corresponder à versão
    atual do usuário. Assim, sessões anteriores à alteração de perfis
    deixam de ser aceitas.
    """
    usuarios = _ler_lista("usuarios.json", "usuarios")
    perfis = _ler_lista("perfis.json", "perfis")

    usuario = next(
        (
            item
            for item in usuarios
            if isinstance(item, dict)
            and str(item.get("id")) == str(usuario_id)
        ),
        None,
    )

    if not usuario or not _esta_ativo(usuario):
        return None

    # CT004 — FP: rejeitar sessões antigas após alteração dos perfis associados.
    versao_atual = int(usuario.get("token_version", 0))

    try:
        versao_sessao = int(token_version)
    except (TypeError, ValueError):
        return None

    if versao_atual != versao_sessao:
        return None

    # O perfil ativo também precisa continuar associado e ativo.
    if str(perfil_id) not in _obter_ids_perfis(usuario):
        return None

    perfil = next(
        (
            item
            for item in perfis
            if isinstance(item, dict)
            and str(item.get("id")) == str(perfil_id)
        ),
        None,
    )

    if not perfil or not _esta_ativo(perfil):
        return None

    return {
        "usuario": usuario,
        "perfil": perfil,
    }


def listar_funcionalidades_perfil(perfil):
    """Retorna somente as funcionalidades configuradas para o perfil."""
    catalogo = _ler_lista("funcionalidades.json", "funcionalidades")
    ids_configurados = perfil.get("funcionalidades", [])

    if not isinstance(ids_configurados, list):
        return []

    ids_configurados = {str(item) for item in ids_configurados}

    funcionalidades = []

    for funcionalidade in catalogo:
        if not isinstance(funcionalidade, dict):
            continue

        identificador = str(funcionalidade.get("id"))

        if identificador in ids_configurados:
            funcionalidades.append(funcionalidade)

    return funcionalidades


def listar_perfis_ativos():
    """Retorna os perfis ativos para preencher a seleção da tela de login."""
    perfis = _ler_lista("perfis.json", "perfis")

    return [
        perfil
        for perfil in perfis
        if _esta_ativo(perfil)
    ]
