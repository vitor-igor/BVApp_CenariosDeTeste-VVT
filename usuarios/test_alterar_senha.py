import json
import tempfile
import unittest

from pathlib import Path
from werkzeug.security import (
    check_password_hash,
    generate_password_hash,
)

from config import create_app


class AlterarSenhaTest(unittest.TestCase):

    def setUp(self):
        self.diretorio_temporario = tempfile.TemporaryDirectory()
        self.diretorio_dados = Path(self.diretorio_temporario.name)

        self.senha_original = "Senha@1234"
        self._criar_dados()

        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "chave-de-teste",
            "DATA_DIR": str(self.diretorio_dados),
        })

        self.client = self.app.test_client()

        # Pré-condição CT006:
        # O usuário está autenticado, conhece a senha atual
        # e sua conta está ativa.
        resposta = self.client.post(
            "/login/",
            data={
                "email": "usuario@example.com",
                "senha": self.senha_original,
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
                "senha_hash": generate_password_hash(self.senha_original),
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

    def _usuario_atual(self):
        usuarios = self._ler_json("usuarios.json")

        return next(
            usuario
            for usuario in usuarios
            if usuario["id"] == "usuario-1"
        )

    def _enviar_alteracao(
        self,
        senha_atual,
        nova_senha,
        confirmacao_senha,
    ):
        return self.client.post(
            "/minha-senha/",
            data={
                "senha_atual": senha_atual,
                "nova_senha": nova_senha,
                "confirmacao_senha": confirmacao_senha,
            },
            follow_redirects=True,
        )

    def test_apresentar_campos_de_alteracao_de_senha(self):
        # CT006 — FP, passos 1 e 2:
        # O usuário acessa a opção de alteração de senha.
        # O sistema apresenta Senha Atual, Nova Senha
        # e Confirmação da Nova Senha.

        resposta = self.client.get("/minha-senha/")
        conteudo = resposta.get_data(as_text=True)

        self.assertEqual(resposta.status_code, 200)

        self.assertIn('name="senha_atual"', conteudo)
        self.assertIn('name="nova_senha"', conteudo)
        self.assertIn('name="confirmacao_senha"', conteudo)

    def test_alterar_senha_com_dados_validos(self):
        # CT006 — FP, passos 3 a 8:
        # O usuário informa a senha atual correta,
        # uma nova senha dentro da complexidade exigida,
        # repete a senha na confirmação e confirma a operação.
        # O sistema atualiza a senha e apresenta sucesso.

        nova_senha = "NovaSenha@123"

        resposta = self._enviar_alteracao(
            senha_atual=self.senha_original,
            nova_senha=nova_senha,
            confirmacao_senha=nova_senha,
        )

        conteudo = resposta.get_data(as_text=True)

        self.assertEqual(resposta.status_code, 200)
        self.assertIn("mensagem-sucesso", conteudo)

        usuario = self._usuario_atual()

        self.assertTrue(
            check_password_hash(
                usuario["senha_hash"],
                nova_senha,
            )
        )

        self.assertFalse(
            check_password_hash(
                usuario["senha_hash"],
                self.senha_original,
            )
        )

    def test_recusar_senha_atual_incorreta(self):
        # CT006 — A1, passos 1 a 4:
        # O usuário informa senha atual incorreta,
        # mas uma nova senha válida e confirmação idêntica.
        # O sistema recusa a alteração e preserva a senha anterior.

        resposta = self._enviar_alteracao(
            senha_atual="SenhaErrada@123",
            nova_senha="NovaSenha@123",
            confirmacao_senha="NovaSenha@123",
        )

        conteudo = resposta.get_data(as_text=True)

        self.assertEqual(resposta.status_code, 200)
        self.assertIn("mensagem-erro", conteudo)

        usuario = self._usuario_atual()

        self.assertTrue(
            check_password_hash(
                usuario["senha_hash"],
                self.senha_original,
            )
        )

    def test_recusar_nova_senha_fora_da_complexidade(self):
        # CT006 — A2, passos 1 a 4:
        # O usuário informa senha atual correta, mas uma nova senha
        # com menos de 8 caracteres ou sem uma das categorias exigidas.
        # O sistema recusa a alteração e preserva a senha anterior.
        #
        # RN1: mínimo de 8 caracteres, letras, números e especiais.

        senhas_invalidas = [
            "Ab1@",           # Menos de 8 caracteres.
            "NovaSenha123",   # Sem caractere especial.
            "NovaSenha@",     # Sem número.
            "12345678@",      # Sem letra.
        ]

        for nova_senha in senhas_invalidas:
            with self.subTest(nova_senha=nova_senha):
                resposta = self._enviar_alteracao(
                    senha_atual=self.senha_original,
                    nova_senha=nova_senha,
                    confirmacao_senha=nova_senha,
                )

                conteudo = resposta.get_data(as_text=True)

                self.assertEqual(resposta.status_code, 200)
                self.assertIn("mensagem-erro", conteudo)

                usuario = self._usuario_atual()

                self.assertTrue(
                    check_password_hash(
                        usuario["senha_hash"],
                        self.senha_original,
                    )
                )

    def test_recusar_confirmacao_diferente_da_nova_senha(self):
        # CT006 — A3, passos 1 a 4:
        # O usuário informa senha atual correta e nova senha válida,
        # mas a confirmação possui valor diferente.
        # O sistema recusa a alteração e preserva a senha anterior.
        #
        # RN2: confirmação idêntica à nova senha.

        resposta = self._enviar_alteracao(
            senha_atual=self.senha_original,
            nova_senha="NovaSenha@123",
            confirmacao_senha="OutraSenha@123",
        )

        conteudo = resposta.get_data(as_text=True)

        self.assertEqual(resposta.status_code, 200)
        self.assertIn("mensagem-erro", conteudo)

        usuario = self._usuario_atual()

        self.assertTrue(
            check_password_hash(
                usuario["senha_hash"],
                self.senha_original,
            )
        )


if __name__ == "__main__":
    unittest.main()