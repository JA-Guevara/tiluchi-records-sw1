import 'package:flutter/material.dart';

import '../compartido/red/errores.dart';
import '../compartido/rutas.dart';
import '../compartido/widgets/estados.dart';
import '../features/archivos/presentacion/archivos_controlador.dart';
import '../features/archivos/presentacion/lista_archivos.dart';
import '../features/asistente/presentacion/burbuja_tiluchi.dart';
import '../features/procesos/presentacion/lista_procesos.dart';
import '../features/proyectos/dominio/proyecto.dart';
import '../features/proyectos/presentacion/dialogos_proyecto.dart';
import 'dependencias.dart';

/// Detalle de un proyecto: compone las features de archivos y procesos.
class PantallaProyecto extends StatefulWidget {
  const PantallaProyecto({
    super.key,
    required this.dependencias,
    required this.proyectoId,
    required this.titulo,
  });

  final Dependencias dependencias;
  final String proyectoId;
  final String titulo;

  @override
  State<PantallaProyecto> createState() => _PantallaProyectoState();
}

class _PantallaProyectoState extends State<PantallaProyecto>
    with SingleTickerProviderStateMixin {
  late String _titulo = widget.titulo;
  Proyecto? _proyecto;
  late final TabController _pestanas = TabController(length: 2, vsync: this);
  late final ArchivosControlador _archivos = ArchivosControlador(
    widget.dependencias.archivos,
    widget.proyectoId,
  )..cargar();
  late final ProcesosProyectoControlador _procesos =
      ProcesosProyectoControlador(
        widget.dependencias.procesos,
        widget.proyectoId,
      )..cargar();

  @override
  void dispose() {
    _pestanas.dispose();
    _archivos.dispose();
    _procesos.dispose();
    super.dispose();
  }

  Future<void> _subir() async {
    await Navigator.pushNamed(
      context,
      Rutas.subirArchivo,
      arguments: ArgsSubirArchivo(widget.proyectoId),
    );
    await _archivos.cargar();
  }

  Future<void> _karaoke() async {
    final audios = [
      for (final a in _archivos.audiosListos)
        OpcionArchivo(a.id, a.nombreArchivo),
    ];
    await Navigator.pushNamed(
      context,
      Rutas.nuevoKaraoke,
      arguments: ArgsNuevoKaraoke(widget.proyectoId, audios),
    );
    await Future.wait([_procesos.cargar(), _archivos.cargar()]);
  }

  Future<void> _abrirHerramienta(String ruta) async {
    await Navigator.pushNamed(
      context,
      ruta,
      arguments: ArgsDelProyecto(widget.proyectoId),
    );
    await Future.wait([_procesos.cargar(), _archivos.cargar()]);
  }

  Future<Proyecto?> _datosProyecto() async {
    try {
      return _proyecto ??= await widget.dependencias.proyectos.obtener(
        widget.proyectoId,
      );
    } on ErrorApi catch (e) {
      if (mounted) mostrarMensaje(context, e.mensaje);
      return null;
    }
  }

  void _actualizado(Proyecto p) {
    setState(() {
      _proyecto = p;
      _titulo = p.titulo;
    });
    widget.dependencias.proyectosControlador.reemplazar(p);
  }

  Future<void> _menu(String accion) async {
    final p = await _datosProyecto();
    if (p == null || !mounted) return;
    final api = widget.dependencias.proyectos;
    switch (accion) {
      case 'editar':
        final editado = await editarProyecto(context, api, p);
        if (editado != null) _actualizado(editado);
      case 'portada':
        final imagenes = [
          for (final a in _archivos.imagenesListas)
            OpcionArchivo(a.id, a.nombreArchivo),
        ];
        final r = await elegirPortada(
          context,
          api,
          p.id,
          imagenes,
          actual: p.portadaActivoId,
        );
        if (r is Proyecto) _actualizado(r);
        if (r == subirPortadaNueva && mounted) {
          await Navigator.pushNamed(
            context,
            Rutas.subirArchivo,
            arguments: ArgsSubirArchivo(p.id, categoriaSugerida: 'portada'),
          );
          await _archivos.cargar();
          if (mounted) await _menu('portada');
        }
      case 'duplicar':
        final copia = await duplicarProyecto(context, api, p);
        if (copia != null && mounted) {
          widget.dependencias.proyectosControlador.agregar(copia);
          await Navigator.pushReplacementNamed(
            context,
            Rutas.proyecto,
            arguments: ArgsProyecto(copia.id, copia.titulo),
          );
        }
    }
  }

  void _acciones() => showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    showDragHandle: true,
    builder: (contexto) => SafeArea(
      child: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              leading: const Icon(Icons.upload_file),
              title: const Text('Subir o grabar archivo'),
              onTap: () {
                Navigator.pop(contexto);
                _subir();
              },
            ),
            ListTile(
              leading: const Icon(Icons.mic_external_on),
              title: const Text('Crear karaoke'),
              onTap: () {
                Navigator.pop(contexto);
                _karaoke();
              },
            ),
            ListTile(
              leading: const Icon(Icons.merge_type),
              title: const Text('Mezclar mi voz con la pista'),
              onTap: () {
                Navigator.pop(contexto);
                _abrirHerramienta(Rutas.mezcla);
              },
            ),
            ListTile(
              leading: const Icon(Icons.face_retouching_natural),
              title: const Text('Reemplazo facial'),
              onTap: () {
                Navigator.pop(contexto);
                _abrirHerramienta(Rutas.reemplazoFacial);
              },
            ),
            ListTile(
              leading: const Icon(Icons.movie_creation_outlined),
              title: const Text('Videoclip con IA'),
              onTap: () {
                Navigator.pop(contexto);
                _abrirHerramienta(Rutas.nuevoVideoclip);
              },
            ),
            ListTile(
              leading: const Icon(Icons.auto_awesome),
              title: const Text('Asistente creativo'),
              onTap: () {
                Navigator.pop(contexto);
                _abrirHerramienta(Rutas.asistente);
              },
            ),
          ],
        ),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        Scaffold(
          appBar: AppBar(
            title: Text(_titulo, overflow: TextOverflow.ellipsis),
            actions: [
              IconButton(
                tooltip: 'Asistente creativo',
                onPressed: () => _abrirHerramienta(Rutas.asistente),
                icon: const Icon(Icons.auto_awesome),
              ),
              PopupMenuButton<String>(
                onSelected: _menu,
                itemBuilder: (_) => const [
                  PopupMenuItem(value: 'editar', child: Text('Editar')),
                  PopupMenuItem(
                    value: 'portada',
                    child: Text('Cambiar portada'),
                  ),
                  PopupMenuItem(value: 'duplicar', child: Text('Duplicar')),
                ],
              ),
            ],
            bottom: TabBar(
              controller: _pestanas,
              tabs: const [
                Tab(icon: Icon(Icons.folder_outlined), text: 'Archivos'),
                Tab(icon: Icon(Icons.auto_awesome_outlined), text: 'Procesos'),
              ],
            ),
          ),
          floatingActionButton: FloatingActionButton.extended(
            onPressed: _acciones,
            icon: const Icon(Icons.add),
            label: const Text('Crear'),
          ),
          body: TabBarView(
            controller: _pestanas,
            children: [
              ListaArchivos(controlador: _archivos),
              ListaProcesos(controlador: _procesos),
            ],
          ),
        ),
        BurbujaTiluchi(
          api: widget.dependencias.asistente,
          pantalla: _pestanas.index == 0 ? 'archivos' : 'procesos',
          proyectoId: widget.proyectoId,
          margenInferior: 84,
        ),
      ],
    );
  }
}
