"""FaceFusion: detecta y agrupa rostros en un video, y reemplaza un rostro (hyperswap / inswapper)."""

import gc
import math
import os
import subprocess
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional

import numpy as np


from servidor.errores import ContenidoRechazado


def cluster_face_detections(
    detections: List[Dict], distance_threshold: float = 0.55
) -> List[Dict]:
    """Groups ArcFace embeddings that represent the same person."""
    clusters: List[Dict] = []
    for detection in detections:
        embedding = np.asarray(detection["embedding"], dtype=np.float32)
        norm = float(np.linalg.norm(embedding))
        if norm == 0:
            continue
        embedding = embedding / norm

        best_cluster = None
        best_distance = float("inf")
        for cluster in clusters:
            distance = 1.0 - float(np.dot(embedding, cluster["centroid"]))
            if distance < best_distance:
                best_distance = distance
                best_cluster = cluster

        if best_cluster is None or best_distance > distance_threshold:
            clusters.append(
                {
                    "centroid": embedding,
                    "detections": [detection],
                    "best": detection,
                }
            )
            continue

        best_cluster["detections"].append(detection)
        embeddings = [
            np.asarray(item["embedding"], dtype=np.float32)
            for item in best_cluster["detections"]
        ]
        centroid = np.mean(embeddings, axis=0)
        best_cluster["centroid"] = centroid / max(float(np.linalg.norm(centroid)), 1e-8)
        if detection["quality"] > best_cluster["best"]["quality"]:
            best_cluster["best"] = detection

    return sorted(
        clusters,
        key=lambda cluster: (
            len(cluster["detections"]),
            cluster["best"]["quality"],
        ),
        reverse=True,
    )



# Mensajes de validación de FaceFusion que indican una entrada inválida, no una falla temporal.
_ERRORES_DE_ENTRADA = (
    "match the target and output extension",
    "select an image for source path",
    "select an image or video for target path",
    "select a file or directory for output path",
    "no source face",
    "no target face",
    "cannot extract",
    "invalid value",
)
_EXTENSIONES_IMAGEN = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
_MODOS_SELECTOR = {"reference", "one", "many"}

