r"""Pruebas del servidor de modelos con modelos falsos (sin GPU ni descargas).

Ejecutar desde ia-local:  .\.venv\Scripts\python -m unittest discover -s servidor\pruebas -t .
"""

import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

from servidor import app as modulo_app
from servidor import config, ia, medios


class SeparadorFalso:
    def __init__(self, nombre, falla=False):
        self.nombre, self.falla = nombre, falla

    def separate(self, audio, carpeta):
        if self.falla:
            raise RuntimeError("modelo no disponible")
        Path(carpeta).mkdir(parents=True, exist_ok=True)
        rutas = {k: str(Path(carpeta) / f"{k}.wav") for k in ("vocals", "instrumental")}
        for ruta in rutas.values():
            shutil.copyfile(audio, ruta)
        return {**rutas, "model": self.nombre}


class WhisperFalso:
    ultima = {}

    def transcribe(self, audio, translate=False, language=None):
        WhisperFalso.ultima = {"translate": translate, "language": language}
        return {"language": language or "es", "segments": [{"start": 0.0, "end": 2.0, "text": "hola"}]}

    def release(self):
        WhisperFalso.ultima["liberado"] = True


class DetectorFalso:
    parametros = {}

    def __init__(self, **parametros):
        DetectorFalso.parametros = parametros

    def analyze(self, video, carpeta, progress_callback=None):
        miniatura = Path(carpeta) / "rostro-1.jpg"
        miniatura.write_bytes(b"jpg")
        return [{"id": "rostro-1", "thumbnailPath": str(miniatura), "referenceFrameNumber": 12, "referenceFacePosition": 0,
                 "timestampSeconds": 0.5, "appearanceCount": 3, "confidence": 0.91, "boundingBox": [1, 2, 3, 4]}]


class ReemplazoFalso:
    ultima = {}

    def __init__(self, modelo="hyperswap_1a_256"):
        self.model = modelo

    def swap(self, foto, video, salida, reference_frame_number=0, reference_face_position=0, **kwargs):
        ReemplazoFalso.ultima = {
            "reference_frame_number": reference_frame_number,
            "reference_face_position": reference_face_position,
            **kwargs,
        }
        shutil.copyfile(video, salida)
        return salida


class SDFalso:
    ultima = {}

    def generar(self, prompt, salida, **parametros):
        SDFalso.ultima = {"prompt": prompt, **parametros}
        Path(salida).write_bytes(b"png")
        return {"semilla": parametros.get("semilla") or 7, "ancho": parametros["ancho"], "alto": parametros["alto"], "pasos": parametros["pasos"]}


class SVDFalso:
    def animar(self, imagen, **parametros):
        return ["cuadro"] * parametros["cuadros"], {"semilla": 1, "cuadros": parametros["cuadros"], "fps": parametros["fps"],
                                                    "motion_bucket_id": parametros["motion_bucket_id"]}


def falsas(roformer_falla=False):
    return {
        "roformer": lambda: SeparadorFalso("vocals_mel_band_roformer", roformer_falla),
        "demucs": lambda: SeparadorFalso("htdemucs"),
        "whisper": WhisperFalso,
        "facefusion_detector": DetectorFalso,
        "facefusion_reemplazo": ReemplazoFalso,
        "stable_diffusion": SDFalso,
        "svd": SVDFalso,
        "animacion_sd": SVDFalso,
    }


