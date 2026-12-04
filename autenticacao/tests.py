import json
import tempfile
import unittest
from pathlib import Path

from werkzeug.security import generate_password_hash

from config import create_app


class LoginTest(unittest.TestCase):

    def setUp(self):
        self.diretorio_temporario = tempfile.TemporaryDirectory()
        self.addCleanup(self.diretorio_temporario.cleanup)

        self.data_dir = Path(self.diretorio_temporario.name)

        self.arquivo_usuarios = self.data_dir / "usuarios.json"
        self.arquivo_perfis = self.data_dir / "perfis.json"
        self.arquivo_funcionalidades = (
            self.data_dir / "funcionalidades.json"
        )

        senha_hash = generate_password_hash("Senha@1234")

        self._salvar(self.arquivo_usuarios, [
            {
                "id": "usuario-ativo",
                "nome": "Usuário Teste",
                "email": "usuario@example.com",
                "senha_hash": senha_hash,
                "status": "ATIVO",
                "perfis": ["perfil-1", "perfil-inativo"],
                "token_version": 0,
                "excluido": False,
            },
            {
                "id": "usuario-inativo",
                "nome": "Usuário Inativo",
                "email": "inativo@example.com",
                "senha_hash": senha_hash,
                "status": "INATIVO",
                "perfis": ["perfil-1"],
                "token_version": 0,
                "excluido": False,
            },
        ])

        self._salvar(self.arquivo_perfis, [
            {
                "id": "perfil-1",
                "nome": "Gestor",
                "status": "ATIVO",
                "excluido": False,
                "funcionalidades": ["rf02027-meus-dados", "rf02028-alterar-senha"],
            },
            {
                "id": "perfil-inativo",
                "nome": "Perfil Inativo",
                "status": "INATIVO",
                "excluido": False,
                "funcionalidades": ["rf02029-meu-painel"],
            },
            {
                "id": "perfil-3",
                "nome": "Financeiro",
                "status": "ATIVO",
                "excluido": False,
                "funcionalidades": ["rf02029-meu-painel"],
            },
        ])

        self._salvar(self.arquivo_funcionalidades, [
            {"id": "rf02027-meus-dados", "nome": "Funcionalidade A"},
            {"id": "rf02028-alterar-senha", "nome": "Funcionalidade B"},
            {"id": "rf02029-meu-painel", "nome": "Funcionalidade C"},
        ])

        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "chave-de-teste",
            "DATA_DIR": str(self.data_dir),
        })

        self.cliente = self.app.test_client()

    def _salvar(self, arquivo, dados):
        arquivo.write_text(
            json.dumps(dados, ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

    def _post_login(
        self,
        email="usuario@example.com",
        senha="Senha@1234",
        perfil="perfil-1",
    ):
        return self.cliente.post(
            "/login/",
            data={
                "email": email,
                "senha": senha,
                "perfil": perfil,
            },
            follow_redirects=True,
        )

    def _assert_nao_autenticado(self):
        with self.cliente.session_transaction() as sessao:
            self.assertNotIn("usuario_id", sessao)

    def test_pagina_login_apresenta_campos_necessarios(self):
        # Cenário: CT007 - Realizar login.
        # Fluxo: [FP].
        #
        # Trecho:
        # 1. O usuário acessa a tela de login.
        # 2. O sistema apresenta os campos de e-mail, senha
        #    e seleção de perfil.

        resposta = self.cliente.get("/login/")

        self.assertEqual(resposta.status_code, 200)

        html = resposta.get_data(as_text=True)

        for campo in ("email", "senha", "perfil"):
            with self.subTest(campo=campo):
                self.assertIn(
                    f'name="{campo}"',
                    html,
                    f"CT007 [FP]: campo '{campo}' não apresentado.",
                )

        self.assertIn('type="email"', html)
        self.assertIn('type="password"', html)

    def test_login_valido_disponibiliza_funcionalidades_do_perfil(self):
        # Cenário: CT007 - Realizar login.
        # Fluxo: [FP].
        #
        # Trechos:
        # 3. O usuário informa e-mail e senha válidos e seleciona
        #    um perfil ativo associado à conta.
        # 4. Confirma o login.
        # 5. O sistema verifica credenciais, status da conta,
        #    associação e status do perfil.
        # 6. O sistema autentica, disponibiliza somente as
        #    funcionalidades do perfil e encaminha à tela inicial.

        resposta = self._post_login()

        self.assertEqual(resposta.status_code, 200)

        html = resposta.get_data(as_text=True)

        self.assertIn("Início", html)

        # O perfil selecionado possui A e B, mas não C.
        self.assertIn("Funcionalidade A", html)
        self.assertIn("Funcionalidade B", html)
        self.assertNotIn("Funcionalidade C", html)

        with self.cliente.session_transaction() as sessao:
            self.assertEqual(
                sessao["usuario_id"],
                "usuario-ativo",
            )
            self.assertEqual(
                sessao["perfil_ativo"],
                "perfil-1",
            )
            self.assertEqual(
                sessao["token_version"],
                0,
            )

    def test_login_recusa_email_ou_senha_incorretos(self):
        # Cenário: CT007 - Realizar login.
        # Fluxo: [A1] - E-mail ou senha incorretos.
        #
        # Trechos:
        # 1. O usuário informa e-mail inexistente ou senha
        #    que não corresponde à conta.
        # 2. Confirma o login.
        # 3. O sistema impede a autenticação e apresenta
        #    uma mensagem adequada, sem disponibilizar acesso.

        casos = [
            (
                "e-mail inexistente",
                "inexistente@example.com",
                "Senha@1234",
            ),
            (
                "senha incorreta",
                "usuario@example.com",
                "SenhaErrada@123",
            ),
        ]

        for descricao, email, senha in casos:
            with self.subTest(caso=descricao):
                resposta = self._post_login(
                    email=email,
                    senha=senha,
                )

                self.assertEqual(resposta.status_code, 200)

                html = resposta.get_data(as_text=True)

                self.assertIn(
                    "mensagem-erro",
                    html,
                    "CT007 [A1]: deve ser apresentada uma mensagem "
                    "de falha.",
                )

                self._assert_nao_autenticado()

    def test_login_recusa_conta_inativa(self):
        # Cenário: CT007 - Realizar login.
        # Fluxo: [A2] - Conta inativa.
        #
        # Trechos:
        # 1. O usuário informa credenciais válidas de uma conta
        #    com status Inativo.
        # 2. Confirma o login.
        # 3. O sistema impede a autenticação e informa que
        #    a conta não pode acessar o sistema enquanto inativa.

        resposta = self._post_login(
            email="inativo@example.com",
            senha="Senha@1234",
            perfil="perfil-1",
        )

        self.assertEqual(resposta.status_code, 200)

        html = resposta.get_data(as_text=True)

        self.assertIn("mensagem-erro", html)
        self._assert_nao_autenticado()

    def test_login_recusa_conta_excluida_logicamente_ct007(self):
        # Cenário: CT007 — RF02031 e RF02025.
        # Fluxo: [A4] — Conta excluída logicamente; passos 1–3.
        usuarios = json.loads(
            self.arquivo_usuarios.read_text(encoding="utf-8")
        )
        usuarios[0]["excluido"] = True
        self._salvar(self.arquivo_usuarios, usuarios)

        resposta = self._post_login()

        self.assertEqual(resposta.status_code, 200)
        self.assertIn("mensagem-erro", resposta.get_data(as_text=True))
        self._assert_nao_autenticado()

    def test_login_recusa_perfil_inativo(self):
        # Cenário: CT007 - Realizar login.
        # Fluxo: [A3] - Perfil inativo ou não associado.
        #
        # Trechos:
        # 1. O usuário informa credenciais válidas, mas seleciona
        #    um perfil associado que está Inativo.
        # 2. Confirma o login.
        # 3. O sistema impede a autenticação com o perfil selecionado.

        resposta = self._post_login(
            perfil="perfil-inativo",
        )

        self.assertEqual(resposta.status_code, 200)

        html = resposta.get_data(as_text=True)

        self.assertIn("mensagem-erro", html)
        self._assert_nao_autenticado()

    def test_login_recusa_perfil_nao_associado(self):
        # Cenário: CT007 - Realizar login.
        # Fluxo: [A3] - Perfil inativo ou não associado.
        #
        # Trechos:
        # 1. O usuário informa credenciais válidas, mas seleciona
        #    um perfil que não está associado à conta.
        # 2. Confirma o login.
        # 3. O sistema impede a autenticação com o perfil selecionado.

        resposta = self._post_login(
            perfil="perfil-3",
        )

        self.assertEqual(resposta.status_code, 200)

        html = resposta.get_data(as_text=True)

        self.assertIn("mensagem-erro", html)
        self._assert_nao_autenticado()


if __name__ == "__main__":
    unittest.main()
