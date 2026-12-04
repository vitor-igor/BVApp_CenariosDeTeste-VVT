import re
import uuid

from werkzeug.security import generate_password_hash

from . import repository


def listar_perfis_ativos():
    return [
        perfil
        for perfil in repository.listar_perfis()
        if perfil.get("status", "").upper() == "ATIVO"
    ]


def _email_valido(email):
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email))


def _senha_valida(senha):
    return (
        len(senha) >= 8
        and bool(re.search(r"[A-Za-z]", senha))
        and bool(re.search(r"\d", senha))
        and bool(re.search(r"[^A-Za-z0-9]", senha))
    )


def cadastrar_usuario(dados):
    nome = dados.get("nome", "").strip()
    email = dados.get("email", "").strip().lower()
    senha = dados.get("senha", "")
    cpf = re.sub(r"\D", "", dados.get("cpf", ""))
    status = dados.get("status", "").strip().upper() or "ATIVO"
    perfis_selecionados = list(dict.fromkeys(dados.get("perfis", [])))

    if not nome:
        return False, "O nome é obrigatório."

    if not 3 <= len(nome) <= 100:
        return False, "O nome deve possuir entre 3 e 100 caracteres."

    if not email:
        return False, "O e-mail é obrigatório."

    if not _email_valido(email):
        return False, "O e-mail informado é inválido."

    usuarios = repository.listar_usuarios()

    if any(
        usuario.get("email", "").strip().lower() == email
        for usuario in usuarios
    ):
        return False, "Este e-mail já está cadastrado."

    if not senha:
        return False, "A senha é obrigatória."

    if not _senha_valida(senha):
        return False, (
            "A senha deve possuir pelo menos 8 caracteres, "
            "incluindo letras, números e caracteres especiais."
        )

    if status not in ("ATIVO", "INATIVO"):
        return False, "O status informado é inválido."

    perfis_ativos = {
        str(perfil["id"])
        for perfil in listar_perfis_ativos()
    }

    if not perfis_selecionados:
        return False, "Selecione pelo menos um perfil ativo."

    if not all(
        perfil_id in perfis_ativos
        for perfil_id in perfis_selecionados
    ):
        return False, "Selecione pelo menos um perfil ativo válido."

    cooperado = None

    if cpf:
        cooperados = repository.listar_cooperados()

        cooperado = next(
            (
                item
                for item in cooperados
                if re.sub(r"\D", "", item.get("cpf", "")) == cpf
            ),
            None,
        )

        if cooperado is None:
            return False, "Não existe cooperado cadastrado com o CPF informado."

        ja_vinculado = cooperado.get("usuario_id") is not None or any(
            usuario.get("cooperado_id") == cooperado["id"]
            for usuario in usuarios
        )

        if ja_vinculado:
            return False, "O cooperado informado já possui uma conta vinculada."

        # O nome da conta deve ser o nome registrado para o cooperado.
        nome = cooperado["nome"]

        # A situação do cooperado prevalece sobre o status informado.
        if cooperado.get("status", "").upper() == "INATIVO":
            status = "INATIVO"

    usuario_id = str(uuid.uuid4())

    usuario = {
        "id": usuario_id,
        "nome": nome,
        "email": email,
        "senha_hash": generate_password_hash(senha),
        "status": status,
        "perfis": perfis_selecionados,
        "cpf": cpf or None,
        "cooperado_id": cooperado["id"] if cooperado else None,
        "excluido": False,
    }

    usuarios.append(usuario)
    repository.salvar_usuarios(usuarios)

    if cooperado:
        cooperados = repository.listar_cooperados()
        for item in cooperados:
            if item["id"] == cooperado["id"]:
                item["usuario_id"] = usuario_id
                break

        repository.salvar_cooperados(cooperados)

    return True, "Usuário cadastrado com sucesso."


def listar_usuarios():
    return [
        usuario
        for usuario in repository.listar_usuarios()
        if not usuario.get("excluido", False)
    ]


def pesquisar_usuarios(
    termo="",
    status="",
    cooperado="",
    perfil="",
    ordenar_por="",
    ordem="asc",
):
    usuarios = listar_usuarios()
    termo = termo.strip().casefold()

    if termo:
        usuarios = [
            usuario
            for usuario in usuarios
            if termo in usuario.get("nome", "").casefold()
            or termo in usuario.get("email", "").casefold()
        ]

    status = status.strip().upper()
    if status in {"ATIVO", "INATIVO"}:
        usuarios = [
            usuario
            for usuario in usuarios
            if str(usuario.get("status", "")).upper() == status
        ]

    cooperado = cooperado.strip().lower()
    if cooperado in {"sim", "nao"}:
        possui_cooperado = cooperado == "sim"
        usuarios = [
            usuario
            for usuario in usuarios
            if bool(usuario.get("cooperado_id") or usuario.get("cpf"))
            == possui_cooperado
        ]

    perfil = perfil.strip()
    if perfil:
        usuarios = [
            usuario
            for usuario in usuarios
            if any(
                str(item.get("id") if isinstance(item, dict) else item) == perfil
                for item in usuario.get("perfis", [])
            )
        ]

    if ordenar_por in {"nome", "email"}:
        usuarios = sorted(
            usuarios,
            key=lambda usuario: str(usuario.get(ordenar_por, "")).casefold(),
            reverse=ordem.lower() == "desc",
        )

    return usuarios


