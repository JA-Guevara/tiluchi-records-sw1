"""Caso de uso RF-71: ver usuarios, bloquearlos o desbloquearlos."""

from __future__ import annotations

from tiluchi.cuentas_acceso import api as cuentas_api
from tiluchi.shared.domain.errores import ValidationError
from tiluchi.shared.domain.tipos import Pagina, ParametrosPagina


class ServicioGestionarUsuariosAdmin:
    def listar(
        self, *, busqueda: str | None = None, pagina: int = 1, tamano: int = 20
    ) -> Pagina[cuentas_api.UsuarioDTO]:
        pag = ParametrosPagina(pagina=pagina, tamano=tamano)
        items, total = cuentas_api.listar_usuarios(
            busqueda=busqueda, offset=pag.offset, limite=pag.limite
        )
        return Pagina(items=items, total=total, pagina=pag.pagina, tamano=pag.limite)

    def cambiar_estado(
        self, *, usuario_id: str, activo: bool, actor_admin_id: str
    ) -> cuentas_api.UsuarioDTO:
        if usuario_id == actor_admin_id and not activo:
            raise ValidationError(
                "No puedes bloquear tu propia cuenta de administrador.",
                code="CANNOT_BLOCK_SELF",
            )
        return cuentas_api.actualizar_estado_usuario(
            usuario_id, activo=activo, actor_admin_id=actor_admin_id
        )
