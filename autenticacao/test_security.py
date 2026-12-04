import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config import create_app
from autenticacao.services import autenticar_usuario
from werkzeug.security import generate_password_hash


class AutenticacaoHashTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data_dir = Path(self.temp.name)
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "chave-temporaria",
            "DATA_DIR": str(self.data_dir),
        })
        (self.data_dir / "perfis.json").write_text(
            json.dumps([{
                "id": "perfil-1",
                "nome": "Perfil de teste",
                "status": "ATIVO",
                "funcionalidades": [],
            }]),
            encoding="utf-8",
        )

    def autenticar_com_senha_armazenada(self, senha_armazenada, senha_informada):
        (self.data_dir / "usuarios.json").write_text(
            json.dumps([{
                "id": "usuario-1",
                "email": "usuario@example.com",
                "senha_hash": senha_armazenada,
                "status": "ATIVO",
                "perfis": ["perfil-1"],
            }]),
            encoding="utf-8",
        )
        with self.app.app_context():
            return autenticar_usuario(
                "usuario@example.com", senha_informada, "perfil-1"
            )

    def test_senha_em_texto_simples_nao_autentica(self):
        self.assertIsNone(
            self.autenticar_com_senha_armazenada("Senha@1234", "Senha@1234")
        )

    def test_hash_invalido_nao_e_comparado_como_texto_simples(self):
        with patch(
            "autenticacao.services.check_password_hash",
            side_effect=ValueError("formato de hash inválido"),
        ):
            self.assertIsNone(
                self.autenticar_com_senha_armazenada(
                    "hash-invalido", "hash-invalido"
                )
            )

    def test_hash_valido_continua_autenticando(self):
        resultado = self.autenticar_com_senha_armazenada(
            generate_password_hash("Senha@1234"), "Senha@1234"
        )
        self.assertIsNotNone(resultado)


if __name__ == "__main__":
    unittest.main()
