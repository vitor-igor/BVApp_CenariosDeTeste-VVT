"""Prepare and run the local BVApp demonstration environment."""
import json
import os
import secrets
import socket
from pathlib import Path

from config import create_app
from config.seed_demo import (
    ADMIN, EMAILS, FEATURES, MANAGER, PERSONAL, ROLES, SENHA_DEMO,
    inicializar_demo,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = PROJECT_ROOT / "database" / "demo"
SECRET_FILENAME = ".secret_key"
REQUIRED_FILES = {
    "usuarios.json", "perfis.json", "funcionalidades.json", "cooperados.json"
}


def _load_list(data_dir, filename):
    path = data_dir / filename
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Dados de demonstração inválidos em {filename}: {exc}") from exc
    if not isinstance(value, list):
        raise ValueError(f"Dados de demonstração inválidos em {filename}: esperado uma lista JSON.")
    return value


def validar_dados(data_dir):
    """Validate the complete demo dataset without modifying any file."""
    missing = sorted(name for name in REQUIRED_FILES if not (data_dir / name).is_file())
    if missing:
        raise ValueError(
            "O diretório de demonstração está incompleto; arquivos ausentes: "
            + ", ".join(missing)
            + f". Nenhum dado foi alterado ({data_dir})."
        )

    usuarios = _load_list(data_dir, "usuarios.json")
    perfis = _load_list(data_dir, "perfis.json")
    funcionalidades = _load_list(data_dir, "funcionalidades.json")
    cooperados = _load_list(data_dir, "cooperados.json")
    expected_feature_ids = {feature[0] for feature in FEATURES}
    profile_by_id = {item.get("id"): item for item in perfis if isinstance(item, dict)}
    profile_names = {item.get("nome") for item in perfis if isinstance(item, dict)}
    feature_ids = {item.get("id") for item in funcionalidades if isinstance(item, dict)}
    user_by_email = {item.get("email"): item for item in usuarios if isinstance(item, dict)}

    valid = (
        len(user_by_email) >= len(EMAILS)
        and set(EMAILS).issubset(user_by_email)
        and len(profile_by_id) >= len(ROLES)
        and set(ROLES).issubset(profile_names)
        and expected_feature_ids.issubset(feature_ids)
        and bool(cooperados)
    )
    if not valid:
        raise ValueError(
            f"Dados de demonstração inconsistentes em {data_dir}: "
            "esperados seis usuários, seis perfis, sete funcionalidades e um cooperado."
        )

    ids_usuarios = set()
    for role, email in zip(ROLES, EMAILS):
        usuario = user_by_email[email]
        if not isinstance(usuario, dict):
            raise ValueError(f"Dados inconsistentes em usuarios.json: conta {email} inválida.")
        associated = usuario.get("perfis")
        profile = next((p for p in perfis if p.get("nome") == role), None)
        hashed = usuario.get("senha_hash", "")
        parts = hashed.split("$", 2) if isinstance(hashed, str) else []
        hash_ok = (
            len(parts) == 3
            and parts[0].startswith(("scrypt:", "pbkdf2:", "argon2:"))
            and bool(parts[1])
            and bool(parts[2])
            and hashed != SENHA_DEMO
        )
        if (
            not usuario.get("id")
            or usuario.get("status") not in ("ATIVO", "INATIVO")
            or not isinstance(usuario.get("token_version"), int)
            or not profile
            or not isinstance(associated, list)
            or profile.get("id") not in associated
            or profile.get("id") not in profile_by_id
            or not hash_ok
        ):
            raise ValueError(f"Dados inconsistentes em usuarios.json: conta {email} inválida.")
        ids_usuarios.add(usuario["id"])

    for profile in perfis:
        assigned = profile.get("funcionalidades") if isinstance(profile, dict) else None
        if not isinstance(assigned, list) or not set(assigned).issubset(feature_ids):
            raise ValueError("Dados inconsistentes em perfis.json: funcionalidades inválidas.")
        role = profile.get("nome")
        expected_assigned = (
            expected_feature_ids if role == ADMIN
            else MANAGER if role == "Gestor"
            else PERSONAL
        )
        if (
            not expected_assigned.issubset(set(assigned))
            or not set(assigned).issubset(feature_ids)
            or profile.get("status") not in ("ATIVO", "INATIVO")
        ):
            raise ValueError(f"Dados inconsistentes em perfis.json: permissões inválidas para {role}.")

    coop_user = user_by_email["cooperado@bvapp.test"]
    cooperado = next(
        (item for item in cooperados if isinstance(item, dict) and item.get("id") == coop_user.get("cooperado_id")),
        None,
    )
    if not isinstance(cooperado, dict):
        raise ValueError("Dados inconsistentes em cooperados.json: registro do Cooperado inválido.")
    endereco = cooperado.get("endereco")
    if (
        not isinstance(cooperado, dict)
        or cooperado.get("usuario_id") != coop_user.get("id")
        or coop_user.get("cooperado_id") != cooperado.get("id")
        or not isinstance(endereco, dict)
        or not all(cooperado.get(field) for field in (
            "nome", "cpf", "data_nascimento", "email", "telefone", "cargo", "usina", "unidade_consumidora"
        ))
        or not all(endereco.get(field) for field in ("logradouro", "numero", "bairro", "cidade", "estado", "cep"))
    ):
        raise ValueError("Dados inconsistentes em cooperados.json: registro do Cooperado incompleto ou sem vínculo.")


def preparar_ambiente(project_root=None):
    """Seed a new empty demo directory, or validate and reuse a complete one."""
    root = Path(project_root).resolve() if project_root else PROJECT_ROOT
    data_dir = (root / "database" / "demo").resolve()
    if not data_dir.exists() or not any(data_dir.iterdir()):
        inicializar_demo(data_dir)
    else:
        validar_dados(data_dir)
    validar_dados(data_dir)
    _ensure_secret(data_dir / SECRET_FILENAME)
    return data_dir


def _ensure_secret(secret_path):
    secret_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(secret_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        try:
            value = secret_path.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeError) as exc:
            raise ValueError(f"Não foi possível ler a chave local {secret_path}: {exc}") from exc
        if len(value) < 32:
            raise ValueError(f"A chave local {secret_path} está vazia ou inválida; nenhum arquivo foi sobrescrito.")
        try:
            secret_path.chmod(0o600)
        except OSError:
            pass
        return value
    else:
        value = secrets.token_urlsafe(48)
        with os.fdopen(descriptor, "w", encoding="utf-8") as secret_file:
            secret_file.write(value + "\n")
        return value


def configurar_variaveis(data_dir):
    os.environ["DATA_DIR"] = str(Path(data_dir).resolve())
    os.environ["SECRET_KEY"] = _ensure_secret(Path(data_dir) / SECRET_FILENAME)


def escolher_porta(host="127.0.0.1", preferida=5000):
    for port in range(preferida, preferida + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind((host, port))
            except OSError:
                continue
            return port
    raise OSError(f"Não há porta livre entre {preferida} e {preferida + 19} em {host}.")


def iniciar_servidor():
    data_dir = preparar_ambiente()
    configurar_variaveis(data_dir)
    port = escolher_porta()
    print(f"BVApp demonstração: http://127.0.0.1:{port}/login/")
    create_app().run(host="127.0.0.1", port=port, debug=False)


def main():
    try:
        iniciar_servidor()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Não foi possível iniciar a demonstração: {exc}") from exc


if __name__ == "__main__":
    main()
