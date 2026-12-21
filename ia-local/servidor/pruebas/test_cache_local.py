"""La inferencia elige pesos instalados, sin recurrir a descargas implícitas."""
import tempfile
import unittest
from pathlib import Path

from servidor.errores import ModeloNoInstalado
from servidor.modelos.cache_local import resolver_snapshot


class CacheLocalTests(unittest.TestCase):
    def test_selecciona_snapshot_referenciado(self):
        with tempfile.TemporaryDirectory() as temporal:
            cache = Path(temporal)
            repo = cache / "models--prueba--modelo"
            (repo / "refs").mkdir(parents=True)
            for revision in ("aaaaaaaa", "bbbbbbbb"):
                snapshot = repo / "snapshots" / revision
                snapshot.mkdir(parents=True)
                (snapshot / "model.bin").write_bytes(b"peso")
            (repo / "refs" / "main").write_text("bbbbbbbb", encoding="utf-8")
            esperado = repo / "snapshots" / "bbbbbbbb"
            self.assertEqual(resolver_snapshot("prueba/modelo", temporal, ("model.bin",)), str(esperado.resolve()))

    def test_modelo_incompleto_no_intenta_descargar(self):
        with tempfile.TemporaryDirectory() as temporal:
            with self.assertRaises(ModeloNoInstalado):
                resolver_snapshot("prueba/modelo", temporal, ("model.bin", "config.json"))

    def test_acepta_directorio_de_pesos_explicito(self):
        with tempfile.TemporaryDirectory() as temporal:
            modelo = Path(temporal) / "modelo"
            modelo.mkdir()
            (modelo / "config.json").write_text("{}", encoding="utf-8")
            self.assertEqual(resolver_snapshot(str(modelo), temporal, ("config.json",)), str(modelo.resolve()))
