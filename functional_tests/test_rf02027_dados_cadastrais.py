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


class DadosCadastraisFuncionalTest(unittest.TestCase):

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

    def _ler_json(self, nome_arquivo):
        caminho = self.diretorio_dados / nome_arquivo

        with caminho.open("r", encoding="utf-8") as arquivo:
            return json.load(arquivo)

    def _criar_dados(self):
        senha_hash = generate_password_hash("Senha@1234")

        usuarios = [
            {
                "id": "usuario-1",
                "nome": "Usuário Original",
                "email": "usuario@example.com",
                "senha_hash": senha_hash,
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
                "funcionalidades": ["rf02027-meus-dados"],
                "excluido": False,
            }
        ]

        funcionalidades = [
            {
                "id": "rf02027-meus-dados",
                "nome": "Funcionalidade A",
                "descricao": "Funcionalidade de teste.",
            }
        ]

        cooperados = [
            {
                "id": "cooperado-livre",
                "nome": "Cooperado Disponível",
                "cpf": "12345678901",
                "status": "ATIVO",
                "usuario_id": None,
                "excluido": False,
            }
        ]

        self._salvar_json("usuarios.json", usuarios)
        self._salvar_json("perfis.json", perfis)
        self._salvar_json("funcionalidades.json", funcionalidades)
        self._salvar_json("cooperados.json", cooperados)

    def test_atualizar_proprios_dados_sem_informar_cpf(self):
        # Cenário: CT005 — RF02027, fluxo principal [FP], passos 1-7.
        # Pré-condições: usuário autenticado, conta ainda sem cooperado associado
        # e novo e-mail disponível. A automação deixa o CPF vazio, confirma a
        # atualização e verifica a mensagem, os valores reapresentados e a
        # persistência sem criar associação. As rejeições [A2]-[A4] não são
        # exercitadas por este método.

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

        # CT005 [FP], passos 1-2: a pessoa abre seus próprios dados; o sistema
        # deve apresentar nome/e-mail atuais e disponibilizar CPF, pois ainda
        # não existe vínculo com cooperado.
        self.navegador.find_element(
            By.LINK_TEXT, "Meus dados"
        ).click()

        self.espera.until(EC.url_contains("/meus-dados/"))

        campo_nome = self.navegador.find_element(By.NAME, "nome")
        campo_email = self.navegador.find_element(By.NAME, "email")
        campo_cpf = self.navegador.find_element(By.NAME, "cpf")

        self.assertEqual(
            campo_nome.get_attribute("value"),
            "Usuário Original",
        )
        self.assertEqual(
            campo_email.get_attribute("value"),
            "usuario@example.com",
        )

        # CT005 [FP], passos 3-4: altera nome/e-mail e mantém CPF vazio antes
        # de confirmar. O cenário principal não associa cooperado.
        campo_nome.clear()
        campo_nome.send_keys("Nome Atualizado")

        campo_email.clear()
        campo_email.send_keys("atualizado@example.com")

        # CT005 [FP], passo 4: a pessoa confirma a alteração de nome e e-mail,
        # sem informar CPF neste fluxo.
        self.navegador.find_element(
            By.CSS_SELECTOR, "button[type='submit']"
        ).click()

        self.espera.until(EC.url_contains("sucesso=1"))
        self.espera.until(
            EC.visibility_of_element_located(
                (By.CLASS_NAME, "mensagem-sucesso")
            )
        )

        # CT005 [FP], passos 5-7: o sistema aceita os campos válidos, confirma a
        # atualização e reapresenta os próprios dados. A persistência deve conter
        # nome/e-mail novos sem vínculo novo com cooperado.
        campo_nome_atualizado = self.espera.until(
            EC.visibility_of_element_located((By.NAME, "nome"))
        )

        campo_email_atualizado = self.navegador.find_element(
            By.NAME, "email"
        )

        self.assertEqual(
            campo_nome_atualizado.get_attribute("value"),
            "Nome Atualizado",
        )

        self.assertEqual(
            campo_email_atualizado.get_attribute("value"),
            "atualizado@example.com",
        )

        usuarios = self._ler_json("usuarios.json")
        usuario = next(
            item for item in usuarios if item["id"] == "usuario-1"
        )

        self.assertEqual(usuario["nome"], "Nome Atualizado")
        self.assertEqual(usuario["email"], "atualizado@example.com")
        self.assertNotIn("cooperado_id", usuario)

    def test_vincular_cooperado_por_cpf_fluxo_alternativo_a1(self):
        # Cenário: CT005 — RF02027, fluxo alternativo [A1], passos 1-5.
        # Pré-condições: usuário autenticado, conta sem associação e cooperado
        # cadastrado ainda disponível. A pessoa informa o CPF e o sistema deve
        # estabelecer o vínculo; este método não cobre a rejeição por CPF inválido
        # ou já associado dos fluxos [A3]-[A4].
        self.navegador.get(f"{self.url_base}/login/")
        self.navegador.find_element(By.NAME, "email").send_keys("usuario@example.com")
        self.navegador.find_element(By.NAME, "senha").send_keys("Senha@1234")
        Select(self.navegador.find_element(By.NAME, "perfil")).select_by_value("perfil-1")
        self.navegador.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
        self.espera.until(EC.url_contains("/inicio/"))

        # CT005 [A1], passos 1-3: o usuário acessa somente os próprios dados,
        # informa o CPF de cooperado livre e confirma os campos válidos.
        self.navegador.find_element(By.LINK_TEXT, "Meus dados").click()
        self.espera.until(EC.url_contains("/meus-dados/"))
        self.navegador.find_element(By.NAME, "nome").clear()
        self.navegador.find_element(By.NAME, "nome").send_keys("Nome Atualizado")
        self.navegador.find_element(By.NAME, "email").clear()
        self.navegador.find_element(By.NAME, "email").send_keys("atualizado@example.com")
        self.navegador.find_element(By.NAME, "cpf").send_keys("12345678901")
        self.navegador.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

        # CT005 [A1], passos 4-5: a mensagem confirma o salvamento e os arquivos
        # devem registrar a associação tanto na conta quanto no cooperado.
        self.espera.until(EC.url_contains("sucesso=1"))
        self.espera.until(EC.visibility_of_element_located((By.CLASS_NAME, "mensagem-sucesso")))
        usuario = next(item for item in self._ler_json("usuarios.json") if item["id"] == "usuario-1")
        cooperado = next(item for item in self._ler_json("cooperados.json") if item["id"] == "cooperado-livre")
        self.assertEqual(usuario["cooperado_id"], "cooperado-livre")
        self.assertEqual(cooperado["usuario_id"], "usuario-1")


if __name__ == "__main__":
    unittest.main()
