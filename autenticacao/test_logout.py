import json
import tempfile
import unittest

from pathlib import Path

from werkzeug.security import generate_password_hash

from config import create_app


class LogoutTest(unittest.TestCase):

    def setUp(self):
        self.diretorio_temporario = tempfile.TemporaryDirectory()
        self.diretorio_dados = Path(self.diretorio_temporario.name)

        self._criar_dados()

        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "chave-de-teste",
            "DATA_DIR": str(self.diretorio_dados),
        })

        self.client = self.app.test_client()

        # Pré-condição CT009: usuário autenticado e sessão ativa.
        resposta = self.client.post(
            "/login/",
            data={
                "email": "usuario@example.com",
                "senha": "Senha@1234",
                "perfil": "perfil-1",
            },
            follow_redirects=True,
        )

        self.assertEqual(resposta.status_code, 200)

    def tearDown(self):
        self.diretorio_temporario.cleanup()

    def _salvar_json(self, nome_arquivo, dados):
        caminho = self.diretorio_dados / nome_arquivo

        with caminho.open("w", encoding="utf-8") as arquivo:
            json.dump(dados, arquivo, ensure_ascii=False, indent=4)

    def _ler_json(self, nome_arquivo):
        caminho = self.diretorio_dados / nome_arquivo

        with caminho.open("r", encoding="utf-8") as arquivo:
            return json.load(arquivo)

    def _criar_dados(self):
        usuarios = [
            {
                "id": "usuario-1",
                "nome": "Usuário Teste",
                "email": "usuario@example.com",
                "senha_hash": generate_password_hash("Senha@1234"),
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
                "funcionalidades": ["rf02028-alterar-senha"],
                "excluido": False,
            }
        ]

        funcionalidades = [
            {
                "id": "rf02028-alterar-senha",
                "nome": "Funcionalidade A",
                "descricao": "Funcionalidade de teste.",
            }
        ]

        self._salvar_json("usuarios.json", usuarios)
        self._salvar_json("perfis.json", perfis)
        self._salvar_json("funcionalidades.json", funcionalidades)

    def _obter_cookie_sessao(self):
        nome_cookie = self.app.config["SESSION_COOKIE_NAME"]
        cookie = self.client.get_cookie(nome_cookie)

        self.assertIsNotNone(cookie)

        return cookie.value

    def test_logout_limpa_sessao_e_redireciona_para_login(self):
        # CT009 — FP, passos 1 a 4:
        # 1. O usuário aciona a opção Sair.
        # 2. O sistema encerra a sessão ativa.
        # 3. O sistema invalida o token utilizado.
        # 4. O sistema encaminha o usuário à tela de login.

        resposta = self.client.post(
            "/logout/",
            follow_redirects=False,
        )

        self.assertEqual(resposta.status_code, 302)
        self.assertIn("/login/", resposta.headers["Location"])

        with self.client.session_transaction() as sessao:
            self.assertNotIn("usuario_id", sessao)
            self.assertNotIn("perfil_ativo", sessao)
            self.assertNotIn("token_version", sessao)

        usuarios = self._ler_json("usuarios.json")
        usuario = usuarios[0]

        # A versão deve ser incrementada para invalidar sessões antigas.
        self.assertEqual(usuario["token_version"], 1)

    def test_rejeitar_reutilizacao_do_token_apos_logout(self):
        # CT009 — A1, passos 1 a 3:
        # 1. O usuário tenta reutilizar o token anterior ao logout.
        # 2. O sistema rejeita a requisição.
        # 3. O acesso ao recurso protegido não é concedido.

        cookie_antigo = self._obter_cookie_sessao()

        self.client.post("/logout/", follow_redirects=False)

        # Simula outro cliente tentando reutilizar o cookie antigo.
        cliente_com_cookie_antigo = self.app.test_client()

        cliente_com_cookie_antigo.set_cookie(
            self.app.config["SESSION_COOKIE_NAME"],
            cookie_antigo,
        )

        resposta = cliente_com_cookie_antigo.get(
            "/perfil/ativo/",
            follow_redirects=False,
        )

        self.assertEqual(resposta.status_code, 302)
        self.assertIn("/login/", resposta.headers["Location"])

        with cliente_com_cookie_antigo.session_transaction() as sessao:
            self.assertNotIn("usuario_id", sessao)


if __name__ == "__main__":
    unittest.main()