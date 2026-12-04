import json
import re
import tempfile
import unittest
from pathlib import Path

from werkzeug.security import check_password_hash

from config import create_app


class RespostaCadastroUsuarioTest(unittest.TestCase):
    def setUp(self):
        self.diretorio_temporario = tempfile.TemporaryDirectory()
        self.addCleanup(self.diretorio_temporario.cleanup)

        self.data_dir = Path(self.diretorio_temporario.name)

        self.arquivo_perfis = self.data_dir / "perfis.json"
        self.arquivo_usuarios = self.data_dir / "usuarios.json"

        # Pré-condição CT001: existe perfil ativo disponível.
        # O perfil inativo permite verificar a rejeição de associações inválidas.
        self._salvar_json(
            self.arquivo_perfis,
            [
                {"id": 1, "nome": "Gestor", "status": "ATIVO", "funcionalidades": ["rf02025-gestao-usuarios", "rf02026-perfis-associados", "rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"]},
                {"id": 2, "nome": "Perfil Inativo", "status": "INATIVO"},
            ],
        )
        self._salvar_json(self.arquivo_usuarios, [self._usuario_gestor()])

        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "chave-de-teste",
            "DATA_DIR": str(self.data_dir),
        })
        self.cliente = self.app.test_client()

        with self.cliente.session_transaction() as sessao:
            sessao["usuario_id"] = "usuario-gestor-teste"
            sessao["perfil_ativo"] = "1"
            sessao["token_version"] = 0

        self.arquivo_cooperados = self.data_dir / "cooperados.json"

        self._salvar_json(
            self.arquivo_cooperados,
            [
                {
                    "id": "coop-ativo",
                    "cpf": "11111111111",
                    "nome": "Cooperado Ativo",
                    "status": "ATIVO",
                    "usuario_id": None,
                },
                {
                    "id": "coop-inativo",
                    "cpf": "22222222222",
                    "nome": "Cooperado Inativo",
                    "status": "INATIVO",
                    "usuario_id": None,
                },
                {
                    "id": "coop-vinculado",
                    "cpf": "33333333333",
                    "nome": "Cooperado Vinculado",
                    "status": "ATIVO",
                    "usuario_id": "usuario-existente",
                },
            ],
        )

    def _salvar_json(self, arquivo, dados):
        dados = list(dados)
        if arquivo.name == "usuarios.json" and not any(
            usuario.get("id") == "usuario-gestor-teste" for usuario in dados
        ):
            dados.append(self._usuario_gestor())
        arquivo.write_text(
            json.dumps(dados, ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

    @staticmethod
    def _usuario_gestor():
        return {
            "id": "usuario-gestor-teste",
            "nome": "Gestor Responsável",
            "email": "gestor@example.com",
            "senha_hash": "hash-nao-usado",
            "status": "ATIVO",
            "perfis": ["1"],
            "token_version": 0,
            "excluido": False,
        }

    def _ler_usuarios(self):
        if not self.arquivo_usuarios.exists():
            return []

        return json.loads(self.arquivo_usuarios.read_text(encoding="utf-8"))

    def test_pagina_cadastro_responde_com_sucesso(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [FP] - Cadastrar usuário.
        # Trecho: passo 1 - o ator acessa a área de Gestão de Usuários
        # e seleciona a opção de cadastro.
        resposta = self.cliente.get("/usuarios/novo/")

        self.assertEqual(resposta.status_code, 200)

    def test_formulario_contem_campos_previstos_em_ct001(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [FP] - Cadastrar usuário.
        # Trecho: passo 2 - o sistema apresenta Nome, E-mail, Senha,
        # Status, Perfis associados e CPF para eventual associação.
        resposta = self.cliente.get("/usuarios/novo/")
        html = resposta.get_data(as_text=True)

        self.assertEqual(resposta.status_code, 200)

        for nome in ("nome", "email", "senha", "cpf", "status", "perfis"):
            with self.subTest(campo=nome):
                self.assertIn(f'name="{nome}"', html)

        self.assertIn('type="email"', html)
        self.assertIn('type="password"', html)
        self.assertIn("multiple", html)

        # Somente perfis ativos devem estar disponíveis para seleção.
        self.assertIn('value="1"', html)
        self.assertNotIn('value="2"', html)

    def test_cadastro_principal_cria_usuario_ativo_com_perfil(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [FP] - Cadastrar usuário.
        #
        # Trechos:
        # 3. O ator informa nome, e-mail, senha e seleciona um perfil ativo.
        #    Não informa CPF nem Status.
        # 4. O ator confirma o cadastro.
        # 5. O sistema valida os dados e a seleção de perfil ativo.
        # 6. A conta é criada como Ativa e associada ao perfil.
        # 7. O sistema apresenta a confirmação do cadastro.

        resposta = self.cliente.post(
            "/usuarios/novo/",
            data={
                "nome": "Usuário Teste VVT",
                "email": "teste.vvt.01@example.com",
                "senha": "Teste@1234",
                "perfis": ["1"],
            },
            follow_redirects=True,
        )

        self.assertEqual(resposta.status_code, 200)

        html = resposta.get_data(as_text=True)
        self.assertIn("Usuário cadastrado com sucesso.", html)

        usuarios = self._ler_usuarios()
        self.assertEqual(len(usuarios), 2)

        usuario = next(
            u for u in usuarios if u["email"] == "teste.vvt.01@example.com"
        )
        self.assertEqual(usuario["nome"], "Usuário Teste VVT")
        self.assertEqual(usuario["email"], "teste.vvt.01@example.com")
        self.assertEqual(usuario["status"], "ATIVO")
        self.assertEqual(usuario["perfis"], ["1"])

        # A senha não deve ser persistida em texto puro.
        self.assertNotIn("senha", usuario)
        self.assertTrue(
            check_password_hash(usuario["senha_hash"], "Teste@1234")
        )

    def test_cadastro_recusa_dados_invalidos_sem_criar_conta(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [A6] - Recusar cadastro com dados inválidos.
        #
        # Trechos:
        # 2. Em tentativas distintas, deixa Nome, E-mail ou Senha
        #    sem preenchimento, utiliza e-mail já cadastrado, informa
        #    senha fora da complexidade exigida ou não seleciona perfil ativo.
        # 3. O ator confirma cada tentativa.
        # 4. O sistema recusa a operação, informa o motivo e não cria a conta.

        dados_validos = {
            "nome": "Usuário Teste VVT",
            "email": "teste.vvt.02@example.com",
            "senha": "Teste@1234",
            "perfis": ["1"],
        }

        usuario_existente = {
            "id": "usuario-existente",
            "nome": "Usuário Existente",
            "email": "existente@example.com",
            "senha_hash": "hash-de-teste",
            "status": "ATIVO",
            "perfis": ["1"],
        }

        casos = [
            ("nome obrigatório", {"nome": ""}, "nome"),
            ("e-mail obrigatório", {"email": ""}, "e-mail"),
            ("senha obrigatória", {"senha": ""}, "senha"),
            (
                "e-mail duplicado",
                {"email": "existente@example.com"},
                "e-mail",
            ),
            ("senha sem caractere especial", {"senha": "Senha123"}, "senha"),
            ("nenhum perfil selecionado", {"perfis": []}, "perfil ativo"),
            ("perfil inativo", {"perfis": ["2"]}, "perfil ativo"),
        ]

        for descricao, alteracoes, motivo in casos:
            with self.subTest(caso=descricao):
                usuarios_anteriores = (
                    [usuario_existente]
                    if descricao == "e-mail duplicado"
                    else []
                )
                self._salvar_json(self.arquivo_usuarios, usuarios_anteriores)
                usuarios_antes = self._ler_usuarios()

                dados = dados_validos.copy()
                dados.update(alteracoes)

                resposta = self.cliente.post(
                    "/usuarios/novo/",
                    data=dados,
                    follow_redirects=True,
                )

                self.assertEqual(
                    resposta.status_code,
                    400,
                    f"CT001 [A6]: deveria recusar o caso '{descricao}'.",
                )

                html = resposta.get_data(as_text=True).lower()
                self.assertIn("mensagem-erro", html)
                self.assertIn(motivo, html)

                self.assertEqual(
                    self._ler_usuarios(),
                    usuarios_antes,
                    "CT001 [A6]: a operação inválida não pode criar "
                    "ou modificar contas.",
                )

    def _preparar_usuarios_para_consulta(self):
        self._salvar_json(
            self.arquivo_usuarios,
            [
                {
                    "id": "usuario-1",
                    "nome": "Conta Original",
                    "email": "original@example.com",
                    "senha_hash": "hash-teste",
                    "status": "ATIVO",
                    "perfis": ["1"],
                    "cpf": None,
                    "excluido": False,
                },
                {
                    "id": "usuario-2",
                    "nome": "Outra Conta",
                    "email": "outra@example.com",
                    "senha_hash": "hash-teste",
                    "status": "ATIVO",
                    "perfis": ["1"],
                    "cpf": None,
                    "excluido": False,
                },
            ],
        )

    def test_consultar_e_pesquisar_usuarios_por_nome_e_email(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [FP].
        #
        # Trechos:
        # 8. O ator acessa a consulta de usuários e pesquisa pelo nome
        #    ou e-mail da conta cadastrada.
        # 9. O sistema apresenta o usuário correspondente nos resultados.

        self._preparar_usuarios_para_consulta()

        resposta_nome = self.cliente.get(
            "/usuarios/?q=Conta Original"
        )
        self.assertEqual(resposta_nome.status_code, 200)

        html_nome = resposta_nome.get_data(as_text=True)
        self.assertIn("Conta Original", html_nome)
        self.assertNotIn("Outra Conta", html_nome)

        resposta_email = self.cliente.get(
            "/usuarios/?q=original@example.com"
        )
        self.assertEqual(resposta_email.status_code, 200)
        self.assertIn(
            "original@example.com",
            resposta_email.get_data(as_text=True),
        )

    def test_atualizar_nome_e_email_do_usuario(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [FP].
        #
        # Trechos:
        # 10. O ator seleciona a conta e atualiza o nome e o e-mail,
        #     utilizando um e-mail ainda não associado a outra conta.
        # 11. O ator confirma a atualização.
        # 12. O sistema salva os dados e apresenta a conta atualizada
        #     na consulta.

        self._preparar_usuarios_para_consulta()

        resposta = self.cliente.post(
            "/usuarios/usuario-1/editar/",
            data={
                "nome": "Conta Atualizada",
                "email": "atualizada@example.com",
            },
        )

        self.assertEqual(resposta.status_code, 302)

        usuarios = self._ler_usuarios()
        usuario = next(u for u in usuarios if u["id"] == "usuario-1")

        self.assertEqual(usuario["nome"], "Conta Atualizada")
        self.assertEqual(usuario["email"], "atualizada@example.com")

        consulta = self.cliente.get(
            "/usuarios/?q=atualizada@example.com"
        )
        self.assertEqual(consulta.status_code, 200)
        self.assertIn(
            "Conta Atualizada",
            consulta.get_data(as_text=True),
        )

    def test_atualizacao_recusa_email_duplicado(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [A8] - E-mail duplicado na atualização.
        #
        # Trechos:
        # 1. O ator edita uma conta e informa um e-mail que já pertence
        #    a outra conta.
        # 2. O sistema recusa a atualização e informa a duplicidade.
        # 3. Os dados anteriores da conta permanecem preservados.

        self._preparar_usuarios_para_consulta()

        resposta = self.cliente.post(
            "/usuarios/usuario-1/editar/",
            data={
                "nome": "Nome que não deve ser salvo",
                "email": "outra@example.com",
            },
        )

        self.assertEqual(resposta.status_code, 400)

        html = resposta.get_data(as_text=True)
        self.assertIn("mensagem-erro", html)
        self.assertIn("e-mail", html.lower())

        usuarios = self._ler_usuarios()
        usuario = next(u for u in usuarios if u["id"] == "usuario-1")

        self.assertEqual(usuario["nome"], "Conta Original")
        self.assertEqual(usuario["email"], "original@example.com")

    def test_alterar_status_do_usuario_para_inativo(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [FP].
        #
        # Trechos:
        # 13. O ator altera o status da conta para Inativo.
        # 14. O sistema salva a alteração de status.

        self._preparar_usuarios_para_consulta()

        resposta = self.cliente.post(
            "/usuarios/usuario-1/status/",
            data={"status": "INATIVO"},
        )

        self.assertEqual(resposta.status_code, 302)

        usuarios = self._ler_usuarios()
        usuario = next(u for u in usuarios if u["id"] == "usuario-1")

        self.assertEqual(usuario["status"], "INATIVO")

    def test_excluir_usuario_logicamente_e_remover_da_consulta(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [FP].
        #
        # Trechos:
        # 15. O ator solicita a exclusão lógica da conta.
        # 16. O sistema marca a conta como excluída logicamente e
        #     retira-a das consultas usuais.
        # 17. O ator pesquisa novamente pelo usuário e verifica
        #     que a conta não aparece nos resultados usuais.

        self._preparar_usuarios_para_consulta()

        resposta = self.cliente.post(
            "/usuarios/usuario-1/excluir/"
        )

        self.assertEqual(resposta.status_code, 302)

        usuarios = self._ler_usuarios()
        usuario = next(u for u in usuarios if u["id"] == "usuario-1")

        # A exclusão é lógica: o registro continua armazenado.
        self.assertTrue(usuario["excluido"])

        consulta = self.cliente.get(
            "/usuarios/?q=original@example.com"
        )
        self.assertEqual(consulta.status_code, 200)

        html = consulta.get_data(as_text=True)
        
        self.assertIn("Nenhum usuário encontrado.", html)

        self.assertNotIn(
            'data-usuario-id="usuario-1"',
            html,
            "CT001 [FP]: usuário excluído logicamente não deve aparecer "
            "nos resultados da consulta.",
        )
        

    def test_cadastro_vinculado_a_cooperado_ativo(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [A4] - Cadastro vinculado a cooperado ativo.
        #
        # Trechos:
        # 1. O ator informa CPF de cooperado ativo sem conta vinculada.
        # 2. Informa e-mail, senha válida e seleciona perfil ativo.
        # 3. O sistema utiliza o nome cadastrado para o cooperado.
        # 4. A conta é criada como Ativa quando o status não foi informado.

        resposta = self.cliente.post(
            "/usuarios/novo/",
            data={
                "nome": "Nome informado pelo administrador",
                "email": "cooperado.ativo@example.com",
                "senha": "Teste@1234",
                "cpf": "11111111111",
                "perfis": ["1"],
            },
        )

        self.assertEqual(resposta.status_code, 302)

        usuarios = self._ler_usuarios()
        self.assertEqual(len(usuarios), 2)

        usuario = next(
            u for u in usuarios if u["email"] == "cooperado.ativo@example.com"
        )
        self.assertEqual(usuario["nome"], "Cooperado Ativo")
        self.assertEqual(usuario["status"], "ATIVO")
        self.assertEqual(usuario["cooperado_id"], "coop-ativo")

        cooperados = json.loads(
            self.arquivo_cooperados.read_text(encoding="utf-8")
        )
        cooperado = next(c for c in cooperados if c["id"] == "coop-ativo")
        self.assertEqual(cooperado["usuario_id"], usuario["id"])

    def test_cadastro_vinculado_a_cooperado_inativo(self):
        # Cenário: CT001 - Gerenciar usuários.
        # Fluxo: [A5] - Cadastro vinculado a cooperado inativo.
        #
        # Trechos:
        # 1. O ator informa CPF de cooperado existente, inativo e
        #    ainda sem conta vinculada.
        # 2. Informa os demais dados obrigatórios e seleciona perfil ativo.
        # 3. O sistema associa a conta e a cria como Inativa.

        resposta = self.cliente.post(
            "/usuarios/novo/",
            data={
                "nome": "Nome informado pelo administrador",
                "email": "cooperado.inativo@example.com",
                "senha": "Teste@1234",
                "cpf": "22222222222",
                "perfis": ["1"],
            },
        )

        self.assertEqual(resposta.status_code, 302)

        usuarios = self._ler_usuarios()
        self.assertEqual(len(usuarios), 2)

        usuario = next(
            u for u in usuarios if u["email"] == "cooperado.inativo@example.com"
        )
        self.assertEqual(usuario["nome"], "Cooperado Inativo")
        self.assertEqual(usuario["status"], "INATIVO")
        self.assertEqual(usuario["cooperado_id"], "coop-inativo")

    def test_cadastro_recusa_cooperado_inexistente_ou_ja_vinculado(self):
        # Cenário: CT001 — RF02025, Gestão de usuários.
        # Fluxo: [A7] — Recusar associação com cooperado inexistente ou já vinculado.
        # Passos: 2–4 — CPF inválido/indisponível; recusar sem criar conta ou vínculo.

        casos = [
            ("CPF inexistente", "99999999999"),
            ("Cooperado já vinculado", "33333333333"),
        ]

        for descricao, cpf in casos:
            with self.subTest(caso=descricao):
                self._salvar_json(self.arquivo_usuarios, [])

                resposta = self.cliente.post(
                    "/usuarios/novo/",
                    data={
                        "nome": "Usuário Teste",
                        "email": "cpf.invalido@example.com",
                        "senha": "Teste@1234",
                        "cpf": cpf,
                        "perfis": ["1"],
                    },
                )

                self.assertEqual(resposta.status_code, 400)
                self.assertEqual(
                    self._ler_usuarios(), [self._usuario_gestor()]
                )

    def test_filtrar_e_ordenar_usuarios_conforme_ct001(self):
        # Cenário: CT001 — RF02025, Gestão de usuários.
        # Fluxo: [A1], passos 5–7 — filtros e ordenação dos resultados.
        usuarios = [
            {
                "id": "usuario-a",
                "nome": "Ana",
                "email": "ana@example.com",
                "status": "ATIVO",
                "cooperado_id": "coop-1",
                "perfis": ["1"],
            },
            {
                "id": "usuario-b",
                "nome": "Beatriz",
                "email": "bia@example.com",
                "status": "INATIVO",
                "cooperado_id": None,
                "perfis": ["1", "2"],
            },
            {
                "id": "usuario-c",
                "nome": "Caio",
                "email": "caio@example.com",
                "status": "ATIVO",
                "cooperado_id": "coop-2",
                "perfis": ["2"],
            },
        ]
        self._salvar_json(self.arquivo_usuarios, usuarios)

        casos = [
            ({"status": "INATIVO"}, ["usuario-b"]),
            ({"cooperado": "sim"}, ["usuario-a", "usuario-c"]),
            ({"cooperado": "nao"}, ["usuario-b", "usuario-gestor-teste"]),
            ({"perfil": "2"}, ["usuario-b", "usuario-c"]),
            (
                {"ordenar_por": "nome", "ordem": "desc"},
                ["usuario-gestor-teste", "usuario-c", "usuario-b", "usuario-a"],
            ),
            (
                {"ordenar_por": "email", "ordem": "asc"},
                ["usuario-a", "usuario-b", "usuario-c", "usuario-gestor-teste"],
            ),
        ]

        for parametros, ids_esperados in casos:
            with self.subTest(parametros=parametros):
                resposta = self.cliente.get("/usuarios/", query_string=parametros)
                self.assertEqual(resposta.status_code, 200)
                html = resposta.get_data(as_text=True)
                ids_apresentados = re.findall(
                    r'<tr data-usuario-id="([^"]+)"', html
                )
                self.assertEqual(ids_apresentados, ids_esperados)


if __name__ == "__main__":
    unittest.main()
