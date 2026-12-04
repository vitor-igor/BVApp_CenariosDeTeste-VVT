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


class PainelUsuarioFuncionalTest(unittest.TestCase):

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
                "nome": "Conta de Maria",
                "email": "usuario@example.com",
                "senha_hash": generate_password_hash("Senha@1234"),
                "status": "ATIVO",
                "perfis": ["perfil-admin", "perfil-cooperado"],
                "cooperado_id": "cooperado-1",
                "cpf": "12345678901",
                "token_version": 0,
                "excluido": False,
            }
        ]

        perfis = [
            {
                "id": "perfil-admin",
                "nome": "Administrador",
                "descricao": "Perfil administrativo.",
                "status": "ATIVO",
                "funcionalidades": ["rf02029-meu-painel"],
                "excluido": False,
            },
            {
                "id": "perfil-cooperado",
                "nome": "Cooperado",
                "descricao": "Perfil de cooperado.",
                "status": "ATIVO",
                "funcionalidades": ["rf02029-meu-painel"],
                "excluido": False,
            },
        ]

        funcionalidades = [
            {
                "id": "rf02029-meu-painel",
                "nome": "Funcionalidade Administrativa",
                "descricao": "Funcionalidade de administrador.",
            },
            {
                "id": "rf02029-meu-painel",
                "nome": "Funcionalidade de Cooperado",
                "descricao": "Funcionalidade de cooperado.",
            },
        ]

        cooperados = [
            {
                "id": "cooperado-1",
                "nome": "Maria Cooperada",
                "cpf": "12345678901",
                "data_nascimento": "1985-04-20",
                "email": "maria.cooperada@example.com",
                "telefone": "(83) 99999-1111",
                "endereco": {
                    "logradouro": "Rua das Flores",
                    "numero": "123",
                    "bairro": "Centro",
                    "cidade": "João Pessoa",
                    "estado": "PB",
                    "cep": "58000-000",
                },
                "cargo": "Diretora",
                "usinas": [
                    {
                        "id": "usina-1",
                        "nome": "Usina Solar Norte",
                        "localizacao": "João Pessoa/PB",
                    }
                ],
                "unidades_consumidoras": [
                    {
                        "id": "uc-1",
                        "nome": "Unidade Consumidora Centro",
                        "numero_unidade_consumidora": "UC-001",
                        "endereco": "Rua das Flores, 123",
                    }
                ],
                "status": "ATIVO",
                "usuario_id": "usuario-1",
                "excluido": False,
            },
            {
                "id": "cooperado-2",
                "nome": "Cooperado de Outra Conta",
                "cpf": "99999999999",
                "data_nascimento": "1970-01-01",
                "email": "outro@example.com",
                "telefone": "(83) 98888-2222",
                "endereco": {
                    "logradouro": "Rua de Outra Pessoa",
                    "numero": "999",
                    "bairro": "Outro Bairro",
                    "cidade": "João Pessoa",
                    "estado": "PB",
                    "cep": "58000-999",
                },
                "cargo": "Conselheiro",
                "usinas": [],
                "unidades_consumidoras": [],
                "status": "ATIVO",
                "usuario_id": "usuario-2",
                "excluido": False,
            },
        ]

        self._salvar_json("usuarios.json", usuarios)
        self._salvar_json("perfis.json", perfis)
        self._salvar_json("funcionalidades.json", funcionalidades)
        self._salvar_json("cooperados.json", cooperados)

    def _logar(self, perfil_id):
        self.navegador.get(f"{self.url_base}/login/")

        self.navegador.find_element(
            By.NAME, "email"
        ).send_keys("usuario@example.com")

        self.navegador.find_element(
            By.NAME, "senha"
        ).send_keys("Senha@1234")

        Select(
            self.navegador.find_element(By.NAME, "perfil")
        ).select_by_value(perfil_id)

        self.navegador.find_element(
            By.CSS_SELECTOR, "button[type='submit']"
        ).click()

        self.espera.until(EC.url_contains("/inicio/"))

    def _acessar_painel(self):
        self.navegador.find_element(
            By.LINK_TEXT, "Meu painel"
        ).click()

        self.espera.until(EC.url_contains("/painel/"))

        self.espera.until(
            EC.presence_of_element_located(
                (By.TAG_NAME, "header")
            )
        )

        self.espera.until(
            EC.presence_of_element_located(
                (By.TAG_NAME, "aside")
            )
        )

    def test_visualizar_painel_com_perfil_administrativo(self):
        # CT010 — FA01, passos 1 a 4:
        # O usuário acessa o próprio painel com perfil administrativo.
        # O sistema apresenta identificação, cabeçalho e barra lateral.
        # Apresenta nome, e-mail e perfis vinculados.

        self._logar("perfil-admin")
        self._acessar_painel()

        conteudo = self.navegador.find_element(
            By.TAG_NAME, "body"
        ).text

        self.assertIn("Conta de Maria", conteudo)
        self.assertIn("usuario@example.com", conteudo)

        # RN2: apresentar perfis vinculados à conta.
        self.assertIn("Administrador", conteudo)
        self.assertIn("Cooperado", conteudo)

        # RN3: apresentar estrutura geral do painel.
        self.assertTrue(
            self.navegador.find_elements(By.TAG_NAME, "header")
        )
        self.assertTrue(
            self.navegador.find_elements(By.TAG_NAME, "aside")
        )

    def test_visualizar_painel_com_perfil_cooperado(self):
        # CT010 — FP, passos 1 a 5:
        # O usuário acessa o painel com o perfil Cooperado ativo.
        # O sistema identifica a conta e localiza o cooperado associado.
        # Apresenta dados pessoais, contato, endereço, cargo,
        # usinas e unidades consumidoras.
        # O usuário confere os dados apresentados.

        self._logar("perfil-cooperado")
        self._acessar_painel()

        conteudo = self.navegador.find_element(
            By.TAG_NAME, "body"
        ).text

        # RN1: dados pessoais.
        self.assertIn("Maria Cooperada", conteudo)
        self.assertIn("12345678901", conteudo)
        self.assertIn("1985-04-20", conteudo)

        # Dados de contato.
        self.assertIn("maria.cooperada@example.com", conteudo)
        self.assertIn("(83) 99999-1111", conteudo)

        # Endereço.
        self.assertIn("Rua das Flores", conteudo)
        self.assertIn("Centro", conteudo)
        self.assertIn("João Pessoa", conteudo)

        # Cargo.
        self.assertIn("Diretora", conteudo)

        # Usinas.
        self.assertIn("Usina Solar Norte", conteudo)

        # Unidades consumidoras.
        self.assertIn("Unidade Consumidora Centro", conteudo)
        self.assertIn("UC-001", conteudo)

        # RN3: identificação, cabeçalho e barra lateral.
        self.assertIn("Conta de Maria", conteudo)

        self.assertTrue(
            self.navegador.find_elements(By.TAG_NAME, "header")
        )
        self.assertTrue(
            self.navegador.find_elements(By.TAG_NAME, "aside")
        )

        # Não apresentar informações de outro cooperado.
        self.assertNotIn("Cooperado de Outra Conta", conteudo)
        self.assertNotIn("outro@example.com", conteudo)


if __name__ == "__main__":
    unittest.main()