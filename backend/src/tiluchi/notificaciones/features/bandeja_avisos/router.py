from fastapi import APIRouter, Depends, Query, Response

from tiluchi.notificaciones.contenedor import servicio_bandeja_avisos
from tiluchi.notificaciones.features.bandeja_avisos.schemas import (
    AvisoSalida,
    CantidadNoLeidosSalida,
    MarcadosSalida,
)
from tiluchi.notificaciones.features.bandeja_avisos.service import ServicioBandejaAvisos
from tiluchi.shared.presentation.dependencias import UsuarioAutenticado, obtener_usuario_actual

router = APIRouter(tags=["Notificaciones"])


@router.get("/notificaciones", response_model=list[AvisoSalida])
def listar_notificaciones(
    solo_no_leidas: bool = True,
    limite: int = Query(50, ge=1, le=200),
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioBandejaAvisos = Depends(servicio_bandeja_avisos),
) -> list[AvisoSalida]:
    return [
        AvisoSalida(
            id=a.id,
            tipo=a.tipo.value,
            titulo=a.titulo,
            cuerpo=a.cuerpo,
            enlace=a.enlace,
            proceso_id=a.proceso_id,
            proyecto_id=a.proyecto_id,
            estado=a.estado_proceso,
            creada_en=a.creado_en,
            leida_en=a.leido_en,
        )
        for a in servicio.listar(usuario.id, limite, solo_no_leidas)
    ]


@router.get("/notificaciones/no-leidas/cantidad", response_model=CantidadNoLeidosSalida)
def contar_no_leidas(
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioBandejaAvisos = Depends(servicio_bandeja_avisos),
) -> CantidadNoLeidosSalida:
    return CantidadNoLeidosSalida(cantidad=servicio.contar_no_leidos(usuario.id))


@router.patch("/notificaciones/{id}/leer", status_code=204)
def marcar_leida(
    id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioBandejaAvisos = Depends(servicio_bandeja_avisos),
) -> Response:
    servicio.marcar_leido(id, usuario.id)
    return Response(status_code=204)


@router.post("/notificaciones/leer-todas", response_model=MarcadosSalida)
def marcar_todas_leidas(
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioBandejaAvisos = Depends(servicio_bandeja_avisos),
) -> MarcadosSalida:
    return MarcadosSalida(marcados=servicio.marcar_todos(usuario.id))
