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
            # Validación del proveedor: es un error de entrada (400), no se debe reintentar
            mensaje="[FACEFUSION.CORE] processing step 1 of 1\n[FACEFUSION.CORE] match the target and output extension!\n"
            with patch("servidor.modelos.facefusion.subprocess.run",return_value=SimpleNamespace(returncode=1,stdout=mensaje)):
                with self.assertRaises(ValueError):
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

    def test_proveedor_ajusta_banderas_segun_imagen_video_y_selector(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            (carpeta / "facefusion.py").touch()
            (carpeta / "foto.jpg").touch()
            (carpeta / "frame.jpg").touch()
            (carpeta / "video.mp4").touch()
            occluder = carpeta / ".assets" / "models" / "xseg_1.onnx"
            occluder.parent.mkdir(parents=True)
            occluder.touch()

            proveedor = FaceFusionProvider(facefusion_path=tmp, execution_provider="cpu")
            out_img = carpeta / "out.jpg"
            out_img.write_bytes(b"img")
            with patch(
                "servidor.modelos.facefusion.subprocess.run",
                return_value=SimpleNamespace(returncode=0, stdout=""),
            ) as run_img:
                proveedor.swap(
                    str(carpeta / "foto.jpg"),
                    str(carpeta / "frame.jpg"),
                    str(out_img),
                    selector_mode="reference",
                    reference_face_distance=0.65,
                )
            cmd_img = run_img.call_args.args[0]
            self.assertIn("--output-image-quality", cmd_img)
            self.assertIn("95", cmd_img)
            self.assertNotIn("--output-video-encoder", cmd_img)
            self.assertIn("occlusion", cmd_img)
            self.assertIn("0.65", cmd_img)

            out_vid = carpeta / "out.mp4"
            out_vid.write_bytes(b"vid")
            with patch(
                "servidor.modelos.facefusion.subprocess.run",
                return_value=SimpleNamespace(returncode=0, stdout=""),
            ) as run_vid:
                proveedor.swap(
                    str(carpeta / "foto.jpg"),
                    str(carpeta / "video.mp4"),
                    str(out_vid),
                    selector_mode="many",
                )
            cmd_vid = run_vid.call_args.args[0]
            self.assertIn("--output-video-encoder", cmd_vid)
            self.assertNotIn("--reference-face-distance", cmd_vid)
            self.assertEqual(cmd_vid[cmd_vid.index("--face-selector-mode") + 1], "many")

            with patch(
                "servidor.modelos.facefusion.subprocess.run",
                return_value=SimpleNamespace(returncode=1, stdout="No target face detected"),
            ):
                with self.assertRaises(ValueError):
                    proveedor.swap(
                        str(carpeta / "foto.jpg"),
                        str(carpeta / "frame.jpg"),
                        str(out_img),
                    )
