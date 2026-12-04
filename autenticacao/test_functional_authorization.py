import json
import tempfile
import unittest
from pathlib import Path

from config import create_app


class AutorizacaoPorFuncionalidadeTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data_dir = Path(self.temp.name)
        self.catalog = [
            {"id": "rf02025-gestao-usuarios", "nome": "Gestão de usuários", "descricao": "Gestão de contas."},
            {"id": "rf02026-perfis-associados", "nome": "Perfis associados", "descricao": "Perfis de contas."},
            {"id": "rf02013-gestao-perfis", "nome": "Gestão de perfis", "descricao": "Perfis."},
            {"id": "rf02014-configurar-funcionalidades", "nome": "Configurar funcionalidades", "descricao": "Funcionalidades."},
            {"id": "rf02027-meus-dados", "nome": "Meus dados", "descricao": "Dados próprios."},
            {"id": "rf02028-alterar-senha", "nome": "Alterar senha", "descricao": "Senha própria."},
            {"id": "rf02029-meu-painel", "nome": "Meu painel", "descricao": "Painel próprio."},
        ]
        self.profiles = [self.profile("admin", "Administrador do sistema", [x["id"] for x in self.catalog]), self.profile("gestor", "Gestor", ["rf02025-gestao-usuarios", "rf02026-perfis-associados", "rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"]), self.profile("coop", "Cooperado", ["rf02025-gestao-usuarios", "rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"])]
        self.users = [{"id": i, "nome": i, "email": f"{i}@example.test", "senha_hash": "unused", "status": "ATIVO", "perfis": [i], "token_version": 0, "excluido": False} for i in ("admin", "gestor", "coop")]
        self.write("usuarios.json", self.users)
        self.write("perfis.json", self.profiles)
        self.write("funcionalidades.json", self.catalog)
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test", "DATA_DIR": str(self.data_dir)})
        self.client = self.app.test_client()

    def write(self, name, data):
        (self.data_dir / name).write_text(json.dumps(data), encoding="utf-8")

    @staticmethod
    def profile(profile_id, name, features):
        return {"id": profile_id, "nome": name, "status": "ATIVO", "excluido": False, "funcionalidades": features}

    def login_session(self, uid):
        with self.client.session_transaction() as session:
            session.update(usuario_id=uid, perfil_ativo=uid, token_version=0)

    def test_admin_feature_required_for_get_and_post(self):
        self.login_session("admin")
        self.assertEqual(self.client.get("/perfis/").status_code, 200)
        profile = next(p for p in self.profiles if p["id"] == "admin")
        profile["funcionalidades"].remove("rf02013-gestao-perfis")
        self.write("perfis.json", self.profiles)
        self.assertEqual(self.client.get("/perfis/").status_code, 403)
        self.assertEqual(self.client.post("/perfis/novo/", data={}).status_code, 403)

    def test_manager_requires_feature_and_is_ineligible_for_profile_management(self):
        self.login_session("gestor")
        self.assertEqual(self.client.get("/usuarios/").status_code, 200)
        self.assertEqual(self.client.get("/perfis/").status_code, 403)
        p = next(p for p in self.profiles if p["id"] == "gestor")
        p["funcionalidades"].remove("rf02025-gestao-usuarios")
        self.write("perfis.json", self.profiles)
        self.assertEqual(self.client.get("/usuarios/").status_code, 403)
        self.assertEqual(self.client.post("/usuarios/novo/", data={}).status_code, 403)

    def test_ineligible_profile_cannot_use_admin_feature_assigned_by_mistake(self):
        self.login_session("coop")
        self.assertEqual(self.client.get("/usuarios/").status_code, 403)
        self.assertEqual(self.client.post("/usuarios/novo/", data={}).status_code, 403)

    def test_manager_cannot_assign_administrator_profile(self):
        self.login_session("gestor")
        response = self.client.post(
            "/usuarios/coop/perfis/",
            data={"perfis": ["admin"]},
        )
        self.assertEqual(response.status_code, 403)
        users = json.loads((self.data_dir / "usuarios.json").read_text())
        coop = next(user for user in users if user["id"] == "coop")
        self.assertEqual(coop["perfis"], ["coop"])

    def test_personal_routes_require_their_feature_immediately(self):
        self.login_session("coop")
        self.assertEqual(self.client.get("/painel/").status_code, 200)
        p = next(p for p in self.profiles if p["id"] == "coop")
        p["funcionalidades"].remove("rf02029-meu-painel")
        self.write("perfis.json", self.profiles)
        self.assertEqual(self.client.get("/painel/").status_code, 403)

    def test_home_navigation_reflects_available_features(self):
        self.login_session("gestor")
        response = self.client.get("/inicio/")
        html = response.get_data(as_text=True)
        self.assertIn("/usuarios/", html)
        self.assertNotIn("/perfis/", html)


if __name__ == "__main__":
    unittest.main()
