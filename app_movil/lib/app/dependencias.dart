import 'package:http/http.dart' as http;

import '../compartido/red/cliente_api.dart';
import '../compartido/sesion/almacen_seguro.dart';
import '../compartido/sesion/sesion.dart';
import '../features/acceso/datos/acceso_api.dart';
import '../features/acceso/presentacion/acceso_controlador.dart';
import '../features/archivos/datos/archivos_api.dart';
import '../features/asistente/datos/asistente_api.dart';
import '../features/karaoke/datos/karaoke_api.dart';
import '../features/notificaciones/datos/avisos_locales.dart';
import '../features/notificaciones/datos/notificaciones_api.dart';
import '../features/notificaciones/datos/push_fcm.dart';
import '../features/notificaciones/presentacion/notificaciones_controlador.dart';
import '../features/perfil/datos/perfil_api.dart';
import '../features/procesos/datos/procesos_api.dart';
import '../features/proyectos/datos/proyectos_api.dart';
import '../features/proyectos/presentacion/proyectos_controlador.dart';
import '../features/reemplazo_facial/datos/reemplazo_facial_api.dart';
import '../features/videoclip/datos/videoclip_api.dart';

/// Raíz de composición: el único lugar que conoce todas las features.
class Dependencias {
  Dependencias._(this.sesion, this.cliente, this.avisosLocales, this.pushFcm)
    : acceso = AccesoApi(cliente),
      proyectos = ProyectosApi(cliente),
      archivos = ArchivosApi(cliente),
      procesos = ProcesosApi(cliente),
      karaoke = KaraokeApi(cliente),
      notificaciones = NotificacionesApi(cliente),
      perfil = PerfilApi(cliente),
      reemplazoFacial = ReemplazoFacialApi(cliente),
      videoclip = VideoclipApi(cliente),
      asistente = AsistenteApi(cliente) {
    accesoControlador = AccesoControlador(acceso, sesion);
    proyectosControlador = ProyectosControlador(proyectos);
    notificacionesControlador = NotificacionesControlador(
      notificaciones,
      avisosLocales,
      push: pushFcm,
    );
  }

  factory Dependencias.crear({
    AlmacenSeguro? almacen,
    AvisosLocales? avisos,
    ServicioPushFcm? push,
    http.Client? transporte,
  }) {
    final sesion = Sesion(almacen ?? AlmacenSeguroDispositivo());
    return Dependencias._(
      sesion,
      ClienteApi(sesion, cliente: transporte),
      avisos ?? AvisosLocales(),
      push ?? ServicioPushFirebase(),
    );
  }

  final Sesion sesion;
  final ClienteApi cliente;
  final AvisosLocales avisosLocales;
  final ServicioPushFcm pushFcm;

  final AccesoApi acceso;
  final ProyectosApi proyectos;
  final ArchivosApi archivos;
  final ProcesosApi procesos;
  final KaraokeApi karaoke;
  final NotificacionesApi notificaciones;
  final PerfilApi perfil;
  final ReemplazoFacialApi reemplazoFacial;
  final VideoclipApi videoclip;
  final AsistenteApi asistente;

  late final AccesoControlador accesoControlador;
  late final ProyectosControlador proyectosControlador;
  late final NotificacionesControlador notificacionesControlador;

  Future<void> cerrarSesion() async {
    await notificacionesControlador.darDeBajaPush();
    notificacionesControlador.reiniciar();
    await accesoControlador.cerrarSesion();
  }
}
