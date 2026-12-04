import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config import create_app


class PerfisAssociadosContaTest(unittest.TestCase):

    def setUp(self):
        self.diretorio_temporario = tempfile.TemporaryDirectory()
        self.addCleanup(self.diretorio_temporario.cleanup)

        self.data_dir = Path(self.diretorio_temporario.name)
        self.arquivo_perfis = self.data_dir / "perfis.json"
        self.arquivo_usuarios = self.data_dir / "usuarios.json"

        self._salvar(self.arquivo_perfis, [
            {
                "id": "perfil-admin",
                "nome": "Administrador do sistema",
                "status": "ATIVO",
                "excluido": False,
                "funcionalidades": ["rf02025-gestao-usuarios", "rf02026-perfis-associados", "rf02013-gestao-perfis", "rf02014-configurar-funcionalidades", "rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"],
            },
            {
                "id": "perfil-fin",
                "nome": "Financeiro",
                "status": "ATIVO",
                "excluido": False,
            },
            {
                "id": "perfil-gestor",
                "nome": "Gestor",
                "status": "ATIVO",
                "excluido": False,
            },
            {
                "id": "perfil-inativo",
                "nome": "Perfil Inativo",
                "status": "INATIVO",
                "excluido": False,
            },
        ])

        self.usuario_original = {
            "id": "usuario-alvo",
            "nome": "Conta Alvo",
            "email": "conta.alvo@example.com",
            "senha_hash": "hash-teste",
            "status": "ATIVO",
            "perfis": ["perfil-admin"],
            "token_version": 0,
            "excluido": False,
        }

        self._salvar(self.arquivo_usuarios, [self.usuario_original])

        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "chave-de-teste",
            "DATA_DIR": str(self.data_dir),
        })

        self.cliente = self.app.test_client()

        with self.cliente.session_transaction() as sessao:
            sessao["usuario_id"] = "usuario-alvo"
            sessao["perfil_ativo"] = "perfil-admin"
            sessao["token_version"] = 0

    def _salvar(self, arquivo, dados):
        arquivo.write_text(
            json.dumps(dados, ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

    def _ler_usuarios(self):
        return json.loads(
            self.arquivo_usuarios.read_text(encoding="utf-8")
        )

    def test_pagina_apresenta_perfis_atuais_e_opcoes_ativas(self):
        # Cenário: CT004 - Gerenciar perfis associados a uma conta.
        # Fluxo: [FP].
        #
        # Trechos:
        # 1. O ator acessa a gestão de usuários e seleciona a conta.
        # 2. O sistema apresenta os perfis atualmente associados.
        # 3. O ator deve conseguir selecionar um novo conjunto
        #    de perfis ativos.

        resposta = self.cliente.get(
            "/usuarios/usuario-alvo/perfis/"
        )

        self.assertEqual(resposta.status_code, 200)

        html = resposta.get_data(as_text=True)

        self.assertIn('name="perfis"', html)
        self.assertIn('value="perfil-admin"', html)
        self.assertIn('value="perfil-fin"', html)
        self.assertIn('value="perfil-gestor"', html)
        self.assertNotIn('value="perfil-inativo"', html)

    def test_substituir_conjunto_de_perfis_integralmente(self):
        # Cenário: CT004 - Gerenciar perfis associados a uma conta.
        # Fluxo: [FP].
        #
        # Trechos:
        # 3. O ator seleciona Financeiro e Gestor, removendo
        #    o perfil anteriormente associado.
        # 4-5. O ator confirma e o sistema valida a seleção.
        # 6. O sistema substitui os vínculos anteriores pelo
        #    conjunto selecionado.
        # 7. Os acessos da conta são atualizados e a versão
        #    de autenticação anterior é invalidada.
        # 8-9. O sistema confirma e apresenta exatamente
        #       os perfis selecionados.

        resposta = self.cliente.post(
            "/usuarios/usuario-alvo/perfis/",
            data={
                "perfis": ["perfil-fin", "perfil-gestor"],
            },
        )

        self.assertEqual(resposta.status_code, 302)

        usuario = self._ler_usuarios()[0]

        self.assertEqual(
            usuario["perfis"],
            ["perfil-fin", "perfil-gestor"],
        )
        self.assertEqual(usuario["token_version"], 1)

    def test_nao_persistir_perfis_duplicados(self):
        # Cenário: CT004 - Gerenciar perfis associados a uma conta.
        # Fluxo: [A3].
        #
        # Trecho:
        # 5. O sistema verifica que os perfis selecionados
        #    não estão duplicados.

        resposta = self.cliente.post(
            "/usuarios/usuario-alvo/perfis/",
            data={
                "perfis": [
                    "perfil-fin",
                    "perfil-fin",
                    "perfil-gestor",
                ],
            },
        )

        self.assertEqual(resposta.status_code, 302)

        perfis = self._ler_usuarios()[0]["perfis"]

        self.assertEqual(
            perfis,
            ["perfil-fin", "perfil-gestor"],
        )
        self.assertEqual(len(perfis), len(set(perfis)))

    def test_recusar_associacao_de_perfil_inativo(self):
        # Cenário: CT004 - Gerenciar perfis associados a uma conta.
        # Fluxo: [A1] - Tentativa de associar perfil inativo.
        #
        # Trechos:
        # 1-2. O ator seleciona um perfil Inativo e confirma.
        # 3. O sistema recusa a associação.
        # 4. Os vínculos anteriores permanecem inalterados.

        resposta = self.cliente.post(
            "/usuarios/usuario-alvo/perfis/",
            data={
                "perfis": ["perfil-fin", "perfil-inativo"],
            },
        )

        self.assertEqual(resposta.status_code, 400)

        usuario = self._ler_usuarios()[0]

        self.assertEqual(
            usuario["perfis"],
            ["perfil-admin"],
        )
        self.assertEqual(usuario["token_version"], 0)

    def test_sessao_anterior_e_rejeitada_apos_troca_de_perfis_ct004(self):
        # Cenário: CT004 — RF02026, Perfis associados à conta.
        # Fluxo: [FP], passos 7 e 10–11 — invalidar e rejeitar o token anterior.
        with self.cliente.session_transaction() as sessao:
            sessao["usuario_id"] = "usuario-alvo"
            sessao["perfil_ativo"] = "perfil-admin"
            sessao["token_version"] = 0

        resposta = self.cliente.post(
            "/usuarios/usuario-alvo/perfis/",
            data={"perfis": ["perfil-fin", "perfil-gestor"]},
        )
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(self._ler_usuarios()[0]["token_version"], 1)

        resposta_antiga = self.cliente.get("/inicio/")

        self.assertEqual(resposta_antiga.status_code, 302)
        self.assertIn("/login/", resposta_antiga.headers["Location"])
        with self.cliente.session_transaction() as sessao:
            self.assertNotIn("usuario_id", sessao)

    def test_recusar_conta_sem_perfil_ativo(self):
        # Cenário: CT004 - Gerenciar perfis associados a uma conta.
        # Fluxo: [A2] - Tentativa de deixar a conta sem perfil ativo.
        #
        # Trechos:
        # 1-2. O ator remove todos os perfis ativos ou seleciona
        #      apenas perfis inativos e confirma.
        # 3. O sistema recusa a operação.
        # 4. Os vínculos anteriores permanecem preservados.

        casos = [
            ("nenhum perfil", []),
            ("somente perfil inativo", ["perfil-inativo"]),
        ]

        for descricao, selecao in casos:
            with self.subTest(caso=descricao):
                self._salvar(
                    self.arquivo_usuarios,
                    [self.usuario_original],
                )

                resposta = self.cliente.post(
                    "/usuarios/usuario-alvo/perfis/",
                    data={"perfis": selecao},
                )

                self.assertEqual(resposta.status_code, 400)

                usuario = self._ler_usuarios()[0]

                self.assertEqual(
                    usuario["perfis"],
                    ["perfil-admin"],
                )
                self.assertEqual(usuario["token_version"], 0)

    def test_preservar_vinculos_anteriores_se_ocorrer_falha(self):
        # Cenário: CT004 - Gerenciar perfis associados a uma conta.
        # Fluxo: [A4] - Falha durante a substituição.
        #
        # Trechos:
        # 1-2. O ator seleciona um novo conjunto válido e ocorre
        #      uma falha durante o salvamento.
        # 3. O sistema informa o problema.
        # 4-5. O ator consulta novamente os vínculos e encontra
        #      integralmente o conjunto anterior.

        with patch(
            "usuarios.services.repository.salvar_usuarios",
            side_effect=OSError("Falha simulada de gravação"),
        ):
            resposta = self.cliente.post(
                "/usuarios/usuario-alvo/perfis/",
                data={
                    "perfis": ["perfil-fin", "perfil-gestor"],
                },
            )

        self.assertEqual(resposta.status_code, 500)

        usuario = self._ler_usuarios()[0]

        self.assertEqual(
            usuario["perfis"],
            ["perfil-admin"],
        )
        self.assertEqual(usuario["token_version"], 0)
