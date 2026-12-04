import json
import tempfile
import unittest
from pathlib import Path

from config import create_app


class GestaoPerfisTest(unittest.TestCase):

    def setUp(self):
        self.diretorio_temporario = tempfile.TemporaryDirectory()
        self.addCleanup(self.diretorio_temporario.cleanup)

        self.data_dir = Path(self.diretorio_temporario.name)
        self.arquivo_perfis = self.data_dir / "perfis.json"

        self._salvar_perfis([])
        self._salvar_json(self.data_dir / "usuarios.json", [self._usuario_admin()])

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

    def _salvar_perfis(self, perfis):
        perfis = list(perfis)
        if not any(perfil.get("id") == "perfil-admin" for perfil in perfis):
            perfis.append({
                "id": "perfil-admin",
                "nome": "Administrador do sistema",
                "status": "ATIVO",
                "excluido": False,
                "funcionalidades": ["rf02025-gestao-usuarios", "rf02026-perfis-associados", "rf02013-gestao-perfis", "rf02014-configurar-funcionalidades", "rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"],
            })
        self.arquivo_perfis.write_text(
            json.dumps(perfis, ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

    def _usuario_admin(self):
        return {
            "id": "usuario-admin",
            "nome": "Administrador de teste",
            "email": "admin@example.com",
            "status": "ATIVO",
            "senha_hash": "hash-nao-usado",
            "perfis": ["perfil-admin"],
            "token_version": 0,
            "excluido": False,
        }

    def _salvar_json(self, caminho, dados):
        dados = list(dados)
        if caminho.name == "usuarios.json" and not any(
            usuario.get("id") == "usuario-admin" for usuario in dados
        ):
            dados.append(self._usuario_admin())
        caminho.write_text(
            json.dumps(dados, ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

    def _ler_perfis(self):
        return json.loads(
            self.arquivo_perfis.read_text(encoding="utf-8")
        )

    def _perfil_exemplo(self):
        return {
            "id": "perfil-1",
            "nome": "PERFIL_TESTE_VVT",
            "descricao": "Perfil criado para validar o gerenciamento de acessos.",
            "status": "ATIVO",
            "excluido": False,
        }

    def test_formulario_apresenta_campos_de_perfil(self):
        # Cenário: CT002 - Gerenciar perfis de acesso.
        # Fluxo: [FP].
        #
        # Trecho:
        # 2. O sistema apresenta a opção de cadastrar um perfil e
        #    os campos Nome, Descrição e Status.

        resposta = self.cliente.get("/perfis/novo/")

        self.assertEqual(resposta.status_code, 200)

        html = resposta.get_data(as_text=True)

        for campo in ("nome", "descricao", "status"):
            with self.subTest(campo=campo):
                self.assertIn(f'name="{campo}"', html)

    def test_cadastro_cria_perfil_ativo_por_padrao(self):
        # Cenário: CT002 - Gerenciar perfis de acesso.
        # Fluxo: [FP].
        #
        # Trechos:
        # 3. O Administrador informa PERFIL_TESTE_VVT e sua descrição,
        #    deixando o status sem preenchimento.
        # 4. O Administrador confirma o cadastro.
        # 5. O sistema valida os dados e cria o perfil como Ativo.
        # 6. O sistema apresenta a confirmação do cadastro.

        resposta = self.cliente.post(
            "/perfis/novo/",
            data={
                "nome": "PERFIL_TESTE_VVT",
                "descricao": (
                    "Perfil criado para validar o gerenciamento de acessos."
                ),
                "status": "",
            },
        )

        self.assertEqual(resposta.status_code, 302)

        perfis = self._ler_perfis()

        perfil_criado = next(p for p in perfis if p["nome"] == "PERFIL_TESTE_VVT")
        self.assertEqual(perfil_criado["status"], "ATIVO")

    def test_cadastro_recusa_nome_duplicado(self):
        # Cenário: CT002 - Gerenciar perfis de acesso.
        # Fluxo: [A4] - Nome duplicado.
        #
        # Trechos:
        # 1. O Administrador tenta cadastrar outro perfil com nome
        #    que já existe.
        # 2. O sistema identifica a duplicidade e recusa o cadastro.
        # 3. Nenhum novo perfil é criado.

        existente = self._perfil_exemplo()
        self._salvar_perfis([existente])
        perfis_anteriores = self._ler_perfis()

        resposta = self.cliente.post(
            "/perfis/novo/",
            data={
                "nome": "PERFIL_TESTE_VVT",
                "descricao": "Outra descrição válida.",
            },
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertIn(
            "mensagem-erro",
            resposta.get_data(as_text=True),
        )

        self.assertEqual(self._ler_perfis(), perfis_anteriores)

    def test_cadastro_e_atualizacao_recusam_campos_fora_dos_limites(self):
        # Cenário: CT002 - Gerenciar perfis de acesso.
        # Fluxo: [A5] - Campos fora dos limites.
        #
        # Trechos:
        # 1. O Administrador tenta cadastrar ou atualizar um perfil
        #    com nome menor que 3 ou maior que 100 caracteres, ou
        #    descrição menor que 5 ou maior que 500 caracteres.
        # 2. O sistema recusa a operação e informa os campos inválidos.
        # 3. Os dados anteriormente salvos permanecem inalterados.

        existente = self._perfil_exemplo()

        casos = [
            ("nome curto", {"nome": "AB"}),
            ("nome longo", {"nome": "N" * 101}),
            ("descrição curta", {"descricao": "ABC"}),
            ("descrição longa", {"descricao": "D" * 501}),
        ]

        for descricao_caso, alteracao in casos:
            with self.subTest(caso=descricao_caso):
                self._salvar_perfis([existente])
                perfis_anteriores = self._ler_perfis()

                dados = {
                    "nome": existente["nome"],
                    "descricao": existente["descricao"],
                    "status": existente["status"],
                }
                dados.update(alteracao)

                # Cadastro inválido.
                resposta = self.cliente.post(
                    "/perfis/novo/",
                    data=dados,
                )

                self.assertEqual(resposta.status_code, 400)
                self.assertEqual(self._ler_perfis(), perfis_anteriores)

                # Atualização inválida.
                resposta = self.cliente.post(
                    "/perfis/perfil-1/editar/",
                    data=dados,
                )

                self.assertEqual(resposta.status_code, 400)
                self.assertEqual(self._ler_perfis(), perfis_anteriores)

    def test_consultar_e_pesquisar_perfil(self):
        # Cenário: CT002 - Gerenciar perfis de acesso.
        # Fluxo: [FP].
        #
        # Trechos:
        # 7. O Administrador acessa a consulta de perfis e pesquisa
        #    por PERFIL_TESTE_VVT.
        # 8. O sistema apresenta o perfil correspondente.

        self._salvar_perfis([
            self._perfil_exemplo(),
            {
                "id": "perfil-2",
                "nome": "OUTRO_PERFIL",
                "descricao": "Descrição de outro perfil.",
                "status": "ATIVO",
                "excluido": False,
            },
        ])

        resposta = self.cliente.get(
            "/perfis/?q=PERFIL_TESTE_VVT"
        )

        self.assertEqual(resposta.status_code, 200)

        html = resposta.get_data(as_text=True)

        self.assertIn("PERFIL_TESTE_VVT", html)
        self.assertNotIn('data-perfil-id="perfil-2"', html)

    def test_pesquisa_sem_resultados(self):
        # Cenário: CT002 - Gerenciar perfis de acesso.
        # Fluxo: [A1] - Pesquisa sem resultados.
        #
        # Trechos:
        # 1. O Administrador pesquisa por nome sem correspondência.
        # 2. O sistema não apresenta perfis que não correspondam
        #    à pesquisa.
        #
        # O cenário não define uma mensagem específica para essa condição.

        self._salvar_perfis([self._perfil_exemplo()])

        resposta = self.cliente.get(
            "/perfis/?q=PERFIL_INEXISTENTE"
        )

        self.assertEqual(resposta.status_code, 200)

        html = resposta.get_data(as_text=True)

        self.assertNotIn('data-perfil-id="perfil-1"', html)

    def test_atualizar_descricao_e_status_do_perfil(self):
        # Cenário: CT002 - Gerenciar perfis de acesso.
        # Fluxo: [FP].
        #
        # Trechos:
        # 9. O Administrador seleciona o perfil e altera a descrição
        #    e seu status para Inativo.
        # 10. O Administrador confirma a atualização.
        # 11-12. O sistema salva os dados e apresenta a atualização
        #        na consulta.

        self._salvar_perfis([self._perfil_exemplo()])

        resposta = self.cliente.post(
            "/perfis/perfil-1/editar/",
            data={
                "nome": "PERFIL_TESTE_VVT",
                "descricao": "Descrição atualizada para o cenário de teste.",
                "status": "INATIVO",
            },
        )

        self.assertEqual(resposta.status_code, 302)

        perfil = next(
            item for item in self._ler_perfis()
            if item["id"] == "perfil-1"
        )

        self.assertEqual(
            perfil["descricao"],
            "Descrição atualizada para o cenário de teste.",
        )
        self.assertEqual(perfil["status"], "INATIVO")

    def test_excluir_perfil_logicamente(self):
        # Cenário: CT002 - Gerenciar perfis de acesso.
        # Fluxo: [FP].
        #
        # Trechos:
        # 13. O Administrador solicita a exclusão lógica do perfil.
        # 14. O sistema marca o perfil como excluído logicamente,
        #     preserva o registro e o retira das consultas usuais.
        # 15. O Administrador pesquisa novamente e verifica que
        #     o perfil não aparece nos resultados usuais.

        self._salvar_perfis([self._perfil_exemplo()])

        resposta = self.cliente.post(
            "/perfis/perfil-1/excluir/"
        )

        self.assertEqual(resposta.status_code, 302)

        perfil = self._ler_perfis()[0]

        self.assertTrue(perfil["excluido"])

        consulta = self.cliente.get(
            "/perfis/?q=PERFIL_TESTE_VVT"
        )

        html = consulta.get_data(as_text=True)

        self.assertNotIn(
            'data-perfil-id="perfil-1"',
            html,
        )

    def test_recusar_exclusao_de_perfil_com_vinculo_ativo_ct002(self):
        # Cenário: CT002 — RF02013, Gestão de perfis.
        # Fluxo: [A6] — Recusar exclusão de perfil com vínculo ativo.
        # Passos 1–3: perfil associado a usuário ativo; recusar e preservar ambos.
        perfil = self._perfil_exemplo()
        self._salvar_perfis([perfil])
        self._salvar_json(
            self.data_dir / "usuarios.json",
            [{
                "id": "usuario-1",
                "status": "ATIVO",
                "excluido": False,
                "perfis": [perfil["id"]],
            }],
        )

        resposta = self.cliente.post("/perfis/perfil-1/excluir/")

        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(
            next(p for p in self._ler_perfis() if p["id"] == perfil["id"]),
            perfil,
        )


if __name__ == "__main__":
    unittest.main()
