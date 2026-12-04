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
            "perfis": ["perfil-admin", "perfil-fin"],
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
        # Cenário: CT004 — RF02026, fluxo principal [FP], passos 1-11.
        # Pré-condições: Administrador autenticado; conta alvo associada a
        # Administrador e Financeiro; Gestor ativo e disponível; sessão anterior
        # válida com Financeiro ativo. O teste mantém Financeiro na substituição
        # e verifica a rejeição do cookie antigo; não executa [A1]-[A4].

        # Para cumprir a pré-condição, registra um cookie da conta alvo com
        # Financeiro ativo e token_version 0. Como Financeiro continuará associado,
        # a rejeição posterior depende da invalidação da versão antiga da sessão.
        with self.app.test_client() as cliente_alvo:
            with cliente_alvo.session_transaction() as sessao_alvo:
                sessao_alvo["usuario_id"] = "usuario-alvo"
                sessao_alvo["perfil_ativo"] = "perfil-fin"
                sessao_alvo["token_version"] = 0
            cookie_antigo = cliente_alvo.get_cookie(
                self.app.config["SESSION_COOKIE_NAME"]
            )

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
        # CT004 [FP], passos 1-2: a página deve mostrar os dois vínculos atuais e
        # oferecer somente perfis ativos para a nova seleção [RN2].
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
        self.assertEqual(self._estado("perfil-fin"), "Já associado")
        self.assertEqual(self._resumo("current"), "2")
        self.assertEqual(self._resumo("selected"), "2")
        # CT004 [FP], passos 3-4: o Administrador mantém Financeiro, remove
        # Administrador, adiciona Gestor e confirma a substituição dos vínculos.
        self._checkbox("perfil-admin").click()
        self._checkbox("perfil-gestor").click()
        self.assertEqual(self._estado("perfil-admin"), "Será removido")
        self.assertEqual(self._estado("perfil-fin"), "Já associado")
        self.assertEqual(self._estado("perfil-gestor"), "Será associado")
        self.assertEqual(self._resumo("current"), "2")
        self.assertEqual(self._resumo("selected"), "2")
        self.assertEqual(self._resumo("removed"), "1")
        self.assertIn("não serão salvas", self.navegador.find_element(By.TAG_NAME, "body").text)

        # CT004 [FP], passos 5-9: o sistema confirma a operação e apresenta
        # exatamente Financeiro e Gestor. A versão persistida também é atualizada,
        # mas a verificação decisiva da invalidação vem ao tentar usar o cookie.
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

        # CT004 [FP], passos 10-11: a conta alvo tenta acessar /inicio/ com o
        # cookie anterior. O redirecionamento ao login comprova que o acesso
        # desatualizado foi recusado.
        self.navegador.get(self.url_base)
        self.navegador.add_cookie({
            "name": cookie_antigo.key,
            "value": cookie_antigo.value,
            "path": "/",
        })
        self.navegador.get(f"{self.url_base}/inicio/")
        WebDriverWait(self.navegador, 5).until(
            lambda navegador: "/login/" in navegador.current_url
        )

    def test_indicadores_de_perfis_atualizam_antes_do_salvamento(self):
        # CT004 [FP], passos 2-3, parcialmente: confere estados e resumo da
        # seleção pendente; este teste não envia nem verifica a persistência.
        self.navegador.get(f"{self.url_base}/usuarios/?q=conta.alvo@example.com")
        self.navegador.find_element(
            By.CSS_SELECTOR,
            'tr[data-usuario-id="usuario-alvo"] a[data-acao="perfis"]',
        ).click()

        self._checkbox("perfil-admin").click()
        self.assertEqual(self._estado("perfil-admin"), "Será removido")
        self.assertEqual(self._estado("perfil-fin"), "Já associado")
        self.assertEqual(self._resumo("current"), "2")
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