class Pruebas(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "facefusion").mkdir()
        (self.tmp / "facefusion" / "facefusion.py").write_text("# falso")
        (self.tmp / "svd").mkdir()
        (self.tmp / "sd").mkdir()
        parches = [
            mock.patch.object(config, "CARPETA_RESULTADOS", self.tmp / ".resultados"),
            mock.patch.object(config, "CARPETA_FACEFUSION", self.tmp / "facefusion"),
            mock.patch.object(config, "CARPETA_SVD", self.tmp / "svd"),
            mock.patch.object(config, "CARPETA_STABLE_DIFFUSION", self.tmp / "sd"),
            mock.patch.object(config, "RAIZ", self.tmp),
            mock.patch.dict(ia.FABRICAS, falsas()),
            mock.patch.object(medios, "extract_audio_to_wav", lambda entrada, carpeta, name="decoded-audio.wav": entrada),
            mock.patch.object(medios, "codificar_cuadros", lambda cuadros, fps, salida: Path(salida).write_bytes(b"mp4")),
            mock.patch.object(modulo_app.gpu, "liberar_ollama"),
        ]
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.cliente = TestClient(modulo_app.app)

    def bajar(self, url):
        respuesta = self.cliente.get(url)
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        return respuesta.content

    # --- estado
    def test_salud(self):
        datos = self.cliente.get("/salud").json()
        self.assertEqual(datos["estado"], "ok")
        self.assertFalse(datos["ocupado"])

    def test_modelos(self):
        (self.tmp / "whisper").mkdir()
        (self.tmp / "whisper" / "model.bin").write_bytes(b"x")
        lista = self.cliente.get("/modelos").json()["modelos"]
        self.assertEqual([m["ia"] for m in lista], ["RoFormer", "Demucs", "Whisper", "FaceFusion", "Stable Diffusion", "SVD"])
        self.assertTrue(next(m for m in lista if m["ia"] == "Whisper")["descargado"])

    def test_no_menciona_a_ninguna_aplicacion(self):
        documento = self.cliente.get("/openapi.json").text.lower()
        for palabra in ("tiluchi", "karaoke", "videoclip", "backend", "proyecto"):
            self.assertNotIn(palabra, documento)

    # --- audio
    def test_separar_con_roformer(self):
        datos = self.cliente.post("/audio/separar", files={"archivo": ("a.mp3", b"audio")}).json()
        self.assertEqual(datos["modelo"], "roformer")
        self.assertEqual(self.bajar(datos["archivos"]["voz"]), b"audio")
        self.assertEqual(self.bajar(datos["archivos"]["instrumental"]), b"audio")

    def test_separar_con_demucs(self):
        datos = self.cliente.post("/audio/separar", files={"archivo": ("a.wav", b"a")}, data={"modelo": "demucs"}).json()
        self.assertEqual(datos["version_modelo"], "htdemucs")

    def test_si_falla_no_cambia_de_modelo_por_su_cuenta(self):
        with mock.patch.dict(ia.FABRICAS, falsas(roformer_falla=True)):
            r = self.cliente.post("/audio/separar", files={"archivo": ("a.wav", b"a")})
        self.assertEqual(r.status_code, 500)
        self.assertIn("modelo no disponible", r.json()["detail"])

    def test_modelo_de_separacion_invalido(self):
        r = self.cliente.post("/audio/separar", files={"archivo": ("a.wav", b"a")}, data={"modelo": "otro"})
        self.assertEqual(r.status_code, 422)

    def test_transcribir_con_idioma_y_traduccion(self):
        datos = self.cliente.post("/audio/transcribir", files={"archivo": ("v.wav", b"a")},
                                  data={"idioma": "es", "traducir": "true"}).json()
        self.assertEqual(datos["segments"][0]["text"], "hola")
        self.assertEqual(WhisperFalso.ultima, {"translate": True, "language": "es", "liberado": True})

    # --- rostros
    def test_detectar_devuelve_datos_tecnicos_y_miniatura(self):
        datos = self.cliente.post("/rostros/detectar", files={"video": ("v.mp4", b"video")},
                                  data={"intervalo_segundos": "1", "max_rostros": "5"}).json()
        rostro = datos["rostros"][0]
        self.assertEqual(set(rostro), {"id", "frame_referencia", "posicion_rostro", "segundo", "apariciones", "confianza", "bbox", "miniatura_url"})
        self.assertEqual(self.bajar(rostro["miniatura_url"]), b"jpg")
        self.assertEqual(DetectorFalso.parametros, {"intervalo_segundos": 1.0, "max_rostros": 5})

    def test_reemplazar_con_modelo_elegido(self):
        r = self.cliente.post("/rostros/reemplazar", files={"video": ("v.mp4", b"video"), "foto": ("c.png", b"foto")},
                              data={"frame_referencia": 12, "posicion_rostro": 0, "modelo": "inswapper_128_fp16"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["modelo"], "inswapper_128_fp16")
        self.assertEqual(self.bajar(r.json()["archivo"]), b"video")

    def test_reemplazar_modelo_no_permitido(self):
        r = self.cliente.post("/rostros/reemplazar", files={"video": ("v.mp4", b"v"), "foto": ("c.png", b"f")}, data={"modelo": "x"})
        self.assertEqual(r.status_code, 400)

    def test_sin_facefusion_responde_503(self):
        (self.tmp / "facefusion" / "facefusion.py").unlink()
        r = self.cliente.post("/rostros/detectar", files={"video": ("v.mp4", b"video")})
        self.assertEqual(r.status_code, 503)

    # --- imagen y video
    def test_generar_imagen_con_todos_los_parametros(self):
        cuerpo = {"prompt": "a lighthouse", "negative_prompt": "blurry", "ancho": 640, "alto": 384, "pasos": 20, "guia": 6.0, "semilla": 42}
        datos = self.cliente.post("/imagenes/generar", json=cuerpo).json()
        self.assertEqual(SDFalso.ultima, {"prompt": "a lighthouse", "negative_prompt": "blurry", "ancho": 640, "alto": 384,
                                          "pasos": 20, "guia": 6.0, "semilla": 42})
        self.assertEqual(self.bajar(datos["archivo"]), b"png")

    def test_imagen_valida_parametros(self):
        self.assertEqual(self.cliente.post("/imagenes/generar", json={"prompt": "x", "ancho": 5000}).status_code, 422)

    def test_animar(self):
        self.assertEqual(self.cliente.post("/video/animar", files={"imagen": ("i.png", b"i")}).status_code, 503)
        (self.tmp / "svd" / "unet.fp16.safetensors").write_bytes(b"pesos")
        r = self.cliente.post("/video/animar", files={"imagen": ("i.png", b"i")}, data={"cuadros": "8", "motion_bucket_id": "90", "fps": "6"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual((r.json()["cuadros"], r.json()["motion_bucket_id"]), (8, 90))
        self.assertEqual(self.bajar(r.json()["archivo"]), b"mp4")

    def test_animar_usa_sd_img2img_si_no_hay_svd(self):
        (self.tmp / "sd" / "unet.safetensors").write_bytes(b"pesos")
        r = self.cliente.post(
            "/video/animar",
            files={"imagen": ("i.png", b"i")},
            data={"cuadros": "20", "fps": "12", "prompt": "neon stage"},
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.bajar(r.json()["archivo"]), b"mp4")

    def test_reemplazar_reenvia_modo_selector_y_distancia(self):
        r = self.cliente.post(
            "/rostros/reemplazar",
            files={"video": ("v.mp4", b"video"), "foto": ("c.png", b"foto")},
            data={"modo_selector": "one", "distancia_rostro": "0.75"},
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(ReemplazoFalso.ultima["selector_mode"], "one")
        self.assertEqual(ReemplazoFalso.ultima["reference_face_distance"], 0.75)

    def test_interpolar_cuadros_genera_transicion_suave(self):
        from PIL import Image
        from servidor.modelos.animacion_sd import interpolar_cuadros

        a = Image.new("RGB", (16, 16), (0, 0, 0))
        b = Image.new("RGB", (16, 16), (200, 100, 50))
        frames = interpolar_cuadros(a, b, 4)
        self.assertEqual(len(frames), 4)
        self.assertEqual(frames[0].getpixel((0, 0)), (0, 0, 0))
        self.assertGreater(frames[-1].getpixel((0, 0))[0], 120)

    # --- GPU, errores y archivos
    def test_libera_ollama_antes_de_usar_la_gpu(self):
        self.cliente.post("/imagenes/generar", json={"prompt": "x"})
        modulo_app.gpu.liberar_ollama.assert_called_with(config.OLLAMA_URL)

    def test_error_del_modelo_responde_500(self):
        class Rota:
            def transcribe(self, audio, translate=False, language=None):
                raise RuntimeError("CUDA out of memory")

        with mock.patch.dict(ia.FABRICAS, {"whisper": Rota}):
            r = self.cliente.post("/audio/transcribir", files={"archivo": ("v.wav", b"a")})
        self.assertEqual(r.status_code, 500)
        self.assertIn("out of memory", r.json()["detail"])

    def test_no_guarda_las_entradas_y_protege_los_resultados(self):
        datos = self.cliente.post("/audio/separar", files={"archivo": ("a.wav", b"a")}).json()
        identificador = datos["archivos"]["voz"].split("/")[2]
        carpeta = self.tmp / ".resultados" / identificador
        self.assertFalse((carpeta / "entrada").exists())
        self.assertEqual(self.cliente.get(f"/resultados/{identificador}/entrada").status_code, 404)
        self.assertEqual(self.cliente.get("/resultados/no-valido/voz.wav").status_code, 404)
        self.assertEqual(self.cliente.delete(f"/resultados/{identificador}").status_code, 200)
        self.assertEqual(self.cliente.get(datos["archivos"]["voz"]).status_code, 404)

    def test_borra_carpeta_completa_si_falla_peticion(self):
        with mock.patch.dict(ia.FABRICAS, falsas(roformer_falla=True)):
            r = self.cliente.post("/audio/separar", files={"archivo": ("a.wav", b"a")})
        self.assertEqual(r.status_code, 500)
        resultados = self.tmp / ".resultados"
        huerfanas = list(resultados.iterdir()) if resultados.is_dir() else []
        self.assertEqual(huerfanas, [])

    def test_timeout_del_modelo_responde_504(self):
        class Lento:
            def __init__(self, modelo="hyperswap_1a_256"):
                pass

            def swap(self, *args, **kwargs):
                raise TimeoutError("FaceFusion superó el límite")

        with mock.patch.dict(ia.FABRICAS, {"facefusion_reemplazo": Lento}):
            r = self.cliente.post("/rostros/reemplazar", files={"video": ("v.mp4", b"v"), "foto": ("c.png", b"f")})
        self.assertEqual(r.status_code, 504)
        self.assertIn("límite", r.json()["detail"])

    def test_reemplazar_sobre_imagen_devuelve_imagen(self):
        # Vista previa: el destino es un fotograma; FaceFusion exige salida del mismo tipo.
        r = self.cliente.post("/rostros/reemplazar", files={"video": ("frame_0.jpg", b"imagen"), "foto": ("c.png", b"foto")})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertTrue(r.json()["archivo"].endswith("/resultado.jpg"))

    def test_reemplazar_sin_extension_usa_mp4(self):
        r = self.cliente.post("/rostros/reemplazar", files={"video": ("sin_extension", b"video"), "foto": ("c.png", b"foto")})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertTrue(r.json()["archivo"].endswith("/resultado.mp4"))

    def test_modelos_no_marca_descargado_con_archivos_de_config_o_lock(self):
        (self.tmp / "svd" / "model_index.json").write_text("{}")
        carpeta_ff = self.tmp / "facefusion" / ".assets" / "models"
        carpeta_ff.mkdir(parents=True)
        (carpeta_ff / "yoloface_8n.onnx").write_bytes(b"ok")
        lista = self.cliente.get("/modelos").json()["modelos"]
        self.assertFalse(next(m for m in lista if m["ia"] == "SVD")["descargado"])
        self.assertFalse(next(m for m in lista if m["ia"] == "FaceFusion")["descargado"])
        (carpeta_ff / f"{config.FACEFUSION_MODELO}.onnx").write_bytes(b"ok")
        lista = self.cliente.get("/modelos").json()["modelos"]
        self.assertTrue(next(m for m in lista if m["ia"] == "FaceFusion")["descargado"])

    def test_whisper_en_cpu_ajusta_compute_type_float16_a_int8(self):
        from servidor.modelos.whisper import FasterWhisperTranscriptionProvider

        proveedor = FasterWhisperTranscriptionProvider(
            model_size="large-v3-turbo", cache_dir=str(self.tmp), device="cpu", compute_type="int8_float16"
        )
        self.assertEqual(proveedor.compute_type, "int8")

    def test_roformer_distingue_vocals_e_instrumental_aunque_entrada_contenga_vocal(self):
        from servidor.modelos.roformer import _elegir_pista

        salidas = [
            str(self.tmp / "mi_cancion_vocal_(Instrumental)_roformer.wav"),
            str(self.tmp / "mi_cancion_vocal_(Vocals)_roformer.wav"),
        ]
        voz = _elegir_pista(salidas, ("(vocals)", "_vocals", "vocals"), excluir=("instrumental", "no_vocals"))
        self.assertEqual(voz, salidas[1])

    def test_facefusion_detector_tiene_metodo_release(self):
        from servidor.modelos.facefusion import FaceIdentityProvider

        self.assertTrue(callable(getattr(FaceIdentityProvider, "release", None)))


if __name__ == "__main__":
    unittest.main()
