from fastapi import APIRouter, Depends, Response

from tiluchi.notificaciones.contenedor import servicio_dispositivos_push
from tiluchi.notificaciones.features.dispositivos_push.schemas import (
    BajaDispositivoEntrada,
    ConfiguracionPushSalida,
    DispositivoSalida,
    PruebaSalida,
    RegistrarDispositivoEntrada,
)
from tiluchi.notificaciones.features.dispositivos_push.service import (
    CanalPush,
    Dispositivo,
    ServicioDispositivosPush,
)
from tiluchi.shared.presentation.dependencias import UsuarioAutenticado, obtener_usuario_actual

router = APIRouter(tags=["Notificaciones"])


def _salida(d: Dispositivo) -> DispositivoSalida:
    return DispositivoSalida(
        id=d.id,
        canal=d.canal.value,
        plataforma=d.plataforma,
        nombre=d.nombre,
        creado_en=d.creado_en,
        ultimo_uso_en=d.ultimo_uso_en,
    )


@router.get("/notificaciones/push/configuracion", response_model=ConfiguracionPushSalida)
def configuracion_push(
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioDispositivosPush = Depends(servicio_dispositivos_push),
) -> ConfiguracionPushSalida:
    cfg = servicio.configuracion()
    return ConfiguracionPushSalida(
        canales_activos=[c.value for c in cfg.canales_activos],
        clave_publica_web_push=cfg.clave_publica_web_push,
    )


@router.post("/notificaciones/dispositivos", response_model=DispositivoSalida, status_code=201)
def registrar_dispositivo(
    datos: RegistrarDispositivoEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioDispositivosPush = Depends(servicio_dispositivos_push),
) -> DispositivoSalida:
    dispositivo = servicio.registrar(
        usuario.id,
        CanalPush(datos.canal),
        datos.destino,
        p256dh=datos.p256dh,
        auth=datos.auth,
        plataforma=datos.plataforma,
        nombre=datos.nombre,
    )
    return _salida(dispositivo)


@router.get("/notificaciones/dispositivos", response_model=list[DispositivoSalida])
def listar_dispositivos(
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioDispositivosPush = Depends(servicio_dispositivos_push),
) -> list[DispositivoSalida]:
    return [_salida(d) for d in servicio.listar(usuario.id)]


@router.delete("/notificaciones/dispositivos/{id}", status_code=204)
def eliminar_dispositivo(
    id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioDispositivosPush = Depends(servicio_dispositivos_push),
) -> Response:
    servicio.eliminar(id, usuario.id)
    return Response(status_code=204)


@router.post("/notificaciones/dispositivos/baja", status_code=204)
def dar_de_baja_dispositivo(
    datos: BajaDispositivoEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioDispositivosPush = Depends(servicio_dispositivos_push),
) -> Response:
    servicio.dar_de_baja(datos.destino, usuario.id)
    return Response(status_code=204)


@router.post("/notificaciones/prueba", response_model=PruebaSalida)
def enviar_prueba(
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioDispositivosPush = Depends(servicio_dispositivos_push),
) -> PruebaSalida:
    return PruebaSalida(dispositivos=servicio.enviar_prueba(usuario.id))
