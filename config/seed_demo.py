"""Explicit creation of fictitious local demonstration data."""
import argparse
import json
from pathlib import Path
import uuid

from werkzeug.security import generate_password_hash

SENHA_DEMO = "Demo@2026"
FEATURES = [
    ("rf02025-gestao-usuarios", "Gestão de usuários", "RF02025", "Cadastrar e administrar contas de usuário."),
    ("rf02026-perfis-associados", "Gerenciar perfis associados a uma conta", "RF02026", "Associar perfis às contas."),
    ("rf02013-gestao-perfis", "Gestão de perfis", "RF02013", "Administrar perfis de acesso."),
    ("rf02014-configurar-funcionalidades", "Configurar funcionalidades", "RF02014", "Configurar funcionalidades por perfil."),
    ("rf02027-meus-dados", "Atualizar próprios dados", "RF02027", "Atualizar dados cadastrais próprios."),
    ("rf02028-alterar-senha", "Alterar própria senha", "RF02028", "Alterar a senha da própria conta."),
    ("rf02029-meu-painel", "Visualizar próprio painel", "RF02029", "Acessar o painel da própria conta."),
]
ADMIN = "Administrador do sistema"
ROLES = [ADMIN, "Gestor", "Cooperado", "Visitante", "Financeiro", "Técnico"]
PERSONAL = {"rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"}
MANAGER = PERSONAL | {"rf02025-gestao-usuarios", "rf02026-perfis-associados"}
EMAILS = ["admin@bvapp.test", "gestor@bvapp.test", "cooperado@bvapp.test", "visitante@bvapp.test", "financeiro@bvapp.test", "tecnico@bvapp.test"]


def _id():
    return str(uuid.uuid4())


def _dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def inicializar_demo(data_dir):
    target = Path(data_dir).expanduser().resolve()
    if target.exists() and any(target.iterdir()):
        raise FileExistsError(f"O diretório de demonstração não está vazio: {target}")
    target.mkdir(parents=True, exist_ok=True)
    feature_records = [{"id": fid, "nome": name, "descricao": desc, "requisito": req} for fid, name, req, desc in FEATURES]
    profile_ids = {role: f"demo-{i+1:02d}" for i, role in enumerate(ROLES)}
    profiles = []
    for role in ROLES:
        features = {f["id"] for f in feature_records} if role == ADMIN else MANAGER if role == "Gestor" else PERSONAL
        profiles.append({"id": profile_ids[role], "nome": role, "descricao": f"Perfil fictício de demonstração: {role}.", "status": "ATIVO", "excluido": False, "funcionalidades": sorted(features)})
    users = []
    for i, (role, email) in enumerate(zip(ROLES, EMAILS), start=1):
        users.append({"id": f"demo-user-{i:02d}", "nome": f"Usuário Demonstração {role}", "email": email, "senha_hash": generate_password_hash(SENHA_DEMO), "status": "ATIVO", "perfis": [profile_ids[role]], "token_version": 0, "excluido": False})
    coop_user = users[2]
    cooperado_id = "demo-cooperado-01"
    coop_user.update(cooperado_id=cooperado_id, cpf="12345678901")
    cooperados = [{"id": cooperado_id, "usuario_id": coop_user["id"], "nome": coop_user["nome"], "cpf": "12345678901", "data_nascimento": "1990-05-15", "email": coop_user["email"], "telefone": "(83) 99999-2026", "endereco": {"logradouro": "Rua da Demonstração", "numero": "100", "bairro": "Centro", "cidade": "João Pessoa", "estado": "PB", "cep": "58000-000"}, "cargo": "Cooperado demonstrativo", "usina": "Usina Solar Demonstração", "unidade_consumidora": "UC-DEMO-001", "status": "ATIVO", "excluido": False}]
    for name, data in (("usuarios.json", users), ("perfis.json", profiles), ("funcionalidades.json", feature_records), ("cooperados.json", cooperados)):
        _dump(target / name, data)
    return target


def main():
    parser = argparse.ArgumentParser(description="Cria dados fictícios locais do BVApp.")
    parser.add_argument("--data-dir", required=True, help="Diretório vazio para os dados de demonstração.")
    args = parser.parse_args()
    path = inicializar_demo(args.data_dir)
    print(f"Dados de demonstração criados em {path}. Senha local comum: {SENHA_DEMO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
