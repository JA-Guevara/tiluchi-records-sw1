"""Enumeraciones puras del dominio TiluchiRecords (cero dependencias externas)."""

from enum import StrEnum


class UserRole(StrEnum):
    USER = "USER"
    ADMIN = "ADMIN"


class MediaAssetOrigin(StrEnum):
    UPLOADED = "UPLOADED"
    GENERATED = "GENERATED"


class MediaAssetStatus(StrEnum):
    UPLOADING = "UPLOADING"
    READY = "READY"
    FAILED = "FAILED"


class MediaAssetKind(StrEnum):
    PROJECT_COVER_IMAGE = "PROJECT_COVER_IMAGE"
    ORIGINAL_AUDIO = "ORIGINAL_AUDIO"
    ORIGINAL_VIDEO = "ORIGINAL_VIDEO"
    INSTRUMENTAL_STEM = "INSTRUMENTAL_STEM"
    VOCAL_STEM = "VOCAL_STEM"
    RECORDED_TAKE = "RECORDED_TAKE"
    FINAL_MIX = "FINAL_MIX"
    FACE_SWAP_SOURCE_IMAGE = "FACE_SWAP_SOURCE_IMAGE"
    FACE_SWAP_SOURCE_VIDEO = "FACE_SWAP_SOURCE_VIDEO"
    FACE_SWAP_PREVIEW_IMAGE = "FACE_SWAP_PREVIEW_IMAGE"
    FACE_SWAP_RESULT_VIDEO = "FACE_SWAP_RESULT_VIDEO"
    STORYBOARD_SCENE_IMAGE = "STORYBOARD_SCENE_IMAGE"
    VIDEO_CLIP = "VIDEO_CLIP"
    FINAL_VIDEOCLIP = "FINAL_VIDEOCLIP"
    KARAOKE_VIDEO = "KARAOKE_VIDEO"
    KARAOKE_PERFORMANCE_VIDEO = "KARAOKE_PERFORMANCE_VIDEO"


class JobType(StrEnum):
    AUDIO_SEPARATION = "AUDIO_SEPARATION"
    GENERATE_FINAL_MIX = "GENERATE_FINAL_MIX"
    GENERATE_KARAOKE = "GENERATE_KARAOKE"
    ANALYZE_VIDEO_FACES = "ANALYZE_VIDEO_FACES"
    FACE_SWAP_PREVIEW = "FACE_SWAP_PREVIEW"
    FACE_SWAP = "FACE_SWAP"
    ANALYZE_AUDIO = "ANALYZE_AUDIO"
    GENERATE_STORYBOARD = "GENERATE_STORYBOARD"
    GENERATE_VIDEO_CLIPS = "GENERATE_VIDEO_CLIPS"
    COMPOSE_VIDEOCLIP = "COMPOSE_VIDEOCLIP"
    PRODUCE_VIDEOCLIP = "PRODUCE_VIDEOCLIP"


class JobStatus(StrEnum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    WAITING_USER = "WAITING_USER"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

    @property
    def is_terminal(self) -> bool:
        return self in {
            JobStatus.COMPLETED,
            JobStatus.FAILED,
            JobStatus.CANCELLED,
        }

    @property
    def is_active(self) -> bool:
        return self in {
            JobStatus.PENDING,
            JobStatus.PROCESSING,
            JobStatus.WAITING_USER,
        }


class FormatoVideo(StrEnum):
    HORIZONTAL_16_9 = "16:9"
    VERTICAL_9_16 = "9:16"
    CUADRADO_1_1 = "1:1"

    @property
    def dimensiones(self) -> tuple[int, int]:
        if self is FormatoVideo.VERTICAL_9_16:
            return (432, 768)
        if self is FormatoVideo.CUADRADO_1_1:
            return (512, 512)
        return (768, 432)


class EstiloMovimiento(StrEnum):
    ZOOM = "zoom"
    PANEO = "paneo"
    SVD = "svd"