class FaceIdentityProvider:
    """Samples a video and creates persistent identities from facial embeddings."""

    def __init__(
        self,
        facefusion_path: str,
        execution_provider: str = "auto",
        sample_interval_seconds: float = 2.0,
        max_samples: int = 120,
        max_identities: int = 12,
    ):
        self.facefusion_path = Path(facefusion_path)
        self.execution_provider = self._resolve_execution_provider(execution_provider)
        self.sample_interval_seconds = max(0.5, sample_interval_seconds)
        self.max_samples = max(1, max_samples)
        self.max_identities = max(1, max_identities)
        self._initialized = False

    def analyze(
        self,
        video_path: str,
        output_dir: str,
        progress_callback: Optional[Callable[[int], None]] = None,
    ) -> List[Dict]:
        if not os.path.isfile(video_path):
            raise FileNotFoundError(f"Target video not found: {video_path}")
        if not (self.facefusion_path / "facefusion.py").is_file():
            raise RuntimeError(
                f"FaceFusion installation not found at {self.facefusion_path}"
            )

        self._initialize_facefusion()
        import cv2
        from facefusion.face_creator import get_many_faces

        capture = cv2.VideoCapture(video_path)
        if not capture.isOpened():
            raise ValueError("No se pudo abrir el video para detectar rostros")

        fps = float(capture.get(cv2.CAP_PROP_FPS) or 0)
        frame_total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        if fps <= 0 or frame_total <= 0:
            capture.release()
            raise ValueError("El video no contiene una linea de tiempo valida")

        duration = frame_total / fps
        sample_count = min(
            self.max_samples,
            max(1, int(math.ceil(duration / self.sample_interval_seconds))),
        )
        if sample_count == 1:
            frame_numbers = [0]
        else:
            frame_numbers = sorted(
                {
                    min(frame_total - 1, round(index * (frame_total - 1) / (sample_count - 1)))
                    for index in range(sample_count)
                }
            )

        detections: List[Dict] = []
        try:
            for sample_index, frame_number in enumerate(frame_numbers):
                capture.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
                ok, frame = capture.read()
                if not ok or frame is None:
                    continue

                faces = get_many_faces([frame])
                ordered_faces = sorted(faces, key=self._face_area, reverse=True)
                for position, face in enumerate(ordered_faces):
                    area = self._face_area(face)
                    detector_score = float(face.score_set.get("detector") or 0)
                    detections.append(
                        {
                            "embedding": face.embedding_norm,
                            "frame": frame.copy(),
                            "frameNumber": frame_number,
                            "timestampSeconds": round(frame_number / fps, 3),
                            "facePosition": position,
                            "boundingBox": [float(value) for value in face.bounding_box],
                            "quality": detector_score * max(area, 1.0),
                            "confidence": detector_score,
                        }
                    )

                if progress_callback:
                    progress_callback(
                        min(95, 10 + round(85 * (sample_index + 1) / len(frame_numbers)))
                    )
        finally:
            capture.release()

        clusters = cluster_face_detections(detections)[: self.max_identities]
        identities = []
        output = Path(output_dir)
        output.mkdir(parents=True, exist_ok=True)
        for index, cluster in enumerate(clusters, start=1):
            best = cluster["best"]
            thumbnail_path = output / f"rostro-{index}.jpg"
            self._write_thumbnail(best, str(thumbnail_path))
            identities.append(
                {
                    "id": f"rostro-{index}",
                    "thumbnailPath": str(thumbnail_path),
                    "referenceFrameNumber": best["frameNumber"],
                    "referenceFacePosition": best["facePosition"],
                    "timestampSeconds": best["timestampSeconds"],
                    "appearanceCount": len(cluster["detections"]),
                    "confidence": round(best["confidence"], 3),
                    "boundingBox": [round(v, 1) for v in best["boundingBox"]],
                }
            )
        return identities

    def _initialize_facefusion(self) -> None:
        if self._initialized:
            return
        root = str(self.facefusion_path)
        if root not in sys.path:
            sys.path.insert(0, root)

        from facefusion import state_manager
        from facefusion import face_classifier, face_detector, face_recognizer

        values = {
            "face_detector_model": "yolo_face",
            "face_detector_size": "640x640",
            "face_detector_margin": [0, 0, 0, 0],
            "face_detector_angles": [0],
            "face_detector_score": 0.6,
            "face_landmarker_model": "2dfan4",
            "face_landmarker_score": 0.0,
            "execution_device_ids": ["0"],
            "execution_providers": [self.execution_provider],
            "download_providers": ["github", "huggingface"],
            "download_scope": "lite",
        }
        for key, value in values.items():
            state_manager.init_item(key, value)

        checks = [
            face_detector.pre_check(),
            face_recognizer.pre_check(),
            face_classifier.pre_check(),
        ]
        if not all(checks):
            raise RuntimeError("No se pudieron preparar los modelos de deteccion facial")
        self._initialized = True

    def _write_thumbnail(self, detection: Dict, output_path: str) -> None:
        import cv2

        frame = detection["frame"]
        height, width = frame.shape[:2]
        left, top, right, bottom = detection["boundingBox"]
        face_width = max(1.0, right - left)
        face_height = max(1.0, bottom - top)
        padding = 0.45
        x1 = max(0, int(left - face_width * padding))
        y1 = max(0, int(top - face_height * padding))
        x2 = min(width, int(right + face_width * padding))
        y2 = min(height, int(bottom + face_height * padding))
        crop = frame[y1:y2, x1:x2]
        if crop.size == 0:
            raise ValueError("No se pudo crear la miniatura de un rostro detectado")
        crop = cv2.resize(crop, (256, 256), interpolation=cv2.INTER_AREA)
        if not cv2.imwrite(output_path, crop, [cv2.IMWRITE_JPEG_QUALITY, 82]):
            raise RuntimeError("No se pudo guardar la miniatura facial")

    def release(self) -> None:
        """Libera las sesiones ONNX de FaceFusion cargadas en VRAM (clave en GPUs de 4 GB)."""
        if self._initialized:
            try:
                from facefusion import face_classifier, face_detector, face_landmarker, face_recognizer

                for modulo in (face_detector, face_recognizer, face_classifier, face_landmarker):
                    limpiar = getattr(modulo, "clear_inference_pool", None)
                    if callable(limpiar):
                        limpiar()
            except Exception:  # noqa: BLE001
                pass
            try:
                from facefusion import inference_manager

                limpiar_global = getattr(inference_manager, "clear_inference_pool", None)
                if callable(limpiar_global):
                    limpiar_global()
            except Exception:  # noqa: BLE001
                pass
            self._initialized = False
        gc.collect()

    @staticmethod
    def _face_area(face) -> float:
        left, top, right, bottom = face.bounding_box
        return max(0.0, float(right - left)) * max(0.0, float(bottom - top))

    @staticmethod
    def _resolve_execution_provider(configured: str) -> str:
        if configured in {"cpu", "cuda"}:
            return configured
        try:
            import onnxruntime

            if "CUDAExecutionProvider" in onnxruntime.get_available_providers():
                return "cuda"
        except ImportError:
            pass
        return "cpu"


