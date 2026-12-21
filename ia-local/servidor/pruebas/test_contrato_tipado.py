"""Contrato del rechazo del proveedor; sin GPU, red ni modificacion de FaceFusion."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from fastapi import HTTPException
from servidor import app
from servidor.errores import ContenidoRechazado
from servidor.modelos.facefusion import FaceFusionProvider


class ContratoTipado(unittest.TestCase):
    def test_rechazo_se_traduce_a_422_y_limpia_resultado(self):
        with tempfile.TemporaryDirectory() as tmp:
            salida=Path(tmp)/"resultado"
            salida.mkdir()
            def rechazar():
                raise ContenidoRechazado("filtro del proveedor")
            with patch.object(app.gpu,"liberar_ollama"), patch.object(app.gpu,"vaciar_cache"):
                with self.assertRaises(HTTPException) as e:
                    app._atender(rechazar,salida)
            self.assertEqual(e.exception.status_code,422)
            self.assertEqual(e.exception.detail["codigo"],"contenido_rechazado")
            self.assertFalse(salida.exists())

    def test_proveedor_lee_senal_explicita_y_no_texto_arbitrario(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta=Path(tmp)
            for nombre in ("facefusion.py","foto.jpg","video.mp4"):
                (carpeta/nombre).touch()
            proveedor=FaceFusionProvider(facefusion_path=tmp,execution_provider="cpu")
            args=(str(carpeta/"foto.jpg"),str(carpeta/"video.mp4"),str(carpeta/"out.mp4"))
            with patch("servidor.modelos.facefusion.subprocess.run",return_value=SimpleNamespace(returncode=1,stdout="MODELO_CONTENIDO_RECHAZADO\n")):
                with self.assertRaises(ContenidoRechazado):
                    proveedor.swap(*args)
            with patch("servidor.modelos.facefusion.subprocess.run",return_value=SimpleNamespace(returncode=1,stdout="error safety generic")):
                with self.assertRaises(RuntimeError):
                    proveedor.swap(*args)

    def test_proveedor_tolera_salida_nativa_ausente_o_no_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            for nombre in ("facefusion.py", "foto.jpg", "video.mp4"):
                (carpeta / nombre).touch()
            proveedor = FaceFusionProvider(facefusion_path=tmp, execution_provider="cpu")
            salida = carpeta / "out.mp4"
            salida.write_bytes(b"video generado")
            args = (str(carpeta / "foto.jpg"), str(carpeta / "video.mp4"), str(salida))
            with patch("servidor.modelos.facefusion.subprocess.run", return_value=SimpleNamespace(returncode=0, stdout=None)) as run:
                self.assertEqual(proveedor.swap(*args), str(salida))
                self.assertEqual(run.call_args.kwargs["encoding"], "utf-8")
                self.assertEqual(run.call_args.kwargs["errors"], "replace")
