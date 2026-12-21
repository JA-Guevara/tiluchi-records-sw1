"""Crea cada IA cuando llega una petición (nada se carga en la GPU al encender el servidor)."""

from servidor import config


def roformer():
    from servidor.modelos.roformer import SeparadorRoformer

    return SeparadorRoformer(config.ROFORMER_MODELO, str(config.CARPETA_ROFORMER))


def demucs():
    from servidor.modelos.demucs import DemucsAudioSeparationProvider

    return DemucsAudioSeparationProvider(
        model=config.DEMUCS_MODELO,
        device="auto",
        timeout_seconds=config.DEMUCS_TIMEOUT_SEGUNDOS,
        cache_dir=str(config.CARPETA_DEMUCS),
    )


def whisper():
    from servidor.modelos.whisper import FasterWhisperTranscriptionProvider

    return FasterWhisperTranscriptionProvider(
        model_size=config.WHISPER_MODELO, cache_dir=str(config.CARPETA_WHISPER),
        device=config.WHISPER_DISPOSITIVO, compute_type=config.WHISPER_COMPUTO,
    )


def facefusion_detector(intervalo_segundos: float = 2.0, max_rostros: int = 12):
    from servidor.modelos.facefusion import FaceIdentityProvider

    return FaceIdentityProvider(
        facefusion_path=str(config.CARPETA_FACEFUSION), execution_provider=config.FACEFUSION_PROVEEDOR,
        sample_interval_seconds=intervalo_segundos, max_identities=max_rostros,
    )


def facefusion_reemplazo(modelo: str = config.FACEFUSION_MODELO):
    from servidor.modelos.facefusion import FaceFusionProvider

    return FaceFusionProvider(
        facefusion_path=str(config.CARPETA_FACEFUSION),
        execution_provider=config.FACEFUSION_PROVEEDOR,
        model=modelo,
        timeout_seconds=config.FACEFUSION_TIMEOUT_SEGUNDOS,
    )


def stable_diffusion():
    from servidor.modelos.stable_diffusion import StableDiffusion

    return StableDiffusion(config.SD_MODELO, str(config.CARPETA_STABLE_DIFFUSION))


def svd():
    from servidor.modelos.svd import StableVideoDiffusion

    return StableVideoDiffusion(config.SVD_MODELO, str(config.CARPETA_SVD))


def animacion_sd():
    from servidor.modelos.animacion_sd import AnimadorDifusionLocal

    return AnimadorDifusionLocal(config.SD_MODELO, str(config.CARPETA_STABLE_DIFFUSION))


FABRICAS = {
    "roformer": roformer, "demucs": demucs, "whisper": whisper,
    "facefusion_detector": facefusion_detector, "facefusion_reemplazo": facefusion_reemplazo,
    "stable_diffusion": stable_diffusion, "svd": svd, "animacion_sd": animacion_sd,
}
