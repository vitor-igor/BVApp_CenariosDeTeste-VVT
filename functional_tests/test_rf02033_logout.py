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


class LogoutFuncionalTest(unittest.TestCase):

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

    def _criar_dados(self):
        usuarios = [
            {
                "id": "usuario-1",
                "nome": "Usuário Teste",
                "email": "usuario@example.com",
                "senha_hash": generate_password_hash("Senha@1234"),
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

    def test_encerrar_sessao_e_retornar_para_login(self):
        # Cenário: CT009 — RF02033, fluxo principal [FP], passos 1-4, e fluxo
        # alternativo [A1], passos 1-3.
        # Pré-condições: conta ativa, perfil associado e sessão autenticada válida.
        # A automação verifica o acesso inicial, o comando Sair, o retorno ao
        # formulário de login e a rejeição do cookie anterior em /inicio/.
        # Assim, cobre tanto o encerramento/redirecionamento do [FP] quanto a
        # tentativa de reutilização do token descrita em [A1].

        # Para iniciar a pré-condição, a pessoa informa credenciais válidas e
        # escolhe o perfil associado; o sistema deve abrir a página inicial.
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

        # CT009 [A1], passo 1: guarda o cookie da sessão autenticada antes do
        # logout para que a tentativa posterior reutilize exatamente esse token.
        cookie_sessao_anterior = self.navegador.get_cookie(
            self.app.config["SESSION_COOKIE_NAME"]
        )

        # CT009 [FP], passo 1: a pessoa solicita explicitamente o encerramento
        # da sessão pela opção Sair.
        self.navegador.find_element(
            By.LINK_TEXT, "Sair"
        ).click()

        # CT009 [FP], passos 2-4: a resposta do sistema deve encerrar o acesso
        # autenticado e apresentar novamente o formulário de login.
        self.espera.until(EC.url_contains("/login/"))

        self.espera.until(
            EC.visibility_of_element_located(
                (By.NAME, "email")
            )
        )

        self.assertIn("/login/", self.navegador.current_url)

        # CT009 [A1], passos 2-3: após o logout, o navegador reapresenta o cookie
        # anterior e solicita a página protegida. O redirecionamento ao login
        # demonstra que esse token não concede novamente acesso autenticado.
        self.navegador.get(self.url_base)
        self.navegador.add_cookie({
            "name": cookie_sessao_anterior["name"],
            "value": cookie_sessao_anterior["value"],
            "path": "/",
        })
        self.navegador.get(f"{self.url_base}/inicio/")
        self.espera.until(EC.url_contains("/login/"))


if __name__ == "__main__":
    unittest.main()
