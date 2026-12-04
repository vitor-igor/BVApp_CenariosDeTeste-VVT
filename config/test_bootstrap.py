import json
import tempfile
import unittest
from pathlib import Path

from werkzeug.security import check_password_hash

from config.bootstrap import BootstrapError, bootstrap_admin


class BootstrapAdministradorTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data_dir = Path(self.temp.name)
        for name, contents in (
            ("usuarios.json", "[]"),
            ("perfis.json", "[]"),
            ("funcionalidades.json", "[]"),
        ):
            (self.data_dir / name).write_text(contents, encoding="utf-8")

    def bootstrap(self, **overrides):
        dados = {
            "nome": "Administradora Inicial",
            "email": "admin@example.com",
            "senha": "Senha@1234",
            "confirmacao": "Senha@1234",
            "data_dir": self.data_dir,
        }
        dados.update(overrides)
        return bootstrap_admin(**dados)

    def test_cria_perfil_e_primeiro_usuario_com_hash(self):
        usuario = self.bootstrap()
        perfis = json.loads((self.data_dir / "perfis.json").read_text())
        usuarios = json.loads((self.data_dir / "usuarios.json").read_text())

        self.assertEqual(len(perfis), 1)
        self.assertEqual(perfis[0]["nome"], "Administrador do sistema")
        self.assertEqual(perfis[0]["status"], "ATIVO")
        self.assertEqual(len(usuarios), 1)
        self.assertEqual(usuario["id"], usuarios[0]["id"])
        self.assertEqual(usuario["perfis"], [perfis[0]["id"]])
        self.assertTrue(check_password_hash(usuario["senha_hash"], "Senha@1234"))
        self.assertNotIn("senha", usuario)

    def test_recusa_segundo_administrador_sem_alterar_json(self):
        self.bootstrap()
        originais = {
            nome: (self.data_dir / nome).read_bytes()
            for nome in ("usuarios.json", "perfis.json")
        }

        with self.assertRaisesRegex(BootstrapError, "já está inicializado"):
            self.bootstrap(email="segundo@example.com")

        self.assertEqual(
            {nome: (self.data_dir / nome).read_bytes() for nome in originais},
            originais,
        )

    def test_rejeita_dados_invalidos_sem_criar_perfil(self):
        with self.assertRaises(BootstrapError):
            self.bootstrap(senha="fraca", confirmacao="fraca")

        self.assertEqual(
            json.loads((self.data_dir / "perfis.json").read_text()), []
        )
        self.assertEqual(
            json.loads((self.data_dir / "usuarios.json").read_text()), []
        )


if __name__ == "__main__":
    unittest.main()