class FaceFusionProvider:
    """Runs FaceFusion headlessly and returns an actually processed video."""

    def __init__(
        self,
        facefusion_path: str = "/opt/facefusion",
        execution_provider: str = "auto",
        model: str = "inswapper_128_fp16",
        timeout_seconds: int = 1800,
    ):
        self.facefusion_path = Path(facefusion_path)
        self.execution_provider = self._resolve_execution_provider(execution_provider)
        self.model = model
        self.timeout_seconds = max(60, int(timeout_seconds))

    def swap(
        self,
        source_image_path: str,
        target_video_path: str,
        output_path: str,
        reference_frame_number: int = 0,
        reference_face_position: int = 0,
        selector_mode: str = "reference",
        reference_face_distance: float = 0.6,
    ) -> str:
        self._require_file(source_image_path, "Source face image")
        self._require_file(target_video_path, "Target video")

        entrypoint = self.facefusion_path / "facefusion.py"
        if not entrypoint.is_file():
            raise RuntimeError(f"FaceFusion installation not found at {entrypoint}")

        modo = selector_mode if selector_mode in _MODOS_SELECTOR else "reference"
        distancia = max(0.1, min(1.5, float(reference_face_distance)))
        es_imagen = Path(target_video_path).suffix.lower() in _EXTENSIONES_IMAGEN
        tiene_occluder = (self.facefusion_path / ".assets" / "models" / "xseg_1.onnx").is_file()

        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        command = [
            sys.executable,
            str(Path(__file__).with_name("facefusion_cli.py")),
            "headless-run",
            "--source-paths",
            source_image_path,
            "--target-path",
            target_video_path,
            "--output-path",
            output_path,
            "--processors",
            "face_swapper",
            "--face-swapper-model",
            self.model,
            "--face-detector-score",
            "0.5",
            "--face-mask-types",
            *(("box", "occlusion") if tiene_occluder else ("box",)),
            "--face-selector-mode",
            modo,
        ]
        if modo == "reference":
            command.extend(
                [
                    "--reference-face-position",
                    str(max(0, int(reference_face_position))),
                    "--reference-frame-number",
                    str(max(0, int(reference_frame_number))),
                    "--reference-face-distance",
                    f"{distancia:.2f}",
                ]
            )
        command.extend(
            [
                "--execution-providers",
                self.execution_provider,
                "--execution-thread-count",
                "2",
                "--video-memory-strategy",
                "strict",
            ]
        )
        if es_imagen:
            command.extend(["--output-image-quality", "95"])
        else:
            command.extend(
                [
                    "--output-video-encoder",
                    "libx264",
                    "--output-video-quality",
                    "90",
                ]
            )
        command.extend(["--log-level", "info"])
        try:
            completed = subprocess.run(
                command,
                cwd=self.facefusion_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
                timeout=self.timeout_seconds,
            )
        except subprocess.TimeoutExpired as error:
            raise TimeoutError(
                f"FaceFusion superó el límite de {self.timeout_seconds} s: {self._tail(error.output or '')}"
            ) from error
        if "MODELO_CONTENIDO_RECHAZADO" in (completed.stdout or "").splitlines():
            raise ContenidoRechazado("Contenido rechazado por el analizador del modelo.")
        if completed.returncode != 0:
            salida = completed.stdout or ""
            if any(frase in salida.lower() for frase in _ERRORES_DE_ENTRADA):
                # Error de los datos enviados: repetir la misma petición nunca funcionará (HTTP 400).
                raise ValueError(f"FaceFusion rechazó la entrada: {self._tail(salida)}")
            raise RuntimeError(f"FaceFusion failed: {self._tail(salida)}")
        if not output.is_file() or output.stat().st_size == 0:
            raise RuntimeError(
                "FaceFusion completed without a valid result video. "
                f"Output: {self._tail(completed.stdout)}"
            )
        return str(output)


    def _resolve_execution_provider(self, configured: str) -> str:
        if configured in {"cpu", "cuda"}:
            return configured
        try:
            import onnxruntime

            if "CUDAExecutionProvider" in onnxruntime.get_available_providers():
                return "cuda"
        except ImportError:
            pass
        return "cpu"

    def _require_file(self, path: str, label: str) -> None:
        if not os.path.isfile(path):
            raise FileNotFoundError(f"{label} not found: {path}")

    def _tail(self, value: str, length: int = 3000) -> str:
        normalized = (value or "no process output").strip()
        return normalized[-length:]
