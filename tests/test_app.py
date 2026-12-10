import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app import app


class WebAppTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_homepage_serves_local_css_and_javascript(self):
        with self.client.get("/") as home:
            self.assertEqual(home.status_code, 200)
            for path, mime in (
                ("/static/style.css", "text/css"),
                ("/static/script.js", "text/javascript"),
            ):
                self.assertIn(path, home.get_data(as_text=True))
                with self.client.get(path) as asset:
                    self.assertEqual(asset.status_code, 200)
                    self.assertEqual(asset.mimetype, mime)
                    self.assertTrue(asset.data)

    def test_private_template_directory_is_not_exposed(self):
        self.assertEqual(self.client.get("/static/terminal.py").status_code, 404)

    def test_register_and_read_purchase_using_temporary_history(self):
        purchase = {
            "mercado": "Mercado Exemplo", "data": "2026-12-10", "hora": "10:00",
            "itens": [{"produto": "Arroz", "quantidade": 2, "preco_unitario": 5.0}],
        }
        with TemporaryDirectory() as directory:
            history = Path(directory) / "compras.json"
            with patch("services.historico.obter_caminho_historico", return_value=history):
                created = self.client.post("/api/compras", json=purchase)
                self.assertEqual(created.status_code, 200, created.json)
                self.assertEqual(self.client.get("/api/compras/0").json["compra"]["total_compra"], 10.0)
                self.assertEqual(self.client.get("/api/dashboard").json["dashboard"]["total_gasto"], 10.0)

    def test_endpoints_require_a_json_object(self):
        for route in ("/api/compras", "/api/comparar"):
            for value in ("[]", "null", "{", '"texto"'):
                with self.subTest(route=route, value=value):
                    response = self.client.post(route, data=value, content_type="application/json")
                    self.assertEqual(response.status_code, 400)
                    self.assertIs(response.json["success"], False)

    def test_items_must_be_a_list_of_json_objects(self):
        base = {"mercado": "Mercado Exemplo", "data": "2026-12-10", "hora": "10:00"}
        for items in ("arroz", [3], []):
            with self.subTest(items=items), patch("app.salvar_compra") as save:
                response = self.client.post("/api/compras", json={**base, "itens": items})
                self.assertEqual(response.status_code, 400)
                save.assert_not_called()


if __name__ == "__main__":
    unittest.main()
