import json
import tempfile
import unittest
from pathlib import Path
from threading import Thread

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from werkzeug.serving import make_server

from config import create_app


class PaginaCadastroUsuarioTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.diretorio_temporario = tempfile.TemporaryDirectory()
        cls.data_dir = Path(cls.diretorio_temporario.name)

        (cls.data_dir / "perfis.json").write_text(
            json.dumps([
                {"id": 1, "nome": "Gestor", "status": "ATIVO", "funcionalidades": ["rf02025-gestao-usuarios", "rf02026-perfis-associados", "rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"]},
                {"id": 2, "nome": "Perfil Inativo", "status": "INATIVO"},
            ], ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

        (cls.data_dir / "usuarios.json").write_text(
            "[]",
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
        # O ator Gestor é um usuário ativo real no armazenamento temporário.
        (self.data_dir / "usuarios.json").write_text(
            json.dumps([{
                "id": "gestor-teste",
                "nome": "Gestor de teste",
                "email": "gestor@example.com",
                "senha_hash": "hash-nao-usado",
                "status": "ATIVO",
                "perfis": ["1"],
                "token_version": 0,
                "excluido": False,
            }], ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

        opcoes = ChromeOptions()
        opcoes.add_argument("--disable-dev-shm-usage")
        opcoes.add_argument("--window-size=1440,900")

        self.navegador = webdriver.Chrome(options=opcoes)
        self.addCleanup(self.navegador.quit)

    def preparar_sessao_como_administrador(self):
        with self.app.test_client() as cliente:
            with cliente.session_transaction() as sessao:
                sessao["usuario_id"] = "gestor-teste"
                sessao["perfil_ativo"] = "1"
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

    def verificar_controle(self, nome, tag, tipo=None):
        controles = self.navegador.find_elements(
            By.NAME,
            nome,
        )

        self.assertEqual(
            len(controles),
            1,
            f"CT001: controle '{nome}' ausente ou duplicado.",
        )

        controle = controles[0]

        self.assertTrue(controle.is_displayed())
        self.assertEqual(controle.tag_name, tag)

        if tipo:
            self.assertEqual(
                controle.get_property("type"),
                tipo,
            )

        return controle

    def test_pagina_identifica_o_cadastro_de_usuarios(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [FP] - Cadastrar usuário.
        #
        # Trecho:
        # 1. O ator acessa a área de Gestão de Usuários
        #    e seleciona a opção de cadastro.
        #
        # Verificamos a identificação da página de cadastro.

        self.preparar_sessao_como_administrador()

        self.navegador.get(
            f"{self.url_base}/usuarios/novo/"
        )

        titulos = self.navegador.find_elements(
            By.TAG_NAME,
            "h1",
        )

        self.assertEqual(len(titulos), 1)
        self.assertTrue(titulos[0].is_displayed())
        self.assertEqual(
            titulos[0].text,
            "Cadastro de usuário",
        )

    def test_formulario_apresenta_campos_de_cadastro(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [FP] - Cadastrar usuário.
        #
        # Trecho:
        # 2. O sistema apresenta Nome, E-mail, Senha, Status,
        #    Perfis associados e CPF para associação com cooperado.
        #
        # Verificamos os controles HTML, não apenas seus textos.

        self.preparar_sessao_como_administrador()

        self.navegador.get(
            f"{self.url_base}/usuarios/novo/"
        )

        self.verificar_controle(
            "nome",
            "input",
            "text",
        )

        self.verificar_controle(
            "email",
            "input",
            "email",
        )

        self.verificar_controle(
            "senha",
            "input",
            "password",
        )

        self.verificar_controle(
            "cpf",
            "input",
            "text",
        )

        self.verificar_controle(
            "status",
            "select",
        )

        perfis = self.verificar_controle(
            "perfis",
            "select",
        )

        self.assertTrue(
            perfis.get_property("multiple"),
            "CT001: deve ser possível selecionar múltiplos perfis.",
        )

    def test_cadastrar_usuario_pelo_fluxo_principal(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [FP] - Cadastrar usuário.
        #
        # Trechos:
        # 3. O ator informa nome, e-mail, senha e seleciona
        #    um perfil ativo, deixando CPF e status sem preenchimento.
        # 4. O ator confirma o cadastro.
        # 5-6. O sistema valida os dados e cria a conta como Ativa.
        # 7. O sistema apresenta a confirmação do cadastro.

        self.preparar_sessao_como_administrador()

        self.navegador.get(
            f"{self.url_base}/usuarios/novo/"
        )

        self.navegador.find_element(
            By.NAME,
            "nome",
        ).send_keys("Usuário Teste Selenium")

        self.navegador.find_element(
            By.NAME,
            "email",
        ).send_keys("selenium.vvt@example.com")

        self.navegador.find_element(
            By.NAME,
            "senha",
        ).send_keys("Teste@1234")

        seletor_perfis = Select(
            self.navegador.find_element(
                By.NAME,
                "perfis",
            )
        )

        opcoes_perfis = [
            opcao.get_attribute("value")
            for opcao in seletor_perfis.options
        ]

        self.assertEqual(
            opcoes_perfis,
            ["1"],
            "CT001: somente o perfil ativo deve estar disponível.",
        )

        seletor_perfis.select_by_value("1")

        seletor_status = Select(
            self.navegador.find_element(
                By.NAME,
                "status",
            )
        )

        self.assertEqual(
            seletor_status.first_selected_option.get_attribute("value"),
            "ATIVO",
            "CT001: o status padrão deve ser Ativo.",
        )

        self.navegador.find_element(
            By.CSS_SELECTOR,
            'button[type="submit"]',
        ).click()

        mensagem = WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: navegador.find_element(
                By.CLASS_NAME,
                "mensagem-sucesso",
            )
        )

        self.assertTrue(mensagem.is_displayed())
        self.assertEqual(
            mensagem.text,
            "Usuário cadastrado com sucesso.",
        )

    def test_consultar_atualizar_inativar_e_excluir_usuario(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [FP].
        #
        # Trechos:
        # 8-9. O ator pesquisa pelo nome ou e-mail e encontra a conta.
        # 10-12. Atualiza nome e e-mail e verifica os dados atualizados.
        # 13-14. Altera o status da conta para Inativo.
        # 15-17. Solicita a exclusão lógica e verifica que a conta
        #        não aparece mais nas consultas usuais.

        self.preparar_sessao_como_administrador()

        # Cadastro inicial.
        self.navegador.get(
            f"{self.url_base}/usuarios/novo/"
        )

        self.navegador.find_element(
            By.NAME,
            "nome",
        ).send_keys("Usuário CRUD Selenium")

        self.navegador.find_element(
            By.NAME,
            "email",
        ).send_keys("selenium.crud@example.com")

        self.navegador.find_element(
            By.NAME,
            "senha",
        ).send_keys("Teste@1234")

        Select(
            self.navegador.find_element(
                By.NAME,
                "perfis",
            )
        ).select_by_value("1")

        self.navegador.find_element(
            By.CSS_SELECTOR,
            'button[type="submit"]',
        ).click()

        WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: (
                "Usuário cadastrado com sucesso."
                in navegador.page_source
            )
        )

        # Consulta pelo e-mail.
        self.navegador.get(
            f"{self.url_base}/usuarios/?q=selenium.crud@example.com"
        )

        linha = WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: navegador.find_element(
                By.CSS_SELECTOR,
                "tr[data-usuario-id]",
            )
        )

        self.assertIn(
            "Usuário CRUD Selenium",
            linha.text,
        )

        # Acessa a edição.
        linha.find_element(
            By.CSS_SELECTOR,
            'a[data-acao="editar"]',
        ).click()

        # Atualiza nome e e-mail.
        campo_nome = self.navegador.find_element(
            By.NAME,
            "nome",
        )
        campo_nome.clear()
        campo_nome.send_keys("Usuário CRUD Atualizado")

        campo_email = self.navegador.find_element(
            By.NAME,
            "email",
        )
        campo_email.clear()
        campo_email.send_keys("selenium.atualizado@example.com")

        url_edicao = self.navegador.current_url

        self.navegador.find_element(
            By.CSS_SELECTOR,
            'button[type="submit"]',
        ).click()

        # Aguarda a conclusão da atualização e o redirecionamento.
        WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: (
                navegador.current_url != url_edicao
                and navegador.current_url.endswith("/usuarios/")
            )
        )

        # Pesquisa novamente pelo e-mail atualizado.
        self.navegador.get(
            f"{self.url_base}/usuarios/?q=selenium.atualizado@example.com"
        )

        linha = WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: navegador.find_element(
                By.CSS_SELECTOR,
                "tr[data-usuario-id]",
            )
        )

        self.assertIn(
            "Usuário CRUD Atualizado",
            linha.text,
        )

        # Altera o status.
        seletor_status = WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: navegador.find_element(
                By.CSS_SELECTOR,
                'tr[data-usuario-id] form[data-acao="status"] select[name="status"]',
            )
        )

        Select(seletor_status).select_by_value("INATIVO")

        self.navegador.find_element(
            By.CSS_SELECTOR,
            'tr[data-usuario-id] form[data-acao="status"] button[type="submit"]',
        ).click()

        WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: navegador.current_url.endswith("/usuarios/")
        )

        # Verifica o status atualizado.
        self.navegador.get(
            f"{self.url_base}/usuarios/?q=selenium.atualizado@example.com"
        )

        linha = WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: navegador.find_element(
                By.CSS_SELECTOR,
                "tr[data-usuario-id]",
            )
        )

        self.assertIn("Inativo", linha.text)

        # Exclusão lógica.
        self.navegador.find_element(
            By.CSS_SELECTOR,
            'tr[data-usuario-id] form[data-acao="excluir"] button[type="submit"]',
        ).click()

        WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: navegador.current_url.endswith("/usuarios/")
        )

        # Pesquisa novamente pelo usuário excluído.
        self.navegador.get(
            f"{self.url_base}/usuarios/?q=selenium.atualizado@example.com"
        )

        WebDriverWait(
            self.navegador,
            5,
        ).until(
            lambda navegador: (
                "Nenhum usuário encontrado."
                in navegador.page_source
            )
        )

        linhas = self.navegador.find_elements(
            By.CSS_SELECTOR,
            "tr[data-usuario-id]",
        )

        self.assertEqual(
            len(linhas),
            0,
            "CT001 [FP]: usuário excluído logicamente não deve aparecer "
            "na consulta usual.",
        )


if __name__ == "__main__":
    unittest.main()
