from fastapi import APIRouter, Depends

from tiluchi.notificaciones.contenedor import servicio_preferencias_avisos
from tiluchi.notificaciones.features.preferencias_avisos.schemas import (
    PreferenciasEntrada,
    PreferenciasSalida,
    TipoAvisoSalida,
)
from tiluchi.notificaciones.features.preferencias_avisos.service import (
    Preferencias,
    ServicioPreferenciasAvisos,
)
from tiluchi.shared.presentation.dependencias import UsuarioAutenticado, obtener_usuario_actual

router = APIRouter(tags=["Notificaciones"])


def _salida(p: Preferencias) -> PreferenciasSalida:
    return PreferenciasSalida(
        push_habilitado=p.push_habilitado,
        tipos_silenciados=sorted(t.value for t in p.tipos_silenciados),
        tipos_disponibles=[
            TipoAvisoSalida(tipo=t, nombre=n) for t, n in ServicioPreferenciasAvisos.tipos_disponibles()
        ],
    )


@router.get("/notificaciones/preferencias", response_model=PreferenciasSalida)
def obtener_preferencias(
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioPreferenciasAvisos = Depends(servicio_preferencias_avisos),
) -> PreferenciasSalida:
    return _salida(servicio.obtener(usuario.id))


@router.put("/notificaciones/preferencias", response_model=PreferenciasSalida)
def actualizar_preferencias(
    datos: PreferenciasEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioPreferenciasAvisos = Depends(servicio_preferencias_avisos),
) -> PreferenciasSalida:
    return _salida(servicio.actualizar(usuario.id, datos.push_habilitado, datos.tipos_silenciados))
