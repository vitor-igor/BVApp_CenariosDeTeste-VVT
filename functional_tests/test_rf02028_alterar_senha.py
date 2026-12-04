import json
import tempfile
import threading
import unittest

from pathlib import Path

from werkzeug.security import (
    check_password_hash,
    generate_password_hash,
)

from werkzeug.serving import make_server

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from config import create_app


class AlterarSenhaFuncionalTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.diretorio_temporario = tempfile.TemporaryDirectory()
        cls.diretorio_dados = Path(cls.diretorio_temporario.name)

        cls.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "chave-de-teste",
            "DATA_DIR": str(cls.diretorio_dados),
        })

        cls.servidor = make_server("127.0.0.1", 0, cls.app)
        cls.porta = cls.servidor.server_port

        cls.thread_servidor = threading.Thread(
            target=cls.servidor.serve_forever,
            daemon=True,
        )
        cls.thread_servidor.start()

        cls.url_base = f"http://127.0.0.1:{cls.porta}"

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.thread_servidor.join()
        cls.diretorio_temporario.cleanup()

    def setUp(self):
        self.senha_original = "Senha@1234"
        self._criar_dados()

        # Chrome visível, sem execução headless.
        opcoes = webdriver.ChromeOptions()
        opcoes.add_argument("--disable-dev-shm-usage")
        opcoes.add_argument("--window-size=1440,900")

        self.navegador = webdriver.Chrome(options=opcoes)
        self.addCleanup(self.navegador.quit)

        self.espera = WebDriverWait(self.navegador, 10)

    def _salvar_json(self, nome_arquivo, dados):
        caminho = self.diretorio_dados / nome_arquivo

        with caminho.open("w", encoding="utf-8") as arquivo:
            json.dump(dados, arquivo, ensure_ascii=False, indent=4)

    def _ler_json(self, nome_arquivo):
        caminho = self.diretorio_dados / nome_arquivo

        with caminho.open("r", encoding="utf-8") as arquivo:
            return json.load(arquivo)

    def _criar_dados(self):
        usuarios = [
            {
                "id": "usuario-1",
                "nome": "Usuário Teste",
                "email": "usuario@example.com",
                "senha_hash": generate_password_hash(self.senha_original),
                "status": "ATIVO",
                "perfis": ["perfil-1"],
                "token_version": 0,
                "excluido": False,
            }
        ]

        perfis = [
            {
                "id": "perfil-1",
                "nome": "Administrador",
                "descricao": "Perfil de teste.",
                "status": "ATIVO",
                "funcionalidades": ["rf02028-alterar-senha"],
                "excluido": False,
            }
        ]

        funcionalidades = [
            {
                "id": "rf02028-alterar-senha",
                "nome": "Funcionalidade A",
                "descricao": "Funcionalidade de teste.",
            }
        ]

        self._salvar_json("usuarios.json", usuarios)
        self._salvar_json("perfis.json", perfis)
        self._salvar_json("funcionalidades.json", funcionalidades)

    def test_alterar_senha_com_sucesso(self):
        # Pré-condição CT006:
        # Usuário autenticado, conta ativa e conhecimento da senha atual.

        self.navegador.get(f"{self.url_base}/login/")

        self.navegador.find_element(
            By.NAME, "email"
        ).send_keys("usuario@example.com")

        self.navegador.find_element(
            By.NAME, "senha"
        ).send_keys(self.senha_original)

        Select(
            self.navegador.find_element(By.NAME, "perfil")
        ).select_by_value("perfil-1")

        self.navegador.find_element(
            By.CSS_SELECTOR, "button[type='submit']"
        ).click()

        self.espera.until(EC.url_contains("/inicio/"))

        # CT006 — FP, passo 1:
        # O usuário acessa a opção de alteração de senha.
        self.navegador.find_element(
            By.LINK_TEXT, "Alterar senha"
        ).click()

        self.espera.until(EC.url_contains("/minha-senha/"))

        # CT006 — FP, passo 2:
        # O sistema apresenta os três campos necessários.
        self.assertTrue(
            self.navegador.find_element(
                By.NAME, "senha_atual"
            ).is_displayed()
        )

        self.assertTrue(
            self.navegador.find_element(
                By.NAME, "nova_senha"
            ).is_displayed()
        )

        self.assertTrue(
            self.navegador.find_element(
                By.NAME, "confirmacao_senha"
            ).is_displayed()
        )

        nova_senha = "NovaSenha@123"

        # CT006 — FP, passos 3 a 5:
        # O usuário informa a senha atual correta,
        # uma nova senha válida e sua confirmação idêntica.
        self.navegador.find_element(
            By.NAME, "senha_atual"
        ).send_keys(self.senha_original)

        self.navegador.find_element(
            By.NAME, "nova_senha"
        ).send_keys(nova_senha)

        self.navegador.find_element(
            By.NAME, "confirmacao_senha"
        ).send_keys(nova_senha)

        # CT006 — FP, passo 6:
        # O usuário confirma a operação.
        self.navegador.find_element(
            By.CSS_SELECTOR, "button[type='submit']"
        ).click()

        # CT006 — FP, passos 7 e 8:
        # O sistema valida os campos, altera a senha e informa sucesso.
        mensagem = self.espera.until(
            EC.visibility_of_element_located(
                (By.CLASS_NAME, "mensagem-sucesso")
            )
        )

        self.assertTrue(mensagem.is_displayed())

        usuarios = self._ler_json("usuarios.json")

        usuario = next(
            item
            for item in usuarios
            if item["id"] == "usuario-1"
        )

        self.assertTrue(
            check_password_hash(
                usuario["senha_hash"],
                nova_senha,
            )
        )

        self.assertFalse(
            check_password_hash(
                usuario["senha_hash"],
                self.senha_original,
            )
        )


if __name__ == "__main__":
    unittest.main()