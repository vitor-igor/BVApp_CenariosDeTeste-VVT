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


class PerfilAtivoFuncionalTest(unittest.TestCase):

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
                "perfis": [
                    "perfil-1",
                    "perfil-2",
                    "perfil-inativo",
                ],
                "token_version": 0,
                "excluido": False,
            }
        ]

        perfis = [
            {
                "id": "perfil-1",
                "nome": "Administrador",
                "descricao": "Perfil inicial do usuário.",
                "status": "ATIVO",
                "funcionalidades": ["rf02027-meus-dados"],
                "excluido": False,
            },
            {
                "id": "perfil-2",
                "nome": "Financeiro",
                "descricao": "Segundo perfil ativo.",
                "status": "ATIVO",
                "funcionalidades": ["rf02028-alterar-senha"],
                "excluido": False,
            },
            {
                "id": "perfil-inativo",
                "nome": "Perfil Inativo",
                "descricao": "Perfil inativo associado.",
                "status": "INATIVO",
                "funcionalidades": ["rf02029-meu-painel"],
                "excluido": False,
            },
            {
                "id": "perfil-nao-associado",
                "nome": "Perfil Não Associado",
                "descricao": "Perfil ativo, mas não associado.",
                "status": "ATIVO",
                "funcionalidades": ["rf02029-meu-painel"],
                "excluido": False,
            },
        ]

        funcionalidades = [
            {
                "id": "rf02027-meus-dados",
                "nome": "Funcionalidade A",
                "descricao": "Funcionalidade do primeiro perfil.",
            },
            {
                "id": "rf02028-alterar-senha",
                "nome": "Funcionalidade B",
                "descricao": "Funcionalidade do segundo perfil.",
            },
            {
                "id": "rf02029-meu-painel",
                "nome": "Funcionalidade C",
                "descricao": "Funcionalidade de outro perfil.",
            },
        ]

        self._salvar_json("usuarios.json", usuarios)
        self._salvar_json("perfis.json", perfis)
        self._salvar_json("funcionalidades.json", funcionalidades)

    def test_alterar_perfil_ativo_durante_a_sessao(self):
        # Cenário: CT008 — RF02032, fluxo principal [FP], passos 1-7.
        # Pré-condições: usuário autenticado e conta vinculada a dois perfis
        # ativos, com um deles selecionado. Os dados de teste também incluem um
        # perfil inativo e outro não associado para verificar os limites da lista.
        # Este método automatiza a troca válida e a atualização do contexto; não
        # executa os fluxos de rejeição [A1] e [A2].

        # A pessoa inicia uma sessão com o primeiro perfil. A tela inicial após
        # o login confirma que a conta chegou ao contexto autenticado.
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

        # CT008 [FP], passos 1-3: ao solicitar a troca, o usuário deve encontrar
        # os perfis ativos associados à própria conta. As asserções abaixo
        # confirmam que os dois perfis válidos aparecem e que o inativo e o não
        # associado ficam de fora; em seguida, a pessoa escolhe o segundo perfil.
        self.navegador.find_element(
            By.LINK_TEXT, "Alterar perfil"
        ).click()

        self.espera.until(EC.url_contains("/perfil/ativo/"))

        seletor = Select(
            self.navegador.find_element(By.NAME, "perfil_id")
        )

        valores_disponiveis = [
            opcao.get_attribute("value")
            for opcao in seletor.options
        ]

        self.assertIn("perfil-1", valores_disponiveis)
        self.assertIn("perfil-2", valores_disponiveis)

        # CT008 RN1: somente perfis ativos associados podem ser escolhidos.
        self.assertNotIn("perfil-inativo", valores_disponiveis)
        self.assertNotIn("perfil-nao-associado", valores_disponiveis)

        seletor.select_by_value("perfil-2")

        # CT008 [FP], passo 4: a pessoa confirma a seleção do perfil Financeiro.
        self.navegador.find_element(
            By.CSS_SELECTOR, "button[type='submit']"
        ).click()

        # CT008 [FP], passos 5-6: o sistema deve trocar o contexto ativo,
        # atualizar a página inicial e disponibilizar as funcionalidades do
        # perfil recém-selecionado.
        self.espera.until(EC.url_contains("/inicio/"))

        # CT008 [FP], passo 7: o conteúdo comprova que a funcionalidade do novo
        # perfil está disponível e que a do perfil anterior não permanece ativa.
        conteudo = self.navegador.find_element(
            By.TAG_NAME, "body"
        ).text

        self.assertIn("Funcionalidade B", conteudo)
        self.assertNotIn("Funcionalidade A", conteudo)


if __name__ == "__main__":
    unittest.main()
