import 'package:flutter/material.dart';

import '../compartido/rutas.dart';
import '../features/acceso/presentacion/pantalla_servidor.dart';
import '../features/archivos/presentacion/pantalla_reproductor.dart';
import '../features/archivos/presentacion/pantalla_subir.dart';
import '../features/asistente/presentacion/pantalla_asistente.dart';
import '../features/karaoke/presentacion/pantalla_mezcla.dart';
import '../features/karaoke/presentacion/pantalla_nuevo_karaoke.dart';
import '../features/karaoke/presentacion/pantalla_revision_letra.dart';
import '../features/notificaciones/presentacion/pantalla_avisos.dart';
import '../features/procesos/presentacion/pantalla_proceso.dart';
import '../features/reemplazo_facial/presentacion/pantalla_reemplazo_facial.dart';
import '../features/videoclip/presentacion/pantalla_nuevo_videoclip.dart';
import '../features/videoclip/presentacion/pantalla_revision_videoclip.dart';
import 'dependencias.dart';
import 'pantalla_proyecto.dart';

/// Resuelve las rutas con nombre de [Rutas] hacia las pantallas de cada feature.
Route<Object?>? generarRuta(RouteSettings ajustes, Dependencias d) {
  final args = ajustes.arguments;
  Widget? pantalla = switch (ajustes.name) {
    Rutas.servidor => PantallaServidor(sesion: d.sesion, api: d.acceso),
    Rutas.avisos => PantallaAvisos(controlador: d.notificacionesControlador),
    Rutas.proyecto when args is ArgsProyecto => PantallaProyecto(
      dependencias: d,
      proyectoId: args.proyectoId,
      titulo: args.titulo,
    ),
    Rutas.proceso when args is ArgsProceso => PantallaProceso(
      api: d.procesos,
      procesoId: args.procesoId,
    ),
    Rutas.revisionLetra when args is ArgsRevisionLetra => PantallaRevisionLetra(
      api: d.karaoke,
      proyectoId: args.proyectoId,
      procesoId: args.procesoId,
    ),
    Rutas.nuevoKaraoke when args is ArgsNuevoKaraoke => PantallaNuevoKaraoke(
      api: d.karaoke,
      proyectoId: args.proyectoId,
      audios: args.audios,
    ),
    Rutas.reproductor when args is ArgsReproductor => PantallaReproductor(
      api: d.archivos,
      activoId: args.activoId,
      nombre: args.nombre,
      tipoMime: args.tipoMime,
    ),
    Rutas.subirArchivo when args is ArgsSubirArchivo => PantallaSubir(
      api: d.archivos,
      proyectoId: args.proyectoId,
      categoriaSugerida: args.categoriaSugerida,
    ),
    Rutas.reemplazoFacial when args is ArgsDelProyecto =>
      PantallaReemplazoFacial(
        api: d.reemplazoFacial,
        proyectoId: args.proyectoId,
      ),
    Rutas.nuevoVideoclip when args is ArgsDelProyecto => PantallaNuevoVideoclip(
      api: d.videoclip,
      proyectoId: args.proyectoId,
    ),
    Rutas.revisionVideoclip when args is ArgsRevisionVideoclip =>
      PantallaRevisionVideoclip(
        api: d.videoclip,
        proyectoId: args.proyectoId,
        procesoId: args.procesoId,
      ),
    Rutas.asistente when args is ArgsDelProyecto => PantallaAsistente(
      api: d.asistente,
      proyectoId: args.proyectoId,
    ),
    Rutas.mezcla when args is ArgsDelProyecto => PantallaMezcla(
      api: d.karaoke,
      proyectoId: args.proyectoId,
    ),
    _ => null,
  };
  if (pantalla == null) return null;
  return MaterialPageRoute<Object?>(
    builder: (_) => pantalla,
    settings: ajustes,
  );
}
