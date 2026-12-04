import json
import tempfile
import threading
import unittest

from pathlib import Path

from werkzeug.security import generate_password_hash
from werkzeug.serving import make_server

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from config import create_app


class DadosCadastraisFuncionalTest(unittest.TestCase):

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
        senha_hash = generate_password_hash("Senha@1234")

        usuarios = [
            {
                "id": "usuario-1",
                "nome": "Usuário Original",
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
                "nome": "Administrador",
                "descricao": "Perfil de teste.",
                "status": "ATIVO",
                "funcionalidades": ["rf02027-meus-dados"],
                "excluido": False,
            }
        ]

        funcionalidades = [
            {
                "id": "rf02027-meus-dados",
                "nome": "Funcionalidade A",
                "descricao": "Funcionalidade de teste.",
            }
        ]

        cooperados = [
            {
                "id": "cooperado-livre",
                "nome": "Cooperado Disponível",
                "cpf": "12345678901",
                "status": "ATIVO",
                "usuario_id": None,
                "excluido": False,
            }
        ]

        self._salvar_json("usuarios.json", usuarios)
        self._salvar_json("perfis.json", perfis)
        self._salvar_json("funcionalidades.json", funcionalidades)
        self._salvar_json("cooperados.json", cooperados)

    def test_atualizar_dados_e_associar_cooperado(self):
        # Pré-condição CT005:
        # Usuário autenticado, sem associação com cooperado,
        # e cooperado ativo e disponível para associação.

        self.navegador.get(f"{self.url_base}/login/")

        self.navegador.find_element(
            By.NAME, "email"
        ).send_keys("usuario@example.com")

        self.navegador.find_element(
            By.NAME, "senha"
        ).send_keys("Senha@1234")

        Select(
            self.navegador.find_element(By.NAME, "perfil")
        ).select_by_value("perfil-1")

        self.navegador.find_element(
            By.CSS_SELECTOR, "button[type='submit']"
        ).click()

        self.espera.until(EC.url_contains("/inicio/"))

        # CT005 — FP, passos 1 e 2:
        # O usuário acessa a área de atualização.
        # O sistema apresenta os dados atuais e a opção de CPF.
        self.navegador.find_element(
            By.LINK_TEXT, "Meus dados"
        ).click()

        self.espera.until(EC.url_contains("/meus-dados/"))

        campo_nome = self.navegador.find_element(By.NAME, "nome")
        campo_email = self.navegador.find_element(By.NAME, "email")
        campo_cpf = self.navegador.find_element(By.NAME, "cpf")

        self.assertEqual(
            campo_nome.get_attribute("value"),
            "Usuário Original",
        )
        self.assertEqual(
            campo_email.get_attribute("value"),
            "usuario@example.com",
        )

        # CT005 — FP, passos 3 e 4:
        # O usuário altera nome e e-mail e informa CPF disponível.
        campo_nome.clear()
        campo_nome.send_keys("Nome Atualizado")

        campo_email.clear()
        campo_email.send_keys("atualizado@example.com")

        campo_cpf.send_keys("12345678901")

        # CT005 — FP, passo 5:
        # O usuário confirma a atualização.
        self.navegador.find_element(
            By.CSS_SELECTOR, "button[type='submit']"
        ).click()

        self.espera.until(EC.url_contains("/meus-dados/"))

        # CT005 — FP, passos 7, 8 e 9:
        # O sistema atualiza os dados, associa o cooperado,
        # apresenta sucesso e permite consultar os novos dados.
        campo_nome_atualizado = self.espera.until(
            EC.visibility_of_element_located((By.NAME, "nome"))
        )

        campo_email_atualizado = self.navegador.find_element(
            By.NAME, "email"
        )

        self.assertEqual(
            campo_nome_atualizado.get_attribute("value"),
            "Nome Atualizado",
        )

        self.assertEqual(
            campo_email_atualizado.get_attribute("value"),
            "atualizado@example.com",
        )

        self.assertTrue(
            self.navegador.find_elements(
                By.CLASS_NAME, "mensagem-sucesso"
            )
        )

        usuarios = self._ler_json("usuarios.json")
        usuario = next(
            item for item in usuarios if item["id"] == "usuario-1"
        )

        cooperados = self._ler_json("cooperados.json")
        cooperado = next(
            item for item in cooperados
            if item["id"] == "cooperado-livre"
        )

        self.assertEqual(usuario["nome"], "Nome Atualizado")
        self.assertEqual(usuario["email"], "atualizado@example.com")
        self.assertEqual(usuario["cooperado_id"], "cooperado-livre")
        self.assertEqual(cooperado["usuario_id"], "usuario-1")

        self.assertTrue(
            self.navegador.find_elements(
                By.CLASS_NAME, "mensagem-sucesso"
            )
        )

        usuarios = self._ler_json("usuarios.json")
        usuario = next(
            item for item in usuarios if item["id"] == "usuario-1"
        )

        cooperados = self._ler_json("cooperados.json")
        cooperado = next(
            item for item in cooperados
            if item["id"] == "cooperado-livre"
        )

        self.assertEqual(usuario["nome"], "Nome Atualizado")
        self.assertEqual(usuario["email"], "atualizado@example.com")
        self.assertEqual(usuario["cooperado_id"], "cooperado-livre")
        self.assertEqual(cooperado["usuario_id"], "usuario-1")


if __name__ == "__main__":
    unittest.main()