import json
import tempfile
import unittest

from pathlib import Path
from werkzeug.security import generate_password_hash

from config import create_app


class DadosCadastraisTest(unittest.TestCase):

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

        # Pré-condição CT005: usuário autenticado.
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
            },
            {
                "id": "usuario-2",
                "nome": "Outro Usuário",
                "email": "existente@example.com",
                "senha_hash": senha_hash,
                "status": "ATIVO",
                "perfis": ["perfil-1"],
                "token_version": 0,
                "excluido": False,
            },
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
            },
            {
                "id": "cooperado-associado",
                "nome": "Cooperado Já Associado",
                "cpf": "22222222222",
                "status": "ATIVO",
                "usuario_id": "usuario-2",
                "excluido": False,
            },
            {
                "id": "cooperado-inativo",
                "nome": "Cooperado Inativo",
                "cpf": "33333333333",
                "status": "INATIVO",
                "usuario_id": None,
                "excluido": False,
            },
        ]

        self._salvar_json("usuarios.json", usuarios)
        self._salvar_json("perfis.json", perfis)
        self._salvar_json("funcionalidades.json", funcionalidades)
        self._salvar_json("cooperados.json", cooperados)

    def _usuario_atual(self):
        usuarios = self._ler_json("usuarios.json")

        return next(
            usuario
            for usuario in usuarios
            if usuario["id"] == "usuario-1"
        )

    def _cooperado(self, cooperado_id):
        cooperados = self._ler_json("cooperados.json")

        return next(
            cooperado
            for cooperado in cooperados
            if cooperado["id"] == cooperado_id
        )

    def _atualizar_dados(self, nome, email, cpf=""):
        return self.client.post(
            "/meus-dados/",
            data={
                "nome": nome,
                "email": email,
                "cpf": cpf,
            },
            follow_redirects=True,
        )

    def test_apresentar_dados_atuais_e_opcao_de_cpf(self):
        # CT005 — FP, passos 1 e 2:
        # O usuário acessa a atualização dos próprios dados.
        # O sistema apresenta nome, e-mail e opção de CPF,
        # pois a conta ainda não possui associação com cooperado.

        resposta = self.client.get("/meus-dados/")
        conteudo = resposta.get_data(as_text=True)

        self.assertEqual(resposta.status_code, 200)
        self.assertIn('name="nome"', conteudo)
        self.assertIn('name="email"', conteudo)
        self.assertIn('name="cpf"', conteudo)

        self.assertIn("Usuário Original", conteudo)
        self.assertIn("usuario@example.com", conteudo)

    def test_atualizar_dados_e_associar_cooperado(self):
        # CT005 — FP, passos 3 a 9:
        # O usuário altera nome e e-mail, informa CPF de cooperado
        # disponível, confirma e consulta os dados atualizados.

        resposta = self._atualizar_dados(
            nome="Nome Atualizado",
            email="atualizado@example.com",
            cpf="12345678901",
        )

        conteudo = resposta.get_data(as_text=True)

        self.assertEqual(resposta.status_code, 200)
        self.assertIn("mensagem-sucesso", conteudo)
        self.assertIn("Nome Atualizado", conteudo)
        self.assertIn("atualizado@example.com", conteudo)

        usuario = self._usuario_atual()
        cooperado = self._cooperado("cooperado-livre")

        self.assertEqual(usuario["nome"], "Nome Atualizado")
        self.assertEqual(usuario["email"], "atualizado@example.com")
        self.assertEqual(usuario["cooperado_id"], "cooperado-livre")
        self.assertEqual(usuario["cpf"], "12345678901")

        self.assertEqual(cooperado["usuario_id"], "usuario-1")

    def test_atualizar_dados_sem_informar_cpf(self):
        # CT005 — FP:
        # O usuário altera nome e e-mail sem informar CPF.
        # O sistema atualiza os dados sem criar associação.

        resposta = self._atualizar_dados(
            nome="Nome Sem Cooperado",
            email="sem.cooperado@example.com",
        )

        conteudo = resposta.get_data(as_text=True)

        self.assertEqual(resposta.status_code, 200)
        self.assertIn("mensagem-sucesso", conteudo)

        usuario = self._usuario_atual()

        self.assertEqual(usuario["nome"], "Nome Sem Cooperado")
        self.assertEqual(usuario["email"], "sem.cooperado@example.com")
        self.assertNotIn("cooperado_id", usuario)
        self.assertNotIn("cpf", usuario)

    def test_atualizar_proprios_dados_ignora_id_de_usuario_enviado_pelo_cliente(self):
        # CT005 — identidade da conta vem da sessão, nunca do formulário.
        usuarios_antes = self._ler_json("usuarios.json")
        usuario_b_antes = next(
            usuario for usuario in usuarios_antes if usuario["id"] == "usuario-2"
        )

        with self.client.session_transaction() as sessao:
            self.assertEqual(sessao.get("usuario_id"), "usuario-1")

        resposta = self.client.post(
            "/meus-dados/",
            data={
                "nome": "Conta A Atualizada",
                "email": "conta.a.atualizada@example.com",
                "usuario_id": "usuario-2",
            },
            follow_redirects=True,
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertIn("mensagem-sucesso", resposta.get_data(as_text=True))

        usuarios_depois = self._ler_json("usuarios.json")
        usuario_a_depois = next(
            usuario for usuario in usuarios_depois if usuario["id"] == "usuario-1"
        )
        usuario_b_depois = next(
            usuario for usuario in usuarios_depois if usuario["id"] == "usuario-2"
        )

        self.assertEqual(usuario_a_depois["nome"], "Conta A Atualizada")
        self.assertEqual(usuario_a_depois["email"], "conta.a.atualizada@example.com")
        self.assertEqual(usuario_b_depois, usuario_b_antes)

    def test_recusar_campos_obrigatorios_vazios_e_email_duplicado(self):
        # CT005 — A2:
        # O sistema recusa nome/e-mail vazios e e-mail de outra conta.
        # Em todos os casos, os dados anteriores são preservados.

        casos_invalidos = [
            ("", "novo@example.com"),
            ("Nome Válido", ""),
            ("Nome Válido", "existente@example.com"),
        ]

        for nome, email in casos_invalidos:
            with self.subTest(nome=nome, email=email):
                resposta = self._atualizar_dados(nome, email)
                conteudo = resposta.get_data(as_text=True)

                self.assertEqual(resposta.status_code, 200)
                self.assertIn("mensagem-erro", conteudo)

                usuario = self._usuario_atual()

                self.assertEqual(usuario["nome"], "Usuário Original")
                self.assertEqual(usuario["email"], "usuario@example.com")
                self.assertNotIn("cooperado_id", usuario)

    def test_recusar_cpf_inexistente_ou_cooperado_indisponivel(self):
        # CT005 — A3:
        # O CPF não corresponde a cooperado cadastrado ou pertence
        # a cooperado já associado a outra conta.
        # Os dados e vínculos anteriores permanecem preservados.

        cpfs_invalidos = [
            "00000000000",
            "22222222222",
        ]

        for cpf in cpfs_invalidos:
            with self.subTest(cpf=cpf):
                resposta = self._atualizar_dados(
                    nome="Tentativa de Atualização",
                    email="tentativa@example.com",
                    cpf=cpf,
                )

                conteudo = resposta.get_data(as_text=True)

                self.assertEqual(resposta.status_code, 200)
                self.assertIn("mensagem-erro", conteudo)

                usuario = self._usuario_atual()

                self.assertEqual(usuario["nome"], "Usuário Original")
                self.assertEqual(usuario["email"], "usuario@example.com")
                self.assertNotIn("cooperado_id", usuario)

    def test_nao_permitir_substituir_associacao_existente(self):
        # CT005 — A4:
        # Uma conta já associada tenta informar outro CPF.
        # O sistema não permite substituir o vínculo existente.

        usuarios = self._ler_json("usuarios.json")
        usuario = next(
            item for item in usuarios if item["id"] == "usuario-1"
        )

        usuario["cooperado_id"] = "cooperado-livre"
        usuario["cpf"] = "12345678901"
        self._salvar_json("usuarios.json", usuarios)

        cooperados = self._ler_json("cooperados.json")
        cooperado = next(
            item for item in cooperados
            if item["id"] == "cooperado-livre"
        )

        cooperado["usuario_id"] = "usuario-1"
        self._salvar_json("cooperados.json", cooperados)

        # O CPF não deve ser oferecido para edição quando já há vínculo.
        resposta_get = self.client.get("/meus-dados/")
        conteudo_get = resposta_get.get_data(as_text=True)

        self.assertEqual(resposta_get.status_code, 200)
        self.assertNotIn('name="cpf"', conteudo_get)

        # Mesmo enviando CPF manualmente, a substituição deve ser recusada.
        resposta_post = self._atualizar_dados(
            nome="Tentativa de Substituição",
            email="tentativa@example.com",
            cpf="22222222222",
        )

        conteudo_post = resposta_post.get_data(as_text=True)

        self.assertEqual(resposta_post.status_code, 200)
        self.assertIn("mensagem-erro", conteudo_post)

        usuario_atual = self._usuario_atual()

        self.assertEqual(
            usuario_atual["cooperado_id"],
            "cooperado-livre",
        )
        self.assertEqual(usuario_atual["cpf"], "12345678901")
        self.assertEqual(usuario_atual["nome"], "Usuário Original")
        self.assertEqual(usuario_atual["email"], "usuario@example.com")


if __name__ == "__main__":
    unittest.main()
