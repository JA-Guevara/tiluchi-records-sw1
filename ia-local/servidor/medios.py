import os
import shutil
import subprocess
from pathlib import Path

try:
    import imageio_ffmpeg
except Exception:  # pragma: no cover - system FFmpeg remains available in Docker
    imageio_ffmpeg = None


def preparar_ffmpeg() -> None:
    """Hace visible el FFmpeg instalado junto al servidor, incluso usando ASGI directamente."""
    if shutil.which("ffmpeg"):
        return
    scripts = Path(__file__).resolve().parents[1] / ".venv" / "Scripts"
    if (scripts / "ffmpeg.exe").is_file():
        os.environ["PATH"] = str(scripts) + os.pathsep + os.environ.get("PATH", "")


def ffmpeg_executable() -> str:
    preparar_ffmpeg()
    executable = shutil.which("ffmpeg")
    if not executable and imageio_ffmpeg is not None:
        try:
            executable = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            executable = None
    if not executable:
        raise RuntimeError("FFmpeg is required to decode the input file")
    return executable


def extract_audio_to_wav(input_path: str, output_dir: str, name: str = "decoded-audio.wav") -> str:
    """Decode an audio track from audio or video containers into a stable PCM input."""
    if not os.path.isfile(input_path):
        raise FileNotFoundError(f"Music input not found: {input_path}")

    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, name)
    completed = subprocess.run(
        [
            ffmpeg_executable(),
            "-y",
            "-i",
            input_path,
            "-map",
            "0:a:0",
            "-vn",
            "-ac",
            "2",
            "-ar",
            "44100",
            "-c:a",
            "pcm_s16le",
            output_path,
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if completed.returncode != 0 or not os.path.isfile(output_path):
        detail = (completed.stderr or "FFmpeg returned no diagnostic output").strip()[-2000:]
        raise ValueError(f"The uploaded file has no decodable audio track: {detail}")
    return output_path


def codificar_cuadros(cuadros, fps: float, salida: str) -> str:
    """Empaqueta los cuadros que devuelve un modelo de video en un MP4."""
    carpeta = os.path.join(os.path.dirname(salida), "cuadros")
    os.makedirs(carpeta, exist_ok=True)
    for indice, cuadro in enumerate(cuadros):
        cuadro.save(os.path.join(carpeta, f"cuadro-{indice:05d}.png"))
    subprocess.run(
        [ffmpeg_executable(), "-y", "-framerate", f"{max(1.0, float(fps)):.4f}", "-i", os.path.join(carpeta, "cuadro-%05d.png"),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", salida],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", check=True,
    )
    shutil.rmtree(carpeta, ignore_errors=True)
    return salida
