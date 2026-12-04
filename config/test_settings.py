import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config import create_app
from config.settings import Config


class ConfiguracaoPadraoTest(unittest.TestCase):
    def test_persistencia_padrao_aponta_para_database_absoluto(self):
        caminho = Path(Config.DATA_DIR)

        self.assertTrue(caminho.is_absolute())
        self.assertEqual(caminho, Path(__file__).resolve().parents[1] / "database")

    def test_fabrica_recusa_inicializacao_sem_chave_fora_de_testes(self):
        with patch.dict(os.environ, {"SECRET_KEY": ""}):
            with self.assertRaisesRegex(RuntimeError, "SECRET_KEY"):
                create_app()

    def test_chave_de_teste_pode_substituir_configuracao_ausente(self):
        with patch.dict(os.environ, {"SECRET_KEY": ""}):
            app = create_app({"TESTING": True, "SECRET_KEY": "chave-temporaria"})

        self.assertEqual(app.secret_key, "chave-temporaria")

    def test_painel_e_logout_usam_database_padrao_sem_escrever_nos_json(self):
        database = Path(Config.DATA_DIR)
        originais = {
            caminho.name: caminho.read_bytes()
            for caminho in database.glob("*.json")
        }
        app = create_app({"TESTING": True, "SECRET_KEY": "chave-temporaria"})

        with tempfile.TemporaryDirectory() as cwd_temporario:
            diretorio_original = Path.cwd()
            try:
                os.chdir(cwd_temporario)
                cliente = app.test_client()
                with cliente.session_transaction() as sessao:
                    sessao["usuario_id"] = "id-inexistente"
                    sessao["perfil_ativo"] = "perfil-inexistente"
                    sessao["token_version"] = 0

                painel = cliente.get("/painel/")
                logout = cliente.get("/logout/")
            finally:
                os.chdir(diretorio_original)

        self.assertEqual(painel.status_code, 302)
        self.assertIn("/login/", painel.headers["Location"])
        self.assertEqual(logout.status_code, 302)
        self.assertIn("/login/", logout.headers["Location"])
        self.assertEqual(
            {caminho.name: caminho.read_bytes() for caminho in database.glob("*.json")},
            originais,
        )


if __name__ == "__main__":
    unittest.main()
