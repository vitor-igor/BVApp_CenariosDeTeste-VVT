import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from werkzeug.security import generate_password_hash

from config import run_demo


class InicializacaoDemoTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_diretorio_inexistente_inicializa_demo(self):
        data_dir = run_demo.preparar_ambiente(self.root)
        self.assertEqual(data_dir, (self.root / "database" / "demo").resolve())
        self.assertEqual(sorted(p.name for p in data_dir.glob("*.json")), [
            "cooperados.json", "funcionalidades.json", "perfis.json", "usuarios.json"
        ])
        self.assertTrue((data_dir / run_demo.SECRET_FILENAME).is_file())

    def test_diretorio_valido_reutiliza_dados_sem_seed(self):
        data_dir = self.root / "database" / "demo"
        run_demo.inicializar_demo(data_dir)
        original = {p.name: p.read_bytes() for p in data_dir.glob("*.json")}
        with patch.object(run_demo, "inicializar_demo", side_effect=AssertionError("seed repetido")):
            resolved = run_demo.preparar_ambiente(self.root)
        self.assertEqual(resolved, data_dir.resolve())
        self.assertEqual(original, {p.name: p.read_bytes() for p in data_dir.glob("*.json")})

    def test_reutiliza_demo_com_dados_locais_atualizados(self):
        data_dir = self.root / "database" / "demo"
        run_demo.inicializar_demo(data_dir)
        users_path = data_dir / "usuarios.json"
        users = json.loads(users_path.read_text(encoding="utf-8"))
        users[0]["nome"] = "Administrador local atualizado"
        users[0]["senha_hash"] = generate_password_hash("NovaSenha@2026")
        users_path.write_text(json.dumps(users), encoding="utf-8")
        with patch.object(run_demo, "inicializar_demo", side_effect=AssertionError("seed repetido")):
            run_demo.preparar_ambiente(self.root)
        retained = json.loads(users_path.read_text(encoding="utf-8"))
        self.assertEqual(retained[0]["nome"], "Administrador local atualizado")
        self.assertEqual(retained[0]["senha_hash"], users[0]["senha_hash"])

    def test_diretorio_parcial_informa_sem_sobrescrever(self):
        data_dir = self.root / "database" / "demo"
        data_dir.mkdir(parents=True)
        original = b"dados locais parciais"
        (data_dir / "usuarios.json").write_bytes(original)
        with self.assertRaisesRegex(ValueError, "incompleto"):
            run_demo.preparar_ambiente(self.root)
        self.assertEqual((data_dir / "usuarios.json").read_bytes(), original)
        self.assertEqual(list(data_dir.iterdir()), [data_dir / "usuarios.json"])

    def test_json_invalido_apresenta_erro_sem_alterar_arquivo(self):
        data_dir = self.root / "database" / "demo"
        run_demo.inicializar_demo(data_dir)
        path = data_dir / "usuarios.json"
        path.write_text("{ JSON inválido", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "usuarios.json"):
            run_demo.preparar_ambiente(self.root)
        self.assertEqual(path.read_text(encoding="utf-8"), "{ JSON inválido")

    def test_configura_data_dir_e_chave_local_sem_export(self):
        data_dir = run_demo.preparar_ambiente(self.root)
        with patch.dict(os.environ, {}, clear=True):
            run_demo.configurar_variaveis(data_dir)
            self.assertEqual(os.environ["DATA_DIR"], str(data_dir))
            self.assertEqual(os.environ["SECRET_KEY"], (data_dir / run_demo.SECRET_FILENAME).read_text().strip())
            self.assertGreaterEqual(len(os.environ["SECRET_KEY"]), 32)

    def test_inicia_flask_com_data_dir_demo(self):
        data_dir = (self.root / "database" / "demo").resolve()
        with patch.object(run_demo, "preparar_ambiente", return_value=data_dir), \
             patch.object(run_demo, "configurar_variaveis") as configurar, \
             patch.object(run_demo, "escolher_porta", return_value=5000), \
             patch.object(run_demo, "create_app") as create_app:
            app = create_app.return_value
            run_demo.iniciar_servidor()
        configurar.assert_called_once_with(data_dir)
        create_app.assert_called_once_with()
        app.run.assert_called_once_with(host="127.0.0.1", port=5000, debug=False)

    def test_rejeita_json_com_estrutura_invalida(self):
        data_dir = self.root / "database" / "demo"
        run_demo.inicializar_demo(data_dir)
        (data_dir / "perfis.json").write_text(json.dumps({"not": "a list"}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "perfis.json"):
            run_demo.preparar_ambiente(self.root)


if __name__ == "__main__":
    unittest.main()
