import json
import tempfile
import unittest
from pathlib import Path
from threading import Thread

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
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
            {"id": "rf02013-gestao-perfis", "nome": "Funcionalidade A"},
            {"id": "rf02014-configurar-funcionalidades", "nome": "Funcionalidade B"},
            {"id": "rf02025-gestao-usuarios", "nome": "Funcionalidade C"},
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

        # Verifica a seleção inicial A+B.
        seletor = Select(
            WebDriverWait(
                self.navegador,
                5,
            ).until(
                lambda navegador: navegador.find_element(
                    By.NAME,
                    "funcionalidades",
                )
            )
        )

        selecionados = [
            opcao.get_attribute("value")
            for opcao in seletor.all_selected_options
        ]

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

        seletor = Select(
            WebDriverWait(
                self.navegador,
                5,
            ).until(
                lambda navegador: navegador.find_element(
                    By.NAME,
                    "funcionalidades",
                )
            )
        )

        selecionados = [
            opcao.get_attribute("value")
            for opcao in seletor.all_selected_options
        ]

        self.assertEqual(
            selecionados,
            ["rf02013-gestao-perfis", "rf02014-configurar-funcionalidades"],
        )

        # Segunda configuração: substituir A+B por B+C.
        seletor.deselect_all()
        seletor.select_by_value("rf02014-configurar-funcionalidades")
        seletor.select_by_value("rf02025-gestao-usuarios")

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

        seletor = Select(
            WebDriverWait(
                self.navegador,
                5,
            ).until(
                lambda navegador: navegador.find_element(
                    By.NAME,
                    "funcionalidades",
                )
            )
        )

        selecionados = [
            opcao.get_attribute("value")
            for opcao in seletor.all_selected_options
        ]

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


if __name__ == "__main__":
    unittest.main()
