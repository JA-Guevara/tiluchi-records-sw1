"""Caso de uso RF-74: registrar y consultar bitácora de acciones sensibles."""

from __future__ import annotations

from tiluchi.administracion.domain.entidades import RegistroAuditoria
from tiluchi.administracion.domain.puertos import RepositorioAuditoriaPort
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.tipos import Pagina, ParametrosPagina, nuevo_id


class ServicioConsultarAuditoria:
    def __init__(self, *, auditoria: RepositorioAuditoriaPort) -> None:
        self._auditoria = auditoria

    def registrar_desde_evento(self, evento: EventoDominio) -> RegistroAuditoria:
        return self._auditoria.registrar(
            RegistroAuditoria(
                id=nuevo_id(),
                evento=evento.nombre,
                usuario_id=evento.usuario_id,
                recurso_tipo=evento.recurso_tipo,
                recurso_id=evento.recurso_id,
                datos=dict(evento.datos),
                creado_en=evento.ocurrido_en,
            )
        )

    def listar(
        self,
        *,
        usuario_id: str | None = None,
        evento: str | None = None,
        pagina: int = 1,
        tamano: int = 50,
    ) -> Pagina[RegistroAuditoria]:
        pag = ParametrosPagina(pagina=pagina, tamano=tamano)
        items, total = self._auditoria.listar(
            usuario_id=usuario_id,
            evento=evento,
            offset=pag.offset,
            limite=pag.limite,
        )
        return Pagina(items=items, total=total, pagina=pag.pagina, tamano=pag.limite)
