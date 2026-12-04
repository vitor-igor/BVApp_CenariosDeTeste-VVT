import json
import tempfile
import unittest
from pathlib import Path
from werkzeug.security import check_password_hash

from config.seed_demo import inicializar_demo, SENHA_DEMO


class SeedDemoTest(unittest.TestCase):
    def test_cria_perfis_catalogo_contas_e_vinculo_cooperado(self):
        with tempfile.TemporaryDirectory() as temp:
            data = Path(temp) / "demo"
            inicializar_demo(data)
            perfis = json.loads((data / "perfis.json").read_text())
            funcs = json.loads((data / "funcionalidades.json").read_text())
            users = json.loads((data / "usuarios.json").read_text())
            cooperados = json.loads((data / "cooperados.json").read_text())
            self.assertEqual(len(perfis), 6)
            self.assertEqual(len(funcs), 7)
            self.assertEqual(len(users), 6)
            self.assertEqual(len(cooperados), 1)
            by_name = {p["nome"]: set(p["funcionalidades"]) for p in perfis}
            admin = {f["id"] for f in funcs}
            gestor = {"rf02025-gestao-usuarios", "rf02026-perfis-associados", "rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"}
            personal = {"rf02027-meus-dados", "rf02028-alterar-senha", "rf02029-meu-painel"}
            self.assertEqual(by_name["Administrador do sistema"], admin)
            self.assertEqual(by_name["Gestor"], gestor)
            for role in ("Cooperado", "Visitante", "Financeiro", "Técnico"):
                self.assertEqual(by_name[role], personal)
            for user in users:
                self.assertEqual(user["status"], "ATIVO")
                self.assertEqual(user["token_version"], 0)
                self.assertTrue(check_password_hash(user["senha_hash"], SENHA_DEMO))
            coop_user = next(u for u in users if u["email"] == "cooperado@bvapp.test")
            self.assertEqual(coop_user["cooperado_id"], cooperados[0]["id"])
            self.assertEqual(cooperados[0]["usuario_id"], coop_user["id"])
            self.assertTrue(cooperados[0]["endereco"])
            self.assertTrue(cooperados[0]["usina"])
            self.assertTrue(cooperados[0]["unidade_consumidora"])

    def test_recusa_sobrescrita_e_segunda_execucao(self):
        with tempfile.TemporaryDirectory() as temp:
            data = Path(temp) / "demo"
            inicializar_demo(data)
            original = (data / "usuarios.json").read_bytes()
            with self.assertRaises(FileExistsError):
                inicializar_demo(data)
            self.assertEqual((data / "usuarios.json").read_bytes(), original)

    def test_nao_altera_database_real(self):
        root = Path(__file__).resolve().parents[1] / "database"
        before = {p.name: p.read_bytes() for p in root.glob("*.json")}
        with tempfile.TemporaryDirectory() as temp:
            inicializar_demo(Path(temp) / "demo")
        self.assertEqual(before, {p.name: p.read_bytes() for p in root.glob("*.json")})


if __name__ == "__main__":
    unittest.main()
