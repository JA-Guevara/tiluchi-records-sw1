"""Configuración tipada desde .env (RNF-05: falla al arrancar si falta un secreto)."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        protected_namespaces=(),
        populate_by_name=True,
    )

    APP_ENV: Literal["development", "test", "production"] = "development"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Secreto obligatorio (sin valor por defecto en código)
    JWT_SECRET: str = Field(..., min_length=32)
    JWT_ACCESS_MINUTES: int = Field(default=15, ge=1, le=120)
    JWT_REFRESH_DAYS: int = Field(default=14, ge=1, le=90)
    COOKIE_SECURE: bool = False

    # Base de datos
    DATABASE_URL: str = "sqlite:///./tiluchi_dev.db"

    # Almacenamiento
    STORAGE_BACKEND: Literal["local", "s3"] = "local"
    STORAGE_LOCAL_DIR: str = "./.almacenamiento_local"
    STORAGE_PUBLIC_BASE_URL: str = "http://127.0.0.1:8000/api/v1"
    S3_ENDPOINT: str = ""
    S3_PUBLIC_ENDPOINT: str = ""
    S3_REGION: str = "us-east-1"
    S3_BUCKET: str = "tiluchi-media"
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    S3_FORCE_PATH_STYLE: bool = True

    # Herramientas multimedia (opcional: PATH o entorno hermano ia-local)
    FFMPEG_PATH: str = ""
    FFPROBE_PATH: str = ""

    # IA híbrida (mismo criterio que el diagramador)
    # auto   -> Ollama local primero y Gemini de respaldo si está apagado
    # ollama -> igual que auto (nombre explícito)
    # gemini -> Gemini primero y Ollama local de respaldo
    # reglas -> sin IA generativa: respuestas de respaldo identificadas
    IA_PROVEEDOR: Literal["auto", "ollama", "gemini", "reglas"] = "auto"

    OLLAMA_BASE_URL: str = Field(
        default="http://127.0.0.1:11434",
        validation_alias=AliasChoices("OLLAMA_BASE_URL", "OLLAMA_URL"),
    )
    OLLAMA_MODELO: str = "qwen3:4b"
    OLLAMA_THINK: bool = False
    OLLAMA_NUM_CTX: int = Field(default=4096, ge=512, le=32768)
    OLLAMA_KEEP_ALIVE: str = "2m"
    OLLAMA_TIMEOUT: float = Field(default=90.0, ge=5.0, le=600.0)

    AI_API_KEY: str = Field(default="", validation_alias=AliasChoices("AI_API_KEY", "GEMINI_API_KEY"))
    AI_MODEL: str = Field(
        default="gemini-3.5-flash-lite", validation_alias=AliasChoices("AI_MODEL", "GEMINI_MODEL")
    )
    AI_TIMEOUT: float = Field(default=30.0, ge=5.0, le=300.0)

    # Servidor de modelos de ia-local (:8100)
    SERVIDOR_MODELOS_URL: str = "http://127.0.0.1:8100"
    SERVIDOR_MODELOS_TIMEOUT: float = Field(default=1800.0, ge=30.0, le=7200.0)
    IA_SEPARACION_RESPALDO: bool = True
    IA_SVD_HABILITADO: bool = False

    # Notificaciones push (cada canal se apaga solo si falta su configuración)
    PUSH_HABILITADO: bool = True
    VAPID_PUBLIC_KEY: str = ""
    VAPID_PRIVATE_KEY: str = ""
    VAPID_SUBJECT: str = "mailto:avisos@tiluchirecords.local"
    FCM_CREDENCIALES_JSON: str = ""

    # Seguridad y worker
    MAX_INTENTOS_LOGIN: int = Field(default=5, ge=1, le=20)
    MINUTOS_BLOQUEO_LOGIN: int = Field(default=15, ge=1, le=120)
    WORKER_POLL_SECONDS: float = Field(default=1.5, ge=0.2, le=30.0)
    WORKER_STALE_MINUTES: int = Field(default=20, ge=1, le=180)

    @field_validator("CORS_ORIGINS")
    @classmethod
    def prohibir_comodin_cors(cls, valor: str) -> str:
        origenes = [item.strip() for item in valor.split(",") if item.strip()]
        if "*" in origenes:
            raise ValueError("CORS_ORIGINS no puede contener '*'.")
        return valor

    @field_validator("VAPID_SUBJECT")
    @classmethod
    def validar_contacto_vapid(cls, valor: str) -> str:
        if not (valor.startswith("mailto:") or valor.startswith("https://")):
            raise ValueError("VAPID_SUBJECT debe empezar con 'mailto:' o 'https://'.")
        return valor

    @property
    def origenes_cors(self) -> list[str]:
        return [item.strip() for item in self.CORS_ORIGINS.split(",") if item.strip()]


@lru_cache(maxsize=1)
def obtener_settings() -> Settings:
    return Settings()


def limpiar_cache_settings() -> None:
    obtener_settings.cache_clear()
