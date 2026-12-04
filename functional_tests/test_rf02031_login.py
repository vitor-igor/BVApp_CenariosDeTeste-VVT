import json
import tempfile
import unittest
from pathlib import Path
from threading import Thread

from werkzeug.security import generate_password_hash
from werkzeug.serving import make_server

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait

from config import create_app


class LoginFuncionalTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.diretorio_temporario = tempfile.TemporaryDirectory()
        cls.data_dir = Path(cls.diretorio_temporario.name)

        cls.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "chave-de-teste",
            "DATA_DIR": str(cls.data_dir),
        })

        cls.servidor = make_server(
            "127.0.0.1",
            0,
            cls.app,
            threaded=True,
        )

        cls.thread_servidor = Thread(
            target=cls.servidor.serve_forever,
            daemon=True,
        )

        cls.thread_servidor.start()

        cls.url_base = (
            f"http://127.0.0.1:{cls.servidor.server_port}"
        )

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.thread_servidor.join(timeout=5)
        cls.servidor.server_close()
        cls.diretorio_temporario.cleanup()

    def setUp(self):
        senha_hash = generate_password_hash("Senha@1234")

        usuarios = [
            {
                "id": "usuario-ativo",
                "nome": "Usuário Teste",
                "email": "usuario@example.com",
                "senha_hash": senha_hash,
                "status": "ATIVO",
                "perfis": ["perfil-1"],
                "token_version": 0,
                "excluido": False,
            }
        ]

        perfis = [
            {
                "id": "perfil-1",
                "nome": "Gestor",
                "status": "ATIVO",
                "excluido": False,
                "funcionalidades": ["rf02027-meus-dados", "rf02028-alterar-senha"],
            }
        ]

        funcionalidades = [
            {"id": "rf02027-meus-dados", "nome": "Funcionalidade A"},
            {"id": "rf02028-alterar-senha", "nome": "Funcionalidade B"},
            {"id": "rf02029-meu-painel", "nome": "Funcionalidade C"},
        ]

        (self.data_dir / "usuarios.json").write_text(
            json.dumps(usuarios, ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

        (self.data_dir / "perfis.json").write_text(
            json.dumps(perfis, ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

        (self.data_dir / "funcionalidades.json").write_text(
            json.dumps(funcionalidades, ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

        opcoes = ChromeOptions()
        opcoes.add_argument("--disable-dev-shm-usage")
        opcoes.add_argument("--window-size=1440,900")

        self.navegador = webdriver.Chrome(options=opcoes)
        self.addCleanup(self.navegador.quit)

    def test_realizar_login_e_acessar_tela_inicial(self):
        # Cenário: CT007 - Realizar login.
        # Fluxo: [FP].
        # Pré-condição: conta ativa com perfil ativo associado e funcionalidades
        # configuradas. Este método cobre o login válido, não os fluxos [A1]-[A4].
        #
        # A pessoa abre a tela de login; o teste verifica que o formulário
        # apresenta os campos necessários para autenticação e escolha de perfil.
        self.navegador.get(
            f"{self.url_base}/login/"
        )

        # Com uma conta ativa e perfil associado, informa e-mail e senha válidos.
        # O sistema deve aceitar essas credenciais quando o perfil escolhido
        # também pertence à conta.
        self.navegador.find_element(
            By.NAME,
            "email",
        ).send_keys("usuario@example.com")

        self.navegador.find_element(
            By.NAME,
            "senha",
        ).send_keys("Senha@1234")

        # A pessoa seleciona o perfil ativo da conta e confirma o login.
        Select(
            self.navegador.find_element(
                By.NAME,
                "perfil",
            )
        ).select_by_value("perfil-1")

        self.navegador.find_element(
            By.CSS_SELECTOR,
            'button[type="submit"]',
        ).click()

        # CT007 [FP], passos 5-6: o sistema autentica e encaminha à página
        # inicial; a URL e o conteúdo identificam o resultado esperado.
        WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: navegador.current_url.endswith("/inicio/")
        )

        # RN3: a tela inicial deve disponibilizar somente as funcionalidades
        # configuradas para o perfil escolhido.
        self.assertIn(
            "Início",
            self.navegador.page_source,
        )

        self.assertIn(
            "Funcionalidade A",
            self.navegador.page_source,
        )

        self.assertIn(
            "Funcionalidade B",
            self.navegador.page_source,
        )

        self.assertNotIn(
            "Funcionalidade C",
            self.navegador.page_source,
            "CT007 [RN3]: funcionalidades de outros perfis "
            "não devem ser disponibilizadas.",
        )


if __name__ == "__main__":
    unittest.main()
