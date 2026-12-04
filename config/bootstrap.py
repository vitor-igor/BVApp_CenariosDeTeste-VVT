"""Local-only command for creating the first Administrator account."""

import getpass
import sys
import unicodedata
from pathlib import Path

from flask import Flask

from config.settings import Config


ADMINISTRATOR_ROLE = "Administrador do sistema"
ADMINISTRATOR_DESCRIPTION = "Perfil inicial de administração do BVApp."
ADMINISTRATOR_FEATURES = [
    "rf02025-gestao-usuarios",
    "rf02026-perfis-associados",
    "rf02013-gestao-perfis",
    "rf02014-configurar-funcionalidades",
    "rf02027-meus-dados",
    "rf02028-alterar-senha",
    "rf02029-meu-painel",
]


class BootstrapError(ValueError):
    """Raised when the initial administrator cannot be created safely."""


def _normalizar(texto):
    texto = str(texto or "").strip().casefold()
    return "".join(
        caractere
        for caractere in unicodedata.normalize("NFD", texto)
        if unicodedata.category(caractere) != "Mn"
    )


def bootstrap_admin(nome, email, senha, confirmacao, data_dir=None):
    """Create the initial admin profile and account using application services."""
    nome = str(nome or "").strip()
    email = str(email or "").strip().lower()
    senha = str(senha or "")
    confirmacao = str(confirmacao or "")

    if not nome:
        raise BootstrapError("O nome é obrigatório.")
    if not email:
        raise BootstrapError("O e-mail é obrigatório.")
    if not senha:
        raise BootstrapError("A senha é obrigatória.")
    if senha != confirmacao:
        raise BootstrapError("A confirmação da senha não corresponde.")

    diretorio = Path(data_dir or Config.DATA_DIR).resolve()
    diretorio.mkdir(parents=True, exist_ok=True)
    arquivo_lock = diretorio / ".bootstrap-admin.lock"
    try:
        descritor = arquivo_lock.open("x", encoding="utf-8")
    except FileExistsError as erro:
        raise BootstrapError(
            "Já existe uma inicialização administrativa em andamento."
        ) from erro

    try:
        descritor.write("bootstrap local em andamento\n")
        descritor.close()

        app = Flask("bvapp-bootstrap")
        app.config.update(TESTING=True, DATA_DIR=diretorio)

        from perfis import repository as perfis_repository
        from perfis import services as perfis_services
        from usuarios import repository as usuarios_repository
        from usuarios import services as usuarios_services

        with app.app_context():
            if not usuarios_services._email_valido(email):
                raise BootstrapError("O e-mail informado é inválido.")
            if not usuarios_services._senha_valida(senha):
                raise BootstrapError(
                    "A senha deve possuir pelo menos 8 caracteres, "
                    "incluindo letras, números e caracteres especiais."
                )

            perfis_anteriores = perfis_repository.listar()
            usuarios_anteriores = usuarios_repository.listar_usuarios()
            papeis_admin = [
                perfil
                for perfil in perfis_anteriores
                if _normalizar(perfil.get("nome"))
                == _normalizar(ADMINISTRATOR_ROLE)
            ]

            if len(papeis_admin) > 1:
                raise BootstrapError(
                    "Há mais de um perfil Administrador do sistema; "
                    "revise os dados antes do bootstrap."
                )

            perfil_admin = papeis_admin[0] if papeis_admin else None
            if perfil_admin is not None:
                perfil_id = str(perfil_admin.get("id"))
                if any(
                    perfil_id in {
                        str(item.get("id") if isinstance(item, dict) else item)
                        for item in usuario.get("perfis", [])
                    }
                    for usuario in usuarios_anteriores
                    if isinstance(usuario, dict)
                ):
                    raise BootstrapError(
                        "O Administrador do sistema já está inicializado."
                    )
                if (
                    str(perfil_admin.get("status", "")).upper() != "ATIVO"
                    or perfil_admin.get("excluido", False)
                ):
                    raise BootstrapError(
                        "O perfil Administrador do sistema existente não está ativo."
                    )

            perfil_criado = perfil_admin is None
            if perfil_criado:
                sucesso, mensagem = perfis_services.cadastrar_perfil({
                    "nome": ADMINISTRATOR_ROLE,
                    "descricao": ADMINISTRATOR_DESCRIPTION,
                    "status": "ATIVO",
                })
                if not sucesso:
                    raise BootstrapError(mensagem)
                perfil_admin = next(
                    perfil
                    for perfil in perfis_repository.listar()
                    if _normalizar(perfil.get("nome"))
                    == _normalizar(ADMINISTRATOR_ROLE)
                )

            perfil_admin["funcionalidades"] = list(ADMINISTRATOR_FEATURES)
            perfis_com_admin = [
                perfil_admin if str(perfil.get("id")) == str(perfil_admin["id"]) else perfil
                for perfil in perfis_repository.listar()
            ]
            perfis_repository.salvar(perfis_com_admin)

            sucesso, mensagem = usuarios_services.cadastrar_usuario({
                "nome": nome,
                "email": email,
                "senha": senha,
                "perfis": [str(perfil_admin["id"])],
            })
            if not sucesso:
                if perfil_criado:
                    perfis_repository.salvar(perfis_anteriores)
                raise BootstrapError(mensagem)

            return next(
                usuario
                for usuario in usuarios_repository.listar_usuarios()
                if usuario.get("email", "").strip().lower() == email
            )
    except Exception:
        # If profile creation succeeded but user persistence raised, remove only
        # the new profile. Existing records are never overwritten by fixtures.
        if "perfil_criado" in locals() and perfil_criado:
            try:
                with app.app_context():
                    perfis_repository.salvar(perfis_anteriores)
            except Exception:
                pass
        raise
    finally:
        try:
            descritor.close()
        except Exception:
            pass
        arquivo_lock.unlink(missing_ok=True)


def main():
    print("Inicialização local do primeiro Administrador do sistema")
    try:
        nome = input("Nome: ")
        email = input("E-mail: ")
        senha = getpass.getpass("Senha (entrada oculta): ")
        confirmacao = getpass.getpass("Confirme a senha: ")
        usuario = bootstrap_admin(nome, email, senha, confirmacao)
    except (BootstrapError, OSError) as erro:
        print(f"Bootstrap não concluído: {erro}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nBootstrap cancelado.", file=sys.stderr)
        return 130

    print(f"Administrador inicial criado para {usuario['email']}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