def listar_perfis():
    return [
        perfil
        for perfil in repository.listar_perfis()
        if not perfil.get("excluido", False)
    ]


def obter_usuario(usuario_id):
    return next(
        (
            usuario
            for usuario in repository.listar_usuarios()
            if usuario["id"] == usuario_id
            and not usuario.get("excluido", False)
        ),
        None,
    )


def atualizar_usuario(usuario_id, dados):
    usuarios = repository.listar_usuarios()

    usuario = next(
        (
            item for item in usuarios
            if item["id"] == usuario_id
            and not item.get("excluido", False)
        ),
        None,
    )

    if usuario is None:
        return False, "Usuário não encontrado."

    nome = dados.get("nome", "").strip()
    email = dados.get("email", "").strip().lower()

    if not nome:
        return False, "O nome é obrigatório."

    if not 3 <= len(nome) <= 100:
        return False, "O nome deve possuir entre 3 e 100 caracteres."

    if not email:
        return False, "O e-mail é obrigatório."

    if not _email_valido(email):
        return False, "O e-mail informado é inválido."

    duplicado = any(
        outro["id"] != usuario_id
        and outro.get("email", "").strip().lower() == email
        for outro in usuarios
    )

    if duplicado:
        return False, "Este e-mail já pertence a outra conta."

    usuario["nome"] = nome
    usuario["email"] = email

    repository.salvar_usuarios(usuarios)
    return True, "Usuário atualizado com sucesso."


def alterar_status_usuario(usuario_id, status):
    if status not in ("ATIVO", "INATIVO"):
        return False, "Status inválido."

    usuarios = repository.listar_usuarios()

    usuario = next(
        (
            item for item in usuarios
            if item["id"] == usuario_id
            and not item.get("excluido", False)
        ),
        None,
    )

    if usuario is None:
        return False, "Usuário não encontrado."

    usuario["status"] = status
    repository.salvar_usuarios(usuarios)
    return True, "Status atualizado com sucesso."


def excluir_usuario(usuario_id):
    usuarios = repository.listar_usuarios()

    usuario = next(
        (
            item for item in usuarios
            if item["id"] == usuario_id
            and not item.get("excluido", False)
        ),
        None,
    )

    if usuario is None:
        return False, "Usuário não encontrado."

    # Exclusão lógica: preserva o registro.
    usuario["excluido"] = True

    repository.salvar_usuarios(usuarios)
    return True, "Usuário excluído com sucesso."


def listar_perfis_ativos():
    return [
        perfil
        for perfil in repository.listar_perfis()
        if perfil.get("status", "").upper() == "ATIVO"
        and not perfil.get("excluido", False)
    ]


class FalhaPersistenciaPerfis(Exception):
    """Indica falha ao salvar a substituição de perfis."""


def substituir_perfis_usuario(usuario_id, perfis_selecionados):
    usuarios = repository.listar_usuarios()

    indice = next(
        (
            i for i, usuario in enumerate(usuarios)
            if usuario["id"] == usuario_id
            and not usuario.get("excluido", False)
        ),
        None,
    )

    if indice is None:
        return False, "Usuário não encontrado."

    # Remove IDs duplicados sem alterar a ordem da seleção.
    perfis_selecionados = list(dict.fromkeys(perfis_selecionados))

    if not perfis_selecionados:
        return False, "A conta deve possuir pelo menos um perfil ativo."

    perfis_ativos = {
        str(perfil["id"])
        for perfil in repository.listar_perfis()
        if perfil.get("status", "").upper() == "ATIVO"
        and not perfil.get("excluido", False)
    }

    if not all(
        str(perfil_id) in perfis_ativos
        for perfil_id in perfis_selecionados
    ):
        return False, "Somente perfis ativos podem ser associados."

    # Prepara a nova configuração sem alterar o registro original.
    usuarios_atualizados = [
        dict(usuario) for usuario in usuarios
    ]

    usuario_atualizado = usuarios_atualizados[indice]

    usuario_atualizado["perfis"] = [
        str(perfil_id)
        for perfil_id in perfis_selecionados
    ]

    # Incrementa a versão para invalidar autenticações antigas.
    usuario_atualizado["token_version"] = (
        usuario_atualizado.get("token_version", 0) + 1
    )

    try:
        repository.salvar_usuarios(usuarios_atualizados)
    except OSError as erro:
        raise FalhaPersistenciaPerfis(
            "Não foi possível salvar os perfis associados."
        ) from erro

    return True, "Perfis associados atualizados com sucesso."
