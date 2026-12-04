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
        # Pré-condição: Administrador autenticado. A automação abre diretamente
        # a URL do formulário, sem acionar o menu de Gestão de Usuários. O sistema
        # deve identificar a página como cadastro; campos e envio são cobertos
        # por métodos separados.

        self.preparar_sessao_como_administrador()

        self.navegador.get(
            f"{self.url_base}/usuarios/novo/"
        )

        # O título visível deve permitir à pessoa reconhecer a operação aberta.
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
        # Pré-condições: Administrador autenticado e perfil ativo disponível. A
        # pessoa abre diretamente a URL do formulário; este método verifica os
        # controles do passo 2 de [FP], sem submeter dados ou cobrir validações
        # dos fluxos alternativos.

        self.preparar_sessao_como_administrador()

        self.navegador.get(
            f"{self.url_base}/usuarios/novo/"
        )

        # O sistema deve solicitar os dados principais para criar a conta.
        self.verificar_controle(
            "nome",
            "input",
            "text",
        )

        # E-mail e senha também são necessários para uma conta utilizável.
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

        # Status e CPF são apresentados para os casos previstos no cenário;
        # este método não envia CPF nem altera o status.
        self.verificar_controle(
            "cpf",
            "input",
            "text",
        )

        self.verificar_controle(
            "status",
            "select",
        )

        # A seleção de perfis permite associar os acessos à nova conta.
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
        # Pré-condições: Administrador autenticado e e-mail ainda não cadastrado.
        # A automação abre diretamente a URL de cadastro (sem navegar pelo menu),
        # preenche os dados de [FP], confirma e verifica o padrão Ativo e a
        # mensagem de sucesso. As rejeições alternativas não são exercitadas.
        self.preparar_sessao_como_administrador()

        self.navegador.get(
            f"{self.url_base}/usuarios/novo/"
        )

        # A pessoa informa os dados obrigatórios e deixa CPF sem preenchimento,
        # como estabelece o fluxo principal.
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

        # O sistema oferece o perfil ativo disponível e a pessoa o seleciona.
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

        # O status deve iniciar como Ativo; o teste confirma o valor padrão sem
        # alterá-lo antes do envio.
        self.navegador.find_element(
            By.CSS_SELECTOR,
            'button[type="submit"]',
        ).click()

        # Após confirmar, espera-se que o sistema informe a criação da conta.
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
        # Pré-condições: Administrador autenticado, e-mail ainda não cadastrado
        # e perfil ativo disponível. A conta criada abaixo é dado de apoio; o
        # resultado do cadastro [FP] é verificado separadamente por
        # test_cadastrar_usuario_pelo_fluxo_principal.
        # Este método pesquisa por e-mail [A1], altera nome/e-mail/status [A2] e
        # exclui logicamente a conta antes de consultar novamente [A3]. Filtros
        # por cooperado/perfil e ordenação de [A1] não são exercitados.
        self.preparar_sessao_como_administrador()

        # Preparação pela interface: o Administrador informa dados obrigatórios
        # e um perfil ativo para produzir a conta que os fluxos seguintes usam.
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

        # CT001 [A1], passos 1-4: pesquisa a conta pelo e-mail e verifica seu
        # nome nos resultados; os demais filtros/ordenações não são exercitados aqui.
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

        # CT001 [A2], passos 1-2: abre os dados da conta localizada.
        linha.find_element(
            By.CSS_SELECTOR,
            'a[data-acao="editar"]',
        ).click()

        # CT001 [A2], passos 3-7: atualiza nome/e-mail, confirma e verifica os dados.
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

        # CT001 [A2], passos 3-7: altera o status para Inativo e consulta a conta
        # novamente para verificar que a listagem apresenta o novo status.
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

        # CT001 [A3], passos 1-4: solicita exclusão lógica e pesquisa novamente;
        # a consulta vazia é a evidência verificada. Login pós-exclusão é CT007 [A4].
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
            "CT001 [A3]: usuário excluído logicamente não deve aparecer "
            "na consulta usual.",
        )


if __name__ == "__main__":
    unittest.main()
