import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config import create_app


class FuncionalidadesPerfilTest(unittest.TestCase):

    def setUp(self):
        self.diretorio_temporario = tempfile.TemporaryDirectory()
        self.addCleanup(self.diretorio_temporario.cleanup)

        self.data_dir = Path(self.diretorio_temporario.name)
        self.arquivo_perfis = self.data_dir / "perfis.json"
        self.arquivo_funcionalidades = (
            self.data_dir / "funcionalidades.json"
        )

        self._salvar(self.arquivo_perfis, [
            {
                "id": "perfil-teste",
                "nome": "PERFIL_TESTE_VVT",
                "descricao": "Perfil utilizado nos testes.",
                "status": "ATIVO",
                "excluido": False,
                "funcionalidades": ["rf02013-gestao-perfis", "rf02014-configurar-funcionalidades"],
            },
            {
                "id": "perfil-admin",
                "nome": "Administrador do sistema",
                "status": "ATIVO",
                "excluido": False,
                "funcionalidades": ["rf02025-gestao-usuarios", "rf02026-perfis-associados", "rf02013-gestao-perfis", "rf02014-configurar-funcionalidades", "rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"],
            },
        ])
        self._salvar(self.data_dir / "usuarios.json", [{
            "id": "usuario-admin",
            "nome": "Administrador de teste",
            "email": "admin@example.com",
            "status": "ATIVO",
            "senha_hash": "hash-nao-usado",
            "perfis": ["perfil-admin"],
            "token_version": 0,
            "excluido": False,
        }])

        self._salvar(self.arquivo_funcionalidades, [
            {"id": "rf02013-gestao-perfis", "nome": "Funcionalidade A", "descricao": "Administrar perfis de acesso.", "requisito": "RF02013"},
            {"id": "rf02014-configurar-funcionalidades", "nome": "Funcionalidade B", "descricao": "Configurar funcionalidades por perfil.", "requisito": "RF02014"},
            {"id": "rf02025-gestao-usuarios", "nome": "Funcionalidade C", "descricao": "Cadastrar e administrar contas de usuário.", "requisito": "RF02025"},
        ])

        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "chave-de-teste",
            "DATA_DIR": str(self.data_dir),
        })

        self.cliente = self.app.test_client()

        with self.cliente.session_transaction() as sessao:
            sessao["usuario_id"] = "usuario-admin"
            sessao["perfil_ativo"] = "perfil-admin"
            sessao["token_version"] = 0

    def _salvar(self, arquivo, dados):
        arquivo.write_text(
            json.dumps(dados, ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

    def _ler_perfis(self):
        return json.loads(
            self.arquivo_perfis.read_text(encoding="utf-8")
        )

    def test_configuracao_apresenta_funcionalidades_e_selecao_atual(self):
        # Cenário: CT003 - Definir funcionalidades disponíveis por perfil.
        # Fluxo: [FP].
        #
        # Trechos:
        # 1. O Administrador acessa a configuração de funcionalidades
        #    de um perfil existente.
        # 2. O sistema apresenta as funcionalidades existentes e
        #    a seleção atualmente salva para o perfil.

        resposta = self.cliente.get(
            "/perfis/perfil-teste/funcionalidades/"
        )

        self.assertEqual(resposta.status_code, 200)

        html = resposta.get_data(as_text=True)

        self.assertIn("PERFIL_TESTE_VVT", html)
        self.assertIn('id="funcionalidades"', html)
        for feature_id, name, description, requirement in (
            ("rf02013-gestao-perfis", "Funcionalidade A", "Administrar perfis de acesso.", "RF02013"),
            ("rf02014-configurar-funcionalidades", "Funcionalidade B", "Configurar funcionalidades por perfil.", "RF02014"),
            ("rf02025-gestao-usuarios", "Funcionalidade C", "Cadastrar e administrar contas de usuário.", "RF02025"),
        ):
            self.assertIn(f'value="{feature_id}"', html)
            self.assertIn(name, html)
            self.assertIn(description, html)
            self.assertIn(requirement, html)
        self.assertRegex(html, r'<input[^>]*name="funcionalidades"[^>]*value="rf02013-gestao-perfis"[^>]*checked')
        self.assertRegex(html, r'<input[^>]*name="funcionalidades"[^>]*value="rf02014-configurar-funcionalidades"[^>]*checked')
        self.assertIn("Já vinculada", html)
        self.assertIn("Disponível", html)

    def test_salvar_e_substituir_selecao_integralmente(self):
        # Cenário: CT003 - Definir funcionalidades disponíveis por perfil.
        # Fluxo: [FP].
        #
        # Trechos:
        # 3-5. O Administrador seleciona A e B, confirma o salvamento
        #      e recebe uma confirmação.
        # 6-7. Abre novamente a configuração e verifica A e B.
        # 8-10. Substitui a seleção por B e C e confirma.
        # 11. O sistema apresenta somente a nova seleção.

        primeira_resposta = self.cliente.post(
            "/perfis/perfil-teste/funcionalidades/",
            data={"funcionalidades": ["rf02013-gestao-perfis", "rf02014-configurar-funcionalidades"]},
        )

        self.assertEqual(primeira_resposta.status_code, 302)
        self.assertEqual(
            self._ler_perfis()[0]["funcionalidades"],
            ["rf02013-gestao-perfis", "rf02014-configurar-funcionalidades"],
        )

        segunda_resposta = self.cliente.post(
            "/perfis/perfil-teste/funcionalidades/",
            data={"funcionalidades": ["rf02014-configurar-funcionalidades", "rf02025-gestao-usuarios"]},
        )

        self.assertEqual(segunda_resposta.status_code, 302)

        perfil = self._ler_perfis()[0]

        self.assertEqual(
            perfil["funcionalidades"],
            ["rf02014-configurar-funcionalidades", "rf02025-gestao-usuarios"],
        )
        self.assertNotIn("rf02013-gestao-perfis", perfil["funcionalidades"])

        consulta = self.cliente.get(
            "/perfis/perfil-teste/funcionalidades/"
        )

        html = consulta.get_data(as_text=True)

        self.assertRegex(
            html,
            r'<input[^>]*name="funcionalidades"[^>]*value="rf02014-configurar-funcionalidades"[^>]*checked',
        )
        self.assertRegex(
            html,
            r'<input[^>]*name="funcionalidades"[^>]*value="rf02025-gestao-usuarios"[^>]*checked',
        )
        self.assertNotRegex(
            html,
            r'<input[^>]*name="funcionalidades"[^>]*value="rf02013-gestao-perfis"[^>]*checked',
        )

    def test_recusar_funcionalidade_inexistente(self):
        # Cenário: CT003 - Definir funcionalidades disponíveis por perfil.
        # Fluxo: RN3.
        #
        # Trecho:
        # A seleção deve ser formada por funcionalidades existentes
        # no sistema.

        resposta = self.cliente.post(
            "/perfis/perfil-teste/funcionalidades/",
            data={"funcionalidades": ["rf02013-gestao-perfis", "func-inexistente"]},
        )

        self.assertEqual(resposta.status_code, 400)

        self.assertEqual(
            self._ler_perfis()[0]["funcionalidades"],
            ["rf02013-gestao-perfis", "rf02014-configurar-funcionalidades"],
        )

    def test_preservar_configuracao_anterior_em_falha_de_persistencia(self):
        # Cenário: CT003 - Definir funcionalidades disponíveis por perfil.
        # Fluxo: [A2] - Falha ao salvar a configuração.
        #
        # Trechos:
        # 1-3. O Administrador altera A+B para B+C e ocorre uma falha
        #      durante a persistência.
        # 4-6. O sistema informa o problema e mantém integralmente
        #      a configuração anterior A+B.

        with patch(
            "perfis.services.repository.salvar",
            side_effect=OSError("Falha simulada de gravação"),
        ):
            resposta = self.cliente.post(
                "/perfis/perfil-teste/funcionalidades/",
                data={"funcionalidades": ["rf02014-configurar-funcionalidades", "rf02025-gestao-usuarios"]},
            )

        self.assertEqual(resposta.status_code, 500)

        self.assertEqual(
            self._ler_perfis()[0]["funcionalidades"],
            ["rf02013-gestao-perfis", "rf02014-configurar-funcionalidades"],
        )


if __name__ == "__main__":
    unittest.main()
