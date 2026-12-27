"""The rules of the backend's folders: presentation -> business -> data, SQL only in data, no SQL Server anywhere.
Needs no database. Run: python -I tests/test_layers.py
"""
import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
MAY_USE = {"data": {"data", "config"}, "business": {"business", "data", "config"}, "presentation": {"presentation", "business", "config"},
           ".": {"presentation", "business", "config"}}
SQL = re.compile(r"\b(SELECT|INSERT INTO|DELETE FROM|UPDATE)\b.*", re.S)
SQL_SERVER = re.compile(r"pyodbc|sql ?server|\bdbo\.|EPICRIG_DB\b|\bODBC\b|TOP \(", re.I)


def files():
    return [(path, path.parent.name if path.parent != BACKEND else ".") for path in BACKEND.rglob("*.py")]


def used_parts(path, layer):
    """Which part of the backend each import points to."""
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            for name in node.names:
                yield name.name.split(".")[0], name.name
        elif isinstance(node, ast.ImportFrom):
            module = (node.module or "").split(".")[0]
            if node.level == 0:
                yield module, node.module
            elif layer != "." and node.level == 1:
                yield layer, node.module
            else:
                for part in [module] if module else [n.name for n in node.names]:
                    yield part, part


class Layers(unittest.TestCase):
    def test_each_layer_uses_only_the_next(self):
        self.assertGreater(len(files()), 15)
        for path, layer in files():
            for part, name in used_parts(path, layer):
                if part in ("presentation", "business", "data", "config"):
                    self.assertIn(part, MAY_USE[layer], f"{path.name} imports {name}")
                self.assertNotIn(part, ("backend", "src", "scripts"), f"{path.name} imports {name}")
                if part == "psycopg":
                    self.assertEqual(path.name, "database.py")
                if part == "fastapi":
                    self.assertIn(layer, ("presentation", "."), path.name)

    def test_sql_is_only_in_the_data_layer(self):
        for path in [p for p, layer in files() if layer != "data"] + list((ROOT / "training").glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    self.assertIsNone(SQL.search(node.value), f"{path.name}:{node.lineno}")

    def test_no_sql_server(self):
        for path in [p for p, _ in files()] + list((ROOT / "training").glob("*.py")) + list((ROOT / "database").glob("*.*")) + list((ROOT / "scripts").glob("*.py")):
            self.assertIsNone(SQL_SERVER.search(path.read_text(encoding="utf-8")), path.name)

    def test_no_leftover_names(self):
        for path, _ in files():
            self.assertIsNone(re.search(r"_v2\b|backend_new|\bfull_|legacy|EPICRIG_FULL_MODEL|EPICRIG_MODEL\b", path.read_text(encoding="utf-8")), path.name)


if __name__ == "__main__":
    unittest.main()
