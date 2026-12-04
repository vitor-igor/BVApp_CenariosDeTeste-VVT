import json
import tempfile
import unittest
from pathlib import Path

from werkzeug.security import generate_password_hash

from config import create_app


class PerfilAtivoTest(unittest.TestCase):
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

        # Pré-condição CT008: usuário autenticado com mais de um perfil.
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

    def _criar_dados(self):
        usuarios = [
            {
                "id": "usuario-1",
                "nome": "Usuário Teste",
                "email": "usuario@example.com",
                "senha_hash": generate_password_hash("Senha@1234"),
                "status": "ATIVO",
                "perfis": [
                    "perfil-1",
                    "perfil-2",
                    "perfil-inativo",
                ],
                "token_version": 0,
                "excluido": False,
            }
        ]

        perfis = [
            {
                "id": "perfil-1",
                "nome": "Administrador",
                "descricao": "Perfil inicial do usuário.",
                "status": "ATIVO",
                "funcionalidades": ["rf02027-meus-dados"],
                "excluido": False,
            },
            {
                "id": "perfil-2",
                "nome": "Financeiro",
                "descricao": "Segundo perfil ativo.",
                "status": "ATIVO",
                "funcionalidades": ["rf02028-alterar-senha"],
                "excluido": False,
            },
            {
                "id": "perfil-inativo",
                "nome": "Perfil Inativo",
                "descricao": "Perfil inativo associado.",
                "status": "INATIVO",
                "funcionalidades": ["rf02029-meu-painel"],
                "excluido": False,
            },
            {
                "id": "perfil-nao-associado",
                "nome": "Perfil Não Associado",
                "descricao": "Perfil ativo, mas não associado.",
                "status": "ATIVO",
                "funcionalidades": ["rf02029-meu-painel"],
                "excluido": False,
            },
        ]

        funcionalidades = [
            {
                "id": "rf02027-meus-dados",
                "nome": "Funcionalidade A",
                "descricao": "Funcionalidade do primeiro perfil.",
            },
            {
                "id": "rf02028-alterar-senha",
                "nome": "Funcionalidade B",
                "descricao": "Funcionalidade do segundo perfil.",
            },
            {
                "id": "rf02029-meu-painel",
                "nome": "Funcionalidade C",
                "descricao": "Funcionalidade de outro perfil.",
            },
        ]

        self._salvar_json("usuarios.json", usuarios)
        self._salvar_json("perfis.json", perfis)
        self._salvar_json("funcionalidades.json", funcionalidades)

    def _perfil_atual_da_sessao(self):
        with self.client.session_transaction() as sessao:
            return sessao.get("perfil_ativo")

    def _verificar_funcionalidades_do_inicio(self, esperada, nao_esperada):
        resposta = self.client.get("/inicio/")
        conteudo = resposta.get_data(as_text=True)

        self.assertEqual(resposta.status_code, 200)
        self.assertIn(esperada, conteudo)
        self.assertNotIn(nao_esperada, conteudo)

    def test_apresentar_apenas_perfis_ativos_associados(self):
        # CT008 — FP, passos 1 e 2:
        # O usuário aciona a alteração do perfil ativo.
        # O sistema apresenta os perfis ativos associados à conta.

        resposta = self.client.get("/perfil/ativo/")
        conteudo = resposta.get_data(as_text=True)

        self.assertEqual(resposta.status_code, 200)

        self.assertIn("perfil-1", conteudo)
        self.assertIn("perfil-2", conteudo)

        # RN1: perfis inativos ou não associados não devem ser apresentados.
        self.assertNotIn("perfil-inativo", conteudo)
        self.assertNotIn("perfil-nao-associado", conteudo)

    def test_trocar_perfil_atualiza_sessao_e_funcionalidades(self):
        # CT008 — FP, passos 3 a 7:
        # O usuário seleciona outro perfil ativo, confirma a troca
        # e verifica a atualização do contexto e das funcionalidades.

        self.assertEqual(
            self._perfil_atual_da_sessao(),
            "perfil-1",
        )

        resposta = self.client.post(
            "/perfil/ativo/",
            data={"perfil_id": "perfil-2"},
            follow_redirects=True,
        )

        self.assertEqual(resposta.status_code, 200)

        self.assertEqual(
            self._perfil_atual_da_sessao(),
            "perfil-2",
        )

        conteudo = resposta.get_data(as_text=True)

        self.assertIn("Funcionalidade B", conteudo)
        self.assertNotIn("Funcionalidade A", conteudo)

    def test_recusar_perfil_nao_associado_e_preservar_perfil_atual(self):
        # CT008 — A1:
        # O usuário tenta selecionar um perfil não associado.
        # O sistema recusa a troca e mantém o perfil anterior.

        self.assertEqual(
            self._perfil_atual_da_sessao(),
            "perfil-1",
        )

        self.client.post(
            "/perfil/ativo/",
            data={"perfil_id": "perfil-nao-associado"},
            follow_redirects=True,
        )

        self.assertEqual(
            self._perfil_atual_da_sessao(),
            "perfil-1",
        )

        self._verificar_funcionalidades_do_inicio(
            "Funcionalidade A",
            "Funcionalidade B",
        )

    def test_recusar_perfil_inativo_e_preservar_perfil_atual(self):
        # CT008 — A2:
        # O usuário tenta selecionar um perfil inativo associado à conta.
        # O sistema recusa a troca e mantém o perfil anterior.

        self.assertEqual(
            self._perfil_atual_da_sessao(),
            "perfil-1",
        )

        self.client.post(
            "/perfil/ativo/",
            data={"perfil_id": "perfil-inativo"},
            follow_redirects=True,
        )

        self.assertEqual(
            self._perfil_atual_da_sessao(),
            "perfil-1",
        )

        self._verificar_funcionalidades_do_inicio(
            "Funcionalidade A",
            "Funcionalidade B",
        )


if __name__ == "__main__":
    unittest.main()