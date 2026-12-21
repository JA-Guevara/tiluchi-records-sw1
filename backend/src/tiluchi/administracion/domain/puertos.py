"""Puertos de dominio de administracion (DIP + ISP)."""

from __future__ import annotations

from typing import Any, Protocol

from tiluchi.administracion.domain.entidades import LimitesUsuario, RegistroAuditoria


class RepositorioLimitesPort(Protocol):
    def buscar_por_usuario(self, usuario_id: str) -> LimitesUsuario | None: ...
    def guardar(self, limites: LimitesUsuario) -> LimitesUsuario: ...


class RepositorioAuditoriaPort(Protocol):
    def registrar(self, entrada: RegistroAuditoria) -> RegistroAuditoria: ...
    def listar(
        self,
        *,
        usuario_id: str | None = None,
        evento: str | None = None,
        offset: int = 0,
        limite: int = 50,
    ) -> tuple[list[RegistroAuditoria], int]: ...


class MonitorIALocalPort(Protocol):
    def estado_servidor_modelos(self) -> dict[str, Any]: ...
    def modelos_disponibles(self) -> list[dict[str, Any]]: ...
    def estado_ollama(self) -> dict[str, Any]: ...
