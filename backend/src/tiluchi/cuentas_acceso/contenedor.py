"""Contenedor local (fábrica) del módulo cuentas_acceso."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from tiluchi.cuentas_acceso.domain.puertos import (
    EnviadorCorreoPort,
    LimpiadorDatosUsuarioPort,
    RepositorioResetPort,
    RepositorioSesionesPort,
    RepositorioUsuariosPort,
)
from tiluchi.cuentas_acceso.features.cerrar_sesion.service import ServicioCerrarSesion
from tiluchi.cuentas_acceso.features.eliminar_cuenta.service import ServicioEliminarCuenta
from tiluchi.cuentas_acceso.features.gestionar_perfil.service import ServicioGestionarPerfil
from tiluchi.cuentas_acceso.features.iniciar_sesion.service import ServicioIniciarSesion
from tiluchi.cuentas_acceso.features.recuperar_password.service import ServicioRecuperarPassword
from tiluchi.cuentas_acceso.features.registrar_usuario.service import ServicioRegistrarUsuario
from tiluchi.cuentas_acceso.features.renovar_sesion.service import ServicioRenovarSesion
from tiluchi.cuentas_acceso.infrastructure.correo_consola import EnviadorCorreoConsola
from tiluchi.cuentas_acceso.infrastructure.repositorios import (
    RepositorioResetSql,
    RepositorioSesionesSql,
    RepositorioUsuariosSql,
)
from tiluchi.shared.domain.puertos import (
    BusEventosPort,
    HasherContrasenaPort,
    LimitadorIntentosPort,
    ProveedorTokenPort,
    RelojPort,
)


@dataclass
class EstadoCuentasAcceso:
    usuarios: RepositorioUsuariosPort
    sesiones: RepositorioSesionesPort
    resets: RepositorioResetPort
    correo: EnviadorCorreoPort
    hasher: HasherContrasenaPort
    tokens: ProveedorTokenPort
    reloj: RelojPort
    limitador: LimitadorIntentosPort
    bus: BusEventosPort
    cookie_segura: bool = False
    dias_refresh: int = 14
    limpiador: LimpiadorDatosUsuarioPort | None = None


_estado: EstadoCuentasAcceso | None = None


def configurar(
    *,
    fabrica_sesiones: sessionmaker[Session],
    hasher: HasherContrasenaPort,
    tokens: ProveedorTokenPort,
    reloj: RelojPort,
    limitador: LimitadorIntentosPort,
    bus: BusEventosPort,
    entorno: str = "development",
    cookie_segura: bool = False,
    dias_refresh: int = 14,
    correo: EnviadorCorreoPort | None = None,
    limpiador: LimpiadorDatosUsuarioPort | None = None,
) -> EstadoCuentasAcceso:
    global _estado
    _estado = EstadoCuentasAcceso(
        usuarios=RepositorioUsuariosSql(fabrica_sesiones),
        sesiones=RepositorioSesionesSql(fabrica_sesiones),
        resets=RepositorioResetSql(fabrica_sesiones),
        correo=correo or EnviadorCorreoConsola(entorno=entorno),
        hasher=hasher,
        tokens=tokens,
        reloj=reloj,
        limitador=limitador,
        bus=bus,
        cookie_segura=cookie_segura,
        dias_refresh=dias_refresh,
        limpiador=limpiador,
    )
    return _estado


def establecer_limpiador(limpiador: LimpiadorDatosUsuarioPort) -> None:
    estado = obtener_estado()
    estado.limpiador = limpiador


def obtener_estado() -> EstadoCuentasAcceso:
    if _estado is None:
        raise RuntimeError("El módulo cuentas_acceso no ha sido configurado.")
    return _estado


def cookie_segura() -> bool:
    return obtener_estado().cookie_segura


def dias_refresh() -> int:
    return obtener_estado().dias_refresh


def servicio_registrar_usuario() -> ServicioRegistrarUsuario:
    e = obtener_estado()
    return ServicioRegistrarUsuario(
        usuarios=e.usuarios,
        sesiones=e.sesiones,
        hasher=e.hasher,
        tokens=e.tokens,
        reloj=e.reloj,
        bus=e.bus,
        dias_refresh=e.dias_refresh,
    )


def servicio_iniciar_sesion() -> ServicioIniciarSesion:
    e = obtener_estado()
    return ServicioIniciarSesion(
        usuarios=e.usuarios,
        sesiones=e.sesiones,
        hasher=e.hasher,
        tokens=e.tokens,
        reloj=e.reloj,
        limitador=e.limitador,
        bus=e.bus,
        dias_refresh=e.dias_refresh,
    )


def servicio_renovar_sesion() -> ServicioRenovarSesion:
    e = obtener_estado()
    return ServicioRenovarSesion(
        usuarios=e.usuarios,
        sesiones=e.sesiones,
        tokens=e.tokens,
        reloj=e.reloj,
        dias_refresh=e.dias_refresh,
    )


def servicio_cerrar_sesion() -> ServicioCerrarSesion:
    e = obtener_estado()
    return ServicioCerrarSesion(
        sesiones=e.sesiones,
        tokens=e.tokens,
        reloj=e.reloj,
    )


def servicio_recuperar_password() -> ServicioRecuperarPassword:
    e = obtener_estado()
    return ServicioRecuperarPassword(
        usuarios=e.usuarios,
        sesiones=e.sesiones,
        resets=e.resets,
        correo=e.correo,
        hasher=e.hasher,
        tokens=e.tokens,
        reloj=e.reloj,
        limitador=e.limitador,
        bus=e.bus,
    )


def servicio_gestionar_perfil() -> ServicioGestionarPerfil:
    e = obtener_estado()
    return ServicioGestionarPerfil(
        usuarios=e.usuarios,
        sesiones=e.sesiones,
        hasher=e.hasher,
        reloj=e.reloj,
        bus=e.bus,
    )


def servicio_eliminar_cuenta() -> ServicioEliminarCuenta:
    e = obtener_estado()
    return ServicioEliminarCuenta(
        usuarios=e.usuarios,
        sesiones=e.sesiones,
        hasher=e.hasher,
        reloj=e.reloj,
        bus=e.bus,
        limpiador=e.limpiador,
    )
