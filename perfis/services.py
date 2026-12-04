import uuid

from . import repository


def listar_perfis():
    return [
        perfil
        for perfil in repository.listar()
        if not perfil.get("excluido", False)
    ]


def pesquisar_perfis(termo=""):
    perfis = listar_perfis()
    termo = termo.strip().casefold()

    if not termo:
        return perfis

    return [
        perfil
        for perfil in perfis
        if termo in perfil.get("nome", "").casefold()
    ]


def obter_perfil(perfil_id):
    return next(
        (
            perfil
            for perfil in listar_perfis()
            if perfil["id"] == perfil_id
        ),
        None,
    )


def _validar_dados(nome, descricao):
    nome = nome.strip()
    descricao = descricao.strip()

    if not 3 <= len(nome) <= 100:
        return False, "O nome deve possuir entre 3 e 100 caracteres."

    if not 5 <= len(descricao) <= 500:
        return False, "A descrição deve possuir entre 5 e 500 caracteres."

    return True, ""


def cadastrar_perfil(dados):
    nome = dados.get("nome", "").strip()
    descricao = dados.get("descricao", "").strip()
    status = dados.get("status", "").strip().upper() or "ATIVO"

    valido, mensagem = _validar_dados(nome, descricao)

    if not valido:
        return False, mensagem

    if status not in ("ATIVO", "INATIVO"):
        return False, "Status inválido."

    perfis = repository.listar()

    # A unicidade do nome é preservada inclusive entre registros
    # logicamente excluídos.
    duplicado = any(
        perfil.get("nome", "").casefold() == nome.casefold()
        for perfil in perfis
    )

    if duplicado:
        return False, "Já existe um perfil com esse nome."

    perfil = {
        "id": str(uuid.uuid4()),
        "nome": nome,
        "descricao": descricao,
        "status": status,
        "excluido": False,
    }

    perfis.append(perfil)
    repository.salvar(perfis)

    return True, "Perfil cadastrado com sucesso."


def atualizar_perfil(perfil_id, dados):
    perfis = repository.listar()

    perfil = next(
        (
            item
            for item in perfis
            if item["id"] == perfil_id
            and not item.get("excluido", False)
        ),
        None,
    )

    if perfil is None:
        return False, "Perfil não encontrado."

    nome = dados.get("nome", "").strip()
    descricao = dados.get("descricao", "").strip()
    status = dados.get("status", "").strip().upper()

    valido, mensagem = _validar_dados(nome, descricao)

    if not valido:
        return False, mensagem

    if status not in ("ATIVO", "INATIVO"):
        return False, "Status inválido."

    duplicado = any(
        outro["id"] != perfil_id
        and outro.get("nome", "").casefold() == nome.casefold()
        for outro in perfis
    )

    if duplicado:
        return False, "Já existe um perfil com esse nome."

    perfil["nome"] = nome
    perfil["descricao"] = descricao
    perfil["status"] = status

    repository.salvar(perfis)

    return True, "Perfil atualizado com sucesso."


def excluir_perfil(perfil_id):
    perfis = repository.listar()

    perfil = next(
        (
            item
            for item in perfis
            if item["id"] == perfil_id
            and not item.get("excluido", False)
        ),
        None,
    )

    if perfil is None:
        return False, "Perfil não encontrado."

    # CT002 — [A6] / RN6: não excluir perfil ligado a conta ativa.
    from usuarios import repository as usuarios_repository

    perfil_id = str(perfil_id)
    for usuario in usuarios_repository.listar_usuarios():
        if not isinstance(usuario, dict):
            continue
        if usuario.get("excluido", False):
            continue
        if str(usuario.get("status", "")).upper() != "ATIVO":
            continue

        perfis_associados = usuario.get("perfis", [])
        if not isinstance(perfis_associados, list):
            continue
        ids_associados = {
            str(item.get("id") if isinstance(item, dict) else item)
            for item in perfis_associados
        }
        if perfil_id in ids_associados:
            return False, "Não é possível excluir o perfil com vínculo ativo."

    # Exclusão lógica: o registro continua no JSON.
    perfil["excluido"] = True

    repository.salvar(perfis)

    return True, "Perfil excluído com sucesso."


class FalhaPersistenciaFuncionalidades(Exception):
    """Erro ao persistir a configuração de funcionalidades."""


def obter_configuracao_funcionalidades(perfil_id):
    perfil = next(
        (
            item
            for item in repository.listar()
            if item["id"] == perfil_id
            and not item.get("excluido", False)
        ),
        None,
    )

    if perfil is None:
        return None

    funcionalidades = repository.listar_funcionalidades()

    selecionadas = [
        str(item)
        for item in perfil.get("funcionalidades", [])
    ]

    return perfil, funcionalidades, selecionadas


def salvar_funcionalidades(perfil_id, funcionalidades_selecionadas):
    perfis = repository.listar()

    indice = next(
        (
            i
            for i, perfil in enumerate(perfis)
            if perfil["id"] == perfil_id
            and not perfil.get("excluido", False)
        ),
        None,
    )

    if indice is None:
        return False, "Perfil não encontrado."

    catalogo = repository.listar_funcionalidades()

    funcionalidades_existentes = {
        str(funcionalidade["id"])
        for funcionalidade in catalogo
    }

    # Remove repetições e normaliza os identificadores.
    selecionadas = list(dict.fromkeys(
        str(item) for item in funcionalidades_selecionadas
    ))

    # RN3: somente funcionalidades existentes podem ser selecionadas.
    if not all(
        item in funcionalidades_existentes
        for item in selecionadas
    ):
        return False, "A seleção contém funcionalidades inexistentes."

    # Trabalha em uma cópia para preservar a configuração original
    # caso ocorra algum problema durante a persistência.
    perfis_atualizados = [
        dict(perfil)
        for perfil in perfis
    ]

    perfis_atualizados[indice]["funcionalidades"] = selecionadas

    try:
        repository.salvar(perfis_atualizados)
    except OSError as erro:
        raise FalhaPersistenciaFuncionalidades(
            "Não foi possível salvar a configuração de funcionalidades."
        ) from erro

    return True, "Funcionalidades do perfil atualizadas com sucesso."
