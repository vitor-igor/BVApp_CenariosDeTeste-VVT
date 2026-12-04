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


class GestaoPerfisFuncionalTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.diretorio_temporario = tempfile.TemporaryDirectory()
        cls.data_dir = Path(cls.diretorio_temporario.name)

        (cls.data_dir / "perfis.json").write_text(
            json.dumps([{
                "id": "perfil-admin",
                "nome": "Administrador do sistema",
                "status": "ATIVO",
                "excluido": False,
                "funcionalidades": ["rf02025-gestao-usuarios", "rf02026-perfis-associados", "rf02013-gestao-perfis", "rf02014-configurar-funcionalidades", "rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"],
            }], ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

        (cls.data_dir / "usuarios.json").write_text(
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
        (self.data_dir / "perfis.json").write_text(
            json.dumps([{
                "id": "perfil-admin",
                "nome": "Administrador do sistema",
                "status": "ATIVO",
                "excluido": False,
                "funcionalidades": ["rf02025-gestao-usuarios", "rf02026-perfis-associados", "rf02013-gestao-perfis", "rf02014-configurar-funcionalidades", "rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"],
            }], ensure_ascii=False, indent=4),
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

    def test_cadastrar_consultar_atualizar_e_excluir_perfil(self):
        # Cenário: CT002 - Gerenciar perfis de acesso.
        # Fluxos: [FP] (cadastro), [A2] (atualização) e [A3] (exclusão lógica).
        #
        # Pré-condições: Administrador autenticado e nome ainda não utilizado.
        # O método cadastra com status omitido e verifica o padrão Ativo [FP],
        # seleciona o novo perfil na lista, atualiza descrição/status e consulta
        # o resultado [A2], depois exclui logicamente e pesquisa sua ausência [A3].
        # A pesquisa por trecho e a ordenação de CT002 [A1] não são exercitadas.

        self.navegador.get(
            f"{self.url_base}/perfis/novo/"
        )

        # CT002 [FP], passos 1-2: o Administrador acessa o cadastro e informa
        # nome e descrição. O status é omitido, conforme a pré-condição do fluxo.
        self.navegador.find_element(
            By.NAME,
            "nome",
        ).send_keys("PERFIL_TESTE_VVT")

        self.navegador.find_element(
            By.NAME,
            "descricao",
        ).send_keys(
            "Perfil criado para validar o gerenciamento de acessos."
        )

        self.navegador.find_element(
            By.CSS_SELECTOR,
            'button[type="submit"]',
        ).click()

        # CT002 [FP], passos 4-6: o sistema confirma o cadastro e deve criar o
        # perfil como Ativo porque o campo Status foi omitido. A linha encontrada
        # na lista e a asserção abaixo verificam nome e status resultantes.
        linhas = WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: navegador.find_elements(
                By.CSS_SELECTOR,
                "tr[data-perfil-id]",
            )
        )
        linha = next(row for row in linhas if "PERFIL_TESTE_VVT" in row.text)

        self.assertIn("PERFIL_TESTE_VVT", linha.text)
        self.assertIn("Ativo", linha.text)

        # CT002 [A2], passos 1-4: o Administrador seleciona na listagem o perfil
        # recém-criado, abre a edição, altera descrição/status e confirma. O nome
        # não é alterado; não se executa a busca por trecho de [A1] neste método.
        linha.find_element(By.CSS_SELECTOR, 'a[data-acao="editar"]').click()

        campo_descricao = self.navegador.find_element(
            By.NAME,
            "descricao",
        )

        campo_descricao.clear()
        campo_descricao.send_keys(
            "Descrição atualizada para o cenário de teste."
        )

        Select(
            self.navegador.find_element(
                By.NAME,
                "status",
            )
        ).select_by_value("INATIVO")

        url_edicao = self.navegador.current_url

        self.navegador.find_element(
            By.CSS_SELECTOR,
            'button[type="submit"]',
        ).click()

        WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: (
                navegador.current_url != url_edicao
                and navegador.current_url.endswith("/perfis/")
            )
        )

        # CT002 [A2], passos 5-7: depois de salvar, a consulta da lista deve
        # refletir a descrição e o status Inativo persistidos.
        linhas = WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: navegador.find_elements(
                By.CSS_SELECTOR,
                "tr[data-perfil-id]",
            )
        )
        linha = next(
            row for row in linhas
            if "Descrição atualizada para o cenário de teste." in row.text
        )

        self.assertIn(
            "Descrição atualizada para o cenário de teste.",
            linha.text,
        )

        self.assertIn("Inativo", linha.text)

        # CT002 [A3], passos 1-4: solicita exclusão lógica e pesquisa o perfil.
        # A asserção final verifica que ele não aparece nas consultas usuais.
        linha_antiga = linha

        linha.find_element(
            By.CSS_SELECTOR,
            'form[data-acao="excluir"] button[type="submit"]',
        ).click()

        # Aguarda a remoção da linha anterior do DOM.
        WebDriverWait(
            self.navegador,
            5,
        ).until(
            EC.staleness_of(linha_antiga)
        )

        # Pesquisa pelo perfil excluído.
        self.navegador.get(
            f"{self.url_base}/perfis/?q=PERFIL_TESTE_VVT"
        )

        WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: len(
                navegador.find_elements(
                    By.CSS_SELECTOR,
                    "tr[data-perfil-id]",
                )
            ) == 0
        )

        linhas = self.navegador.find_elements(
            By.CSS_SELECTOR,
            "tr[data-perfil-id]",
        )

        self.assertEqual(
            len(linhas),
            0,
            "CT002 [A3]: perfil excluído logicamente não deve aparecer "
            "nas consultas usuais.",
        )


if __name__ == "__main__":
    unittest.main()
