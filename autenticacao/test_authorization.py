import json
import tempfile
import unittest
from pathlib import Path

from config import create_app


class ProtecaoRotasAdministrativasTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data_dir = Path(self.temp.name)
        self.users = [
            self.usuario("admin", "perfil-admin"),
            self.usuario("gestor", "perfil-gestor", "perfil-gestor-inativo"),
            self.usuario("financeiro", "perfil-financeiro"),
        ]
        self.profiles = [
            self.perfil("perfil-admin", "Administrador do sistema"),
            self.perfil("perfil-gestor", "Gestor"),
            self.perfil("perfil-gestor-inativo", "Gestor", "INATIVO"),
            self.perfil("perfil-financeiro", "Financeiro"),
            self.perfil("perfil-sem-vinculo", "Gestor"),
        ]
        self.write_json("usuarios.json", self.users)
        self.write_json("perfis.json", self.profiles)
        self.write_json("funcionalidades.json", [])
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "chave-temporaria",
            "DATA_DIR": str(self.data_dir),
        })
        self.client = self.app.test_client()

    @staticmethod
    def usuario(usuario_id, *perfis):
        return {
            "id": usuario_id,
            "nome": usuario_id.title(),
            "email": f"{usuario_id}@example.com",
            "senha_hash": "hash-nao-usado",
            "status": "ATIVO",
            "perfis": list(perfis),
            "token_version": 0,
            "excluido": False,
        }

    @staticmethod
    def perfil(perfil_id, nome, status="ATIVO"):
        pessoais = ["rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"]
        if nome == "Administrador do sistema":
            funcionalidades = pessoais + ["rf02025-gestao-usuarios", "rf02026-perfis-associados", "rf02013-gestao-perfis", "rf02014-configurar-funcionalidades"]
        elif nome == "Gestor":
            funcionalidades = pessoais + ["rf02025-gestao-usuarios", "rf02026-perfis-associados"]
        else:
            funcionalidades = pessoais
        return {
            "id": perfil_id,
            "nome": nome,
            "status": status,
            "excluido": False,
            "funcionalidades": funcionalidades,
        }

    def write_json(self, filename, data):
        (self.data_dir / filename).write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def set_session(self, user_id, profile_id, token_version=0):
        with self.client.session_transaction() as session:
            session["usuario_id"] = user_id
            session["perfil_ativo"] = profile_id
            session["token_version"] = token_version

    def test_anonymous_user_cannot_read_or_post_admin_routes(self):
        before = (self.data_dir / "usuarios.json").read_bytes()

        get_response = self.client.get("/usuarios/")
        post_response = self.client.post(
            "/usuarios/novo/",
            data={"nome": "Pessoa", "email": "pessoa@example.com"},
        )

        self.assertEqual(get_response.status_code, 302)
        self.assertIn("/login/", get_response.headers["Location"])
        self.assertEqual(post_response.status_code, 302)
        self.assertIn("/login/", post_response.headers["Location"])
        self.assertEqual((self.data_dir / "usuarios.json").read_bytes(), before)

    def test_manager_may_manage_users_but_not_profiles(self):
        self.set_session("gestor", "perfil-gestor")

        listing = self.client.get("/usuarios/")
        create_user = self.client.post(
            "/usuarios/novo/",
            data={
                "nome": "Usuário Criado",
                "email": "criado@example.com",
                "senha": "Senha@1234",
                "perfis": ["perfil-gestor"],
            },
        )
        profiles = self.client.get("/perfis/")

        self.assertEqual(listing.status_code, 200)
        self.assertEqual(create_user.status_code, 302)
        self.assertEqual(profiles.status_code, 403)

    def test_admin_may_manage_users_and_profiles(self):
        self.set_session("admin", "perfil-admin")

        users = self.client.get("/usuarios/")
        profiles = self.client.get("/perfis/")
        create_profile = self.client.post(
            "/perfis/novo/",
            data={
                "nome": "PERFIL_ADMIN_TESTE",
                "descricao": "Perfil de teste administrativo.",
                "status": "",
            },
        )

        self.assertEqual(users.status_code, 200)
        self.assertEqual(profiles.status_code, 200)
        self.assertEqual(create_profile.status_code, 302)

    def test_authenticated_profile_without_role_is_denied_for_get_and_post(self):
        self.set_session("financeiro", "perfil-financeiro")
        before = (self.data_dir / "usuarios.json").read_bytes()

        get_response = self.client.get("/usuarios/")
        post_response = self.client.post(
            "/usuarios/financeiro/editar/",
            data={"nome": "Alterado", "email": "financeiro@example.com"},
        )

        self.assertEqual(get_response.status_code, 403)
        self.assertEqual(post_response.status_code, 403)
        self.assertEqual((self.data_dir / "usuarios.json").read_bytes(), before)

    def test_stale_session_and_unassociated_or_inactive_profile_are_rejected(self):
        casos = [
            ("gestor", "perfil-gestor", 7),
            ("gestor", "perfil-sem-vinculo", 0),
            ("gestor", "perfil-gestor-inativo", 0),
        ]
        for user_id, profile_id, token_version in casos:
            with self.subTest(profile=profile_id, token_version=token_version):
                self.client.get("/logout/")
                self.set_session(user_id, profile_id, token_version)
                response = self.client.get("/usuarios/")
                self.assertEqual(response.status_code, 302)
                self.assertIn("/login/", response.headers["Location"])
                with self.client.session_transaction() as session:
                    self.assertNotIn("usuario_id", session)


if __name__ == "__main__":
    unittest.main()
