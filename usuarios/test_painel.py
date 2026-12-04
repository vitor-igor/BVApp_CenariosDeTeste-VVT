import json
import tempfile
import unittest

from pathlib import Path
from werkzeug.security import generate_password_hash

from config import create_app


class PainelUsuarioTest(unittest.TestCase):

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

        # Pré-condição CT010:
        # O usuário está autenticado e possui os perfis
        # Administrador e Cooperado associados à conta.
        resposta = self.client.post(
            "/login/",
            data={
                "email": "usuario@example.com",
                "senha": "Senha@1234",
                "perfil": "perfil-admin",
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
                "nome": "Conta de Maria",
                "email": "usuario@example.com",
                "senha_hash": generate_password_hash("Senha@1234"),
                "status": "ATIVO",
                "perfis": ["perfil-admin", "perfil-cooperado"],
                "cooperado_id": "cooperado-1",
                "cpf": "12345678901",
                "token_version": 0,
                "excluido": False,
            }
        ]

        perfis = [
            {
                "id": "perfil-admin",
                "nome": "Administrador",
                "descricao": "Perfil administrativo.",
                "status": "ATIVO",
                "funcionalidades": ["rf02029-meu-painel"],
                "excluido": False,
            },
            {
                "id": "perfil-cooperado",
                "nome": "Cooperado",
                "descricao": "Perfil de cooperado.",
                "status": "ATIVO",
                "funcionalidades": ["rf02029-meu-painel"],
                "excluido": False,
            },
        ]

        funcionalidades = [
            {
                "id": "rf02029-meu-painel",
                "nome": "Funcionalidade Administrativa",
                "descricao": "Funcionalidade de administrador.",
            },
            {
                "id": "rf02029-meu-painel",
                "nome": "Funcionalidade de Cooperado",
                "descricao": "Funcionalidade de cooperado.",
            },
        ]

        cooperados = [
            {
                "id": "cooperado-1",
                "nome": "Maria Cooperada",
                "cpf": "12345678901",
                "data_nascimento": "1985-04-20",
                "email": "maria.cooperada@example.com",
                "telefone": "(83) 99999-1111",
                "endereco": {
                    "logradouro": "Rua das Flores",
                    "numero": "123",
                    "bairro": "Centro",
                    "cidade": "João Pessoa",
                    "estado": "PB",
                    "cep": "58000-000",
                },
                "cargo": "Diretora",
                "usinas": [
                    {
                        "id": "usina-1",
                        "nome": "Usina Solar Norte",
                        "localizacao": "João Pessoa/PB",
                    }
                ],
                "unidades_consumidoras": [
                    {
                        "id": "uc-1",
                        "nome": "Unidade Consumidora Centro",
                        "numero_unidade_consumidora": "UC-001",
                        "endereco": "Rua das Flores, 123",
                    }
                ],
                "status": "ATIVO",
                "usuario_id": "usuario-1",
                "excluido": False,
            },
            {
                "id": "cooperado-2",
                "nome": "Cooperado de Outra Conta",
                "cpf": "99999999999",
                "data_nascimento": "1970-01-01",
                "email": "outro@example.com",
                "telefone": "(83) 98888-2222",
                "endereco": {
                    "logradouro": "Rua de Outra Pessoa",
                    "numero": "999",
                    "bairro": "Outro Bairro",
                    "cidade": "João Pessoa",
                    "estado": "PB",
                    "cep": "58000-999",
                },
                "cargo": "Conselheiro",
                "usinas": [],
                "unidades_consumidoras": [],
                "status": "ATIVO",
                "usuario_id": "usuario-2",
                "excluido": False,
            },
        ]

        self._salvar_json("usuarios.json", usuarios)
        self._salvar_json("perfis.json", perfis)
        self._salvar_json("funcionalidades.json", funcionalidades)
        self._salvar_json("cooperados.json", cooperados)

    def _selecionar_perfil(self, perfil_id):
        with self.client.session_transaction() as sessao:
            sessao["perfil_ativo"] = perfil_id

    def test_painel_administrativo_apresenta_dados_da_propria_conta(self):
        # CT010 — A1, passos 1 a 4:
        # O usuário acessa o próprio painel com perfil administrativo.
        # O sistema apresenta identificação, cabeçalho e barra lateral.
        # Apresenta nome, e-mail e perfis associados à própria conta.

        resposta = self.client.get("/painel/")
        conteudo = resposta.get_data(as_text=True)

        self.assertEqual(resposta.status_code, 200)

        # RN3: identificação, cabeçalho e barra lateral geral.
        self.assertIn("<header", conteudo)
        self.assertIn("<aside", conteudo)
        self.assertIn("Conta de Maria", conteudo)

        # RN2: dados cadastrais e perfis vinculados.
        self.assertIn("usuario@example.com", conteudo)
        self.assertIn("Administrador", conteudo)
        self.assertIn("Cooperado", conteudo)

        # O perfil administrativo apresenta os próprios dados,
        # não os detalhes pessoais de um cooperado.
        self.assertNotIn("Cooperado de Outra Conta", conteudo)

    def test_painel_cooperado_apresenta_dados_do_cooperado_associado(self):
        # CT010 — FP, passos 1 a 5:
        # O usuário acessa o painel com o perfil Cooperado ativo.
        # O sistema identifica o usuário e encontra seu cooperado.
        # Apresenta dados pessoais, contato, endereço, cargo,
        # usinas e unidades consumidoras associadas.
        # O usuário confere os dados do cooperado vinculado.

        self._selecionar_perfil("perfil-cooperado")

        resposta = self.client.get("/painel/")
        conteudo = resposta.get_data(as_text=True)

        self.assertEqual(resposta.status_code, 200)

        # RN3: identificação, cabeçalho e barra lateral geral.
        self.assertIn("<header", conteudo)
        self.assertIn("<aside", conteudo)
        self.assertIn("Conta de Maria", conteudo)

        # RN1: dados pessoais do cooperado associado.
        self.assertIn("Maria Cooperada", conteudo)
        self.assertIn("12345678901", conteudo)
        self.assertIn("1985-04-20", conteudo)

        # Dados de contato.
        self.assertIn("maria.cooperada@example.com", conteudo)
        self.assertIn("(83) 99999-1111", conteudo)

        # Endereço.
        self.assertIn("Rua das Flores", conteudo)
        self.assertIn("Centro", conteudo)
        self.assertIn("João Pessoa", conteudo)

        # Cargo.
        self.assertIn("Diretora", conteudo)

        # Usinas associadas.
        self.assertIn("Usina Solar Norte", conteudo)

        # Unidades consumidoras associadas.
        self.assertIn("Unidade Consumidora Centro", conteudo)
        self.assertIn("UC-001", conteudo)

        # Não apresentar dados de cooperado pertencente a outra conta.
        self.assertNotIn("Cooperado de Outra Conta", conteudo)
        self.assertNotIn("outro@example.com", conteudo)

    def test_cooperado_sem_associacao_nao_exibe_dados_de_outra_pessoa(self):
        # CT010 — A2, passos 1 a 4:
        # O usuário utiliza o perfil Cooperado, mas não possui
        # associação com um registro de cooperado.
        # O requisito não define conteúdo ou mensagem específicos.
        # Não presumimos uma mensagem nem dados de outra pessoa.

        usuarios = self._ler_json("usuarios.json")
        usuarios[0].pop("cooperado_id", None)
        usuarios[0].pop("cpf", None)
        self._salvar_json("usuarios.json", usuarios)

        cooperados = self._ler_json("cooperados.json")

        for cooperado in cooperados:
            if cooperado["id"] == "cooperado-1":
                cooperado["usuario_id"] = None

        self._salvar_json("cooperados.json", cooperados)

        self._selecionar_perfil("perfil-cooperado")

        resposta = self.client.get("/painel/")
        conteudo = resposta.get_data(as_text=True)

        self.assertEqual(resposta.status_code, 200)

        # A identificação geral da conta continua disponível.
        self.assertIn("Conta de Maria", conteudo)

        # Não deve apresentar dados de cooperado sem vínculo
        # nem dados de outro cooperado.
        self.assertNotIn("Maria Cooperada", conteudo)
        self.assertNotIn("Cooperado de Outra Conta", conteudo)
        self.assertNotIn("outro@example.com", conteudo)


if __name__ == "__main__":
    unittest.main()