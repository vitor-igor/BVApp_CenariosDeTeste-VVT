import json
import tempfile
import unittest
from pathlib import Path
from threading import Thread

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from werkzeug.serving import make_server

from config import create_app


class PerfisAssociadosFuncionalTest(unittest.TestCase):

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

        cls.url_base = f"http://127.0.0.1:{cls.servidor.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.thread_servidor.join(timeout=5)
        cls.servidor.server_close()
        cls.diretorio_temporario.cleanup()

    def setUp(self):
        perfis = [
            {
                "id": "perfil-admin",
                "nome": "Administrador do sistema",
                "descricao": "Acesso administrativo completo.",
                "status": "ATIVO",
                "excluido": False,
                "funcionalidades": ["rf02025-gestao-usuarios", "rf02026-perfis-associados", "rf02013-gestao-perfis", "rf02014-configurar-funcionalidades", "rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"],
            },
            {
                "id": "perfil-fin",
                "nome": "Financeiro",
                "descricao": "Acesso às atividades financeiras.",
                "status": "ATIVO",
                "excluido": False,
            },
            {
                "id": "perfil-gestor",
                "nome": "Gestor",
                "descricao": "Gerenciamento de usuários.",
                "status": "ATIVO",
                "excluido": False,
                "funcionalidades": ["rf02025-gestao-usuarios", "rf02026-perfis-associados", "rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"],
            },
            {
                "id": "perfil-inativo",
                "nome": "Perfil Inativo",
                "status": "INATIVO",
                "excluido": False,
            },
        ]

        usuario = {
            "id": "usuario-alvo",
            "nome": "Conta Alvo",
            "email": "conta.alvo@example.com",
            "senha_hash": "hash-teste",
            "status": "ATIVO",
            "perfis": ["perfil-admin"],
            "token_version": 0,
            "excluido": False,
        }
        usuario_admin = {
            "id": "usuario-admin",
            "nome": "Administrador de teste",
            "email": "admin@example.com",
            "senha_hash": "hash-nao-usado",
            "status": "ATIVO",
            "perfis": ["perfil-admin"],
            "token_version": 0,
            "excluido": False,
        }

        (self.data_dir / "perfis.json").write_text(
            json.dumps(perfis, ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

        (self.data_dir / "usuarios.json").write_text(
            json.dumps([usuario, usuario_admin], ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

        opcoes = ChromeOptions()
        opcoes.add_argument("--disable-dev-shm-usage")
        opcoes.add_argument("--window-size=1440,900")

        self.navegador = webdriver.Chrome(options=opcoes)
        self.addCleanup(self.navegador.quit)

        with self.app.test_client() as cliente:
            with cliente.session_transaction() as sessao:
                sessao["usuario_id"] = "usuario-admin"
                sessao["perfil_ativo"] = "perfil-admin"
                sessao["token_version"] = 0

            cookie = cliente.get_cookie(
                self.app.config["SESSION_COOKIE_NAME"]
            )

        self.navegador.get(self.url_base)

        self.navegador.add_cookie({
            "name": cookie.key,
            "value": cookie.value,
            "path": "/",
        })

    def test_substituir_perfis_de_usuario_pela_interface(self):
        # Cenário: CT004 - Gerenciar perfis associados a uma conta.
        # Fluxo: [FP].
        #
        # Trechos:
        # 1-2. O ator acessa a gestão de usuários, seleciona a conta
        #      e consulta seus perfis atuais.
        # 3-4. Seleciona Financeiro e Gestor, removendo Administrador,
        #      e confirma a alteração.
        # 5-7. O sistema valida os perfis, substitui os vínculos
        #      e atualiza a versão de autenticação.
        # 8-9. O sistema confirma e apresenta exatamente a seleção.
        #
        # Os seletores HTML são convenções de automação do cenário.

        self.navegador.get(
            f"{self.url_base}/usuarios/?q=conta.alvo@example.com"
        )

        linha = self.navegador.find_element(
            By.CSS_SELECTOR,
            'tr[data-usuario-id="usuario-alvo"]',
        )

        links = linha.find_elements(
            By.CSS_SELECTOR,
            'a[data-acao="perfis"]',
        )

        self.assertEqual(
            len(links),
            1,
            "CT004 [FP]: deve existir uma opção para gerenciar "
            "os perfis associados à conta.",
        )

        links[0].click()

        texto = self.navegador.find_element(By.TAG_NAME, "body").text
        self.assertIn("Gerenciar perfis associados", texto)
        self.assertIn("Conta Alvo", texto)
        self.assertIn("conta.alvo@example.com", texto)
        self.assertIn("Acesso administrativo completo.", texto)
        self.assertIn("Acesso às atividades financeiras.", texto)
        valores_disponiveis = [
            checkbox.get_attribute("value")
            for checkbox in self.navegador.find_elements(By.NAME, "perfis")
        ]

        self.assertEqual(
            valores_disponiveis,
            ["perfil-admin", "perfil-fin", "perfil-gestor"],
            "CT004 [RN2]: somente perfis ativos devem ser apresentados.",
        )

        self.assertEqual(self._estado("perfil-admin"), "Já associado")
        self.assertEqual(self._estado("perfil-fin"), "Disponível")
        self.assertEqual(self._resumo("current"), "1")
        self.assertEqual(self._resumo("selected"), "1")
        self._checkbox("perfil-admin").click()
        self._checkbox("perfil-fin").click()
        self._checkbox("perfil-gestor").click()
        self.assertEqual(self._estado("perfil-admin"), "Será removido")
        self.assertEqual(self._estado("perfil-fin"), "Será associado")
        self.assertEqual(self._resumo("current"), "1")
        self.assertEqual(self._resumo("selected"), "2")
        self.assertEqual(self._resumo("removed"), "1")
        self.assertIn("não serão salvas", self.navegador.find_element(By.TAG_NAME, "body").text)

        self.navegador.find_element(
            By.CSS_SELECTOR,
            'button[type="submit"]',
        ).click()

        mensagem = WebDriverWait(self.navegador, 5).until(
            lambda navegador: navegador.find_element(
                By.CLASS_NAME,
                "mensagem-sucesso",
            )
        )

        self.assertTrue(mensagem.is_displayed())

        selecionados = [
            checkbox.get_attribute("value")
            for checkbox in self.navegador.find_elements(By.CSS_SELECTOR, 'input[name="perfis"]:checked')
        ]

        self.assertEqual(
            selecionados,
            ["perfil-fin", "perfil-gestor"],
        )

        usuarios = json.loads(
            (self.data_dir / "usuarios.json").read_text(
                encoding="utf-8"
            )
        )

        usuario = usuarios[0]

        self.assertEqual(
            usuario["perfis"],
            ["perfil-fin", "perfil-gestor"],
        )
        self.assertEqual(usuario["token_version"], 1)

    def test_indicadores_de_perfis_atualizam_antes_do_salvamento(self):
        self.navegador.get(f"{self.url_base}/usuarios/?q=conta.alvo@example.com")
        self.navegador.find_element(
            By.CSS_SELECTOR,
            'tr[data-usuario-id="usuario-alvo"] a[data-acao="perfis"]',
        ).click()

        self._checkbox("perfil-fin").click()
        self.assertEqual(self._estado("perfil-fin"), "Será associado")
        self.assertEqual(self._resumo("selected"), "2")
        self._checkbox("perfil-admin").click()
        self.assertEqual(self._estado("perfil-admin"), "Será removido")
        self.assertEqual(self._resumo("removed"), "1")
        self.assertEqual(self._resumo("selected"), "1")

    def _checkbox(self, profile_id):
        return self.navegador.find_element(By.CSS_SELECTOR, f'input[name="perfis"][value="{profile_id}"]')

    def _estado(self, profile_id):
        status = self.navegador.find_element(By.CSS_SELECTOR, f'[data-profile-id="{profile_id}"] [data-profile-status]')
        return status.find_element(By.CSS_SELECTOR, "[data-status-text]").text

    def _resumo(self, key):
        return self.navegador.find_element(By.CSS_SELECTOR, f'[data-summary="{key}"]').text


if __name__ == "__main__":
    unittest.main()
