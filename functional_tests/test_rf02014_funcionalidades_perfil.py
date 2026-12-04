import json
import tempfile
import unittest
from pathlib import Path
from threading import Thread

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from werkzeug.serving import make_server

from config import create_app


class FuncionalidadesPerfilFuncionalTest(unittest.TestCase):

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
        self.perfil = {
            "id": "perfil-teste",
            "nome": "PERFIL_TESTE_VVT",
            "descricao": "Perfil utilizado nos testes.",
            "status": "ATIVO",
            "excluido": False,
            "funcionalidades": ["rf02013-gestao-perfis", "rf02014-configurar-funcionalidades"],
        }

        funcionalidades = [
            {"id": "rf02013-gestao-perfis", "nome": "Funcionalidade A", "descricao": "Administrar perfis de acesso.", "requisito": "RF02013"},
            {"id": "rf02014-configurar-funcionalidades", "nome": "Funcionalidade B", "descricao": "Configurar funcionalidades por perfil.", "requisito": "RF02014"},
            {"id": "rf02025-gestao-usuarios", "nome": "Funcionalidade C", "descricao": "Cadastrar e administrar contas de usuário.", "requisito": "RF02025"},
        ]

        (self.data_dir / "perfis.json").write_text(
            json.dumps(
                [self.perfil, {
                    "id": "perfil-admin",
                    "nome": "Administrador do sistema",
                    "status": "ATIVO",
                    "excluido": False,
                    "funcionalidades": ["rf02025-gestao-usuarios", "rf02026-perfis-associados", "rf02013-gestao-perfis", "rf02014-configurar-funcionalidades", "rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"],
                }],
                ensure_ascii=False,
                indent=4,
            ),
            encoding="utf-8",
        )
        (self.data_dir / "usuarios.json").write_text(
            json.dumps([{
                "id": "usuario-admin",
                "nome": "Administrador de teste",
                "email": "admin@example.com",
                "status": "ATIVO",
                "senha_hash": "hash-nao-usado",
                "perfis": ["perfil-admin"],
                "token_version": 0,
                "excluido": False,
            }], ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

        (self.data_dir / "funcionalidades.json").write_text(
            json.dumps(
                funcionalidades,
                ensure_ascii=False,
                indent=4,
            ),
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

    def test_configurar_e_substituir_funcionalidades_do_perfil(self):
        # Cenário: CT003 - Definir funcionalidades disponíveis por perfil.
        # Fluxo: [FP].
        #
        # Trechos:
        # 1-2. O Administrador abre a configuração e verifica
        #      a seleção atual A+B.
        # 3-5. Salva A+B.
        # 6-7. Abre novamente e verifica a seleção persistida.
        # 8-11. Substitui A+B por B+C e verifica que A deixou
        #       de estar habilitada.
        #
        # Endereços e seletores são convenções da automação.

        url_configuracao = (
            f"{self.url_base}/perfis/perfil-teste/funcionalidades/"
        )

        # Acessa a listagem de perfis.
        self.navegador.get(
            f"{self.url_base}/perfis/"
        )

        linha = self.navegador.find_element(
            By.CSS_SELECTOR,
            'tr[data-perfil-id="perfil-teste"]',
        )

        link = linha.find_element(
            By.CSS_SELECTOR,
            'a[data-acao="funcionalidades"]',
        )

        link.click()

        self.assertEqual(self.navegador.find_element(By.TAG_NAME, "h1").text, "Configuração de funcionalidades")
        self.assertIn("PERFIL_TESTE_VVT", self.navegador.find_element(By.TAG_NAME, "body").text)

        # Verifica a seleção inicial A+B por meio dos cartões de catálogo.
        selecionados = self._selecionados()

        self.assertEqual(
            selecionados,
            ["rf02013-gestao-perfis", "rf02014-configurar-funcionalidades"],
        )

        # Primeira confirmação: A+B.
        self.navegador.find_element(
            By.CSS_SELECTOR,
            'button[type="submit"]',
        ).click()

        WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: navegador.find_element(
                By.CLASS_NAME,
                "mensagem-sucesso",
            )
        )

        # Reabre a configuração para confirmar a persistência.
        self.navegador.get(url_configuracao)

        selecionados = self._selecionados()

        self.assertEqual(
            selecionados,
            ["rf02013-gestao-perfis", "rf02014-configurar-funcionalidades"],
        )

        # Segunda configuração: substituir A+B por B+C.
        self._checkbox("rf02013-gestao-perfis").click()
        self._checkbox("rf02025-gestao-usuarios").click()

        self.navegador.find_element(
            By.CSS_SELECTOR,
            'button[type="submit"]',
        ).click()

        WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: navegador.find_element(
                By.CLASS_NAME,
                "mensagem-sucesso",
            )
        )

        # Consulta novamente a configuração persistida.
        # A navegação explícita evita reutilizar elementos antigos do DOM.
        self.navegador.get(url_configuracao)

        selecionados = self._selecionados()

        self.assertEqual(
            selecionados,
            ["rf02014-configurar-funcionalidades", "rf02025-gestao-usuarios"],
        )

        # Confirma também diretamente no JSON.
        perfis = json.loads(
            (self.data_dir / "perfis.json").read_text(
                encoding="utf-8"
            )
        )

        self.assertEqual(
            perfis[0]["funcionalidades"],
            ["rf02014-configurar-funcionalidades", "rf02025-gestao-usuarios"],
        )

        self.assertNotIn(
            "rf02013-gestao-perfis",
            perfis[0]["funcionalidades"],
        )

    def test_catalogo_e_resumo_mostram_estado_atual_e_alteracoes_pendentes(self):
        self._abrir_configuracao()
        texto = self.navegador.find_element(By.TAG_NAME, "body").text
        self.assertIn("Configuração de funcionalidades", texto)
        self.assertIn("PERFIL_TESTE_VVT", texto)
        self.assertIn("Funcionalidade A", texto)
        self.assertIn("Funcionalidade B", texto)
        self.assertIn("Funcionalidade C", texto)
        self.assertIn("Administrar perfis de acesso.", texto)
        self.assertIn("Cadastrar e administrar contas de usuário.", texto)

        self.assertEqual(self._estado("rf02013-gestao-perfis"), "Já vinculada")
        self.assertEqual(self._estado("rf02014-configurar-funcionalidades"), "Já vinculada")
        self.assertEqual(self._estado("rf02025-gestao-usuarios"), "Disponível")
        self.assertEqual(self._resumo("current"), "2")
        self.assertEqual(self._resumo("selected"), "2")
        self.assertEqual(self._resumo("removed"), "0")

        self._checkbox("rf02025-gestao-usuarios").click()
        self.assertEqual(self._estado("rf02025-gestao-usuarios"), "Será adicionada")
        self.assertEqual(self._resumo("selected"), "3")

        self._checkbox("rf02013-gestao-perfis").click()
        self.assertEqual(self._estado("rf02013-gestao-perfis"), "Será removida")
        self.assertEqual(self._estado("rf02014-configurar-funcionalidades"), "Já vinculada")
        self.assertEqual(self._resumo("current"), "2")
        self.assertEqual(self._resumo("selected"), "2")
        self.assertEqual(self._resumo("removed"), "1")
        self.assertIn("As alterações ainda não foram salvas", self.navegador.find_element(By.TAG_NAME, "body").text)

    def test_menu_separa_gestao_de_perfis_e_selecao_para_configurar(self):
        self.navegador.get(f"{self.url_base}/inicio/")
        links = {
            link.text: link.get_attribute("href")
            for link in self.navegador.find_elements(By.CSS_SELECTOR, "main section a")
        }
        self.assertTrue(links["Gestão de perfis"].endswith("/perfis/"))
        self.assertTrue(links["Configurar funcionalidades"].endswith("/perfis/configurar-funcionalidades/"))
        self.assertNotEqual(links["Gestão de perfis"], links["Configurar funcionalidades"])

        self.navegador.get(links["Configurar funcionalidades"])
        self.assertEqual(self.navegador.find_element(By.TAG_NAME, "h1").text, "Selecionar perfil")
        row = self.navegador.find_element(By.CSS_SELECTOR, 'tr[data-perfil-id="perfil-teste"]')
        self.assertIn("PERFIL_TESTE_VVT", row.text)
        self.assertIn("Ativo", row.text)
        self.assertIn("2", row.text)
        row.find_element(By.CSS_SELECTOR, 'a[data-acao="funcionalidades"]').click()
        self.assertIn("/perfis/perfil-teste/funcionalidades/", self.navegador.current_url)
        self.assertIn("PERFIL_TESTE_VVT", self.navegador.find_element(By.TAG_NAME, "body").text)

    def _abrir_configuracao(self):
        self.navegador.get(f"{self.url_base}/perfis/")
        linha = self.navegador.find_element(By.CSS_SELECTOR, 'tr[data-perfil-id="perfil-teste"]')
        linha.find_element(By.CSS_SELECTOR, 'a[data-acao="funcionalidades"]').click()
        WebDriverWait(self.navegador, 5).until(
            lambda navegador: navegador.find_element(By.CSS_SELECTOR, "fieldset#funcionalidades")
        )

    def _checkbox(self, feature_id):
        return self.navegador.find_element(
            By.CSS_SELECTOR,
            f'input[name="funcionalidades"][value="{feature_id}"]',
        )

    def _selecionados(self):
        return [
            item.get_attribute("value")
            for item in self.navegador.find_elements(By.CSS_SELECTOR, 'input[name="funcionalidades"]:checked')
        ]

    def _estado(self, feature_id):
        status = self.navegador.find_element(
            By.CSS_SELECTOR,
            f'[data-feature-id="{feature_id}"] [data-feature-status]',
        )
        return status.find_element(By.CSS_SELECTOR, "[data-status-text]").text

    def _resumo(self, key):
        return self.navegador.find_element(By.CSS_SELECTOR, f'[data-summary="{key}"]').text


if __name__ == "__main__":
    unittest.main()
