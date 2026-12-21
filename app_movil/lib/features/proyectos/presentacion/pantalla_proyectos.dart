import 'package:flutter/material.dart';

import '../../../compartido/formato.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../../../compartido/widgets/estados.dart';
import '../../../compartido/widgets/imagen_firmada.dart';
import '../../../compartido/widgets/marca.dart';
import '../datos/proyectos_api.dart';
import '../dominio/proyecto.dart';
import 'dialogos_proyecto.dart';
import 'proyectos_controlador.dart';

/// MRF-05: mis proyectos, búsqueda y creación.
class PantallaProyectos extends StatefulWidget {
  const PantallaProyectos({super.key, required this.controlador});

  final ProyectosControlador controlador;

  @override
  State<PantallaProyectos> createState() => _PantallaProyectosState();
}

class _PantallaProyectosState extends State<PantallaProyectos> {
  final _desplazamiento = ScrollController();

  @override
  void initState() {
    super.initState();
    widget.controlador.cargar();
    _desplazamiento.addListener(() {
      if (_desplazamiento.position.extentAfter < 300) {
        widget.controlador.cargarMas();
      }
    });
  }

  @override
  void dispose() {
    _desplazamiento.dispose();
    super.dispose();
  }

  void _abrir(Proyecto p) => Navigator.pushNamed(
    context,
    Rutas.proyecto,
    arguments: ArgsProyecto(p.id, p.titulo),
  );

  Future<void> _crear() async {
    final proyecto = await showModalBottomSheet<Proyecto>(
      context: context,
      isScrollControlled: true,
      builder: (_) => _HojaNuevoProyecto(controlador: widget.controlador),
    );
    if (proyecto != null && mounted) _abrir(proyecto);
  }

  Future<void> _editar(Proyecto p) async {
    final editado = await editarProyecto(context, widget.controlador.api, p);
    if (editado != null) widget.controlador.reemplazar(editado);
  }

  Future<void> _duplicar(Proyecto p) async {
    final copia = await duplicarProyecto(context, widget.controlador.api, p);
    if (copia != null) widget.controlador.agregar(copia);
  }

  Future<void> _eliminar(Proyecto p) async {
    final ok = await confirmar(
      context,
      titulo: 'Eliminar proyecto',
      mensaje:
          'Se eliminará "${p.titulo}" con sus archivos y procesos. '
          'No se puede deshacer.',
      aceptar: 'Eliminar',
      peligroso: true,
    );
    if (!ok || !mounted) return;
    try {
      await widget.controlador.eliminar(p);
      if (mounted) mostrarMensaje(context, 'Proyecto eliminado.');
    } on ErrorApi catch (e) {
      if (mounted) mostrarMensaje(context, e.mensaje);
    }
  }

  @override
  Widget build(BuildContext context) {
    final c = widget.controlador;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Mis proyectos'),
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(64),
          child: Padding(
            padding: const EdgeInsets.fromLTRB(12, 0, 12, 12),
            child: SearchBar(
              hintText: 'Buscar proyectos',
              leading: const Icon(Icons.search),
              onSubmitted: (texto) => c.cargar(busqueda: texto),
            ),
          ),
        ),
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _crear,
        icon: const Icon(Icons.add),
        label: const Text('Nuevo'),
      ),
      body: ListenableBuilder(
        listenable: c,
        builder: (context, _) {
          if (c.cargando && c.proyectos.isEmpty) {
            return const EsqueletoLista(filas: 4);
          }
          if (c.error != null && c.proyectos.isEmpty) {
            return VistaError(mensaje: c.error!, alReintentar: c.cargar);
          }
          if (c.proyectos.isEmpty) {
            return EstadoVacio(
              icono: Icons.library_music_outlined,
              titulo: c.busqueda.isEmpty
                  ? 'Todavía no tienes proyectos'
                  : 'No hay proyectos con "${c.busqueda}"',
              detalle:
                  'Un proyecto agrupa tus archivos, procesos y resultados.',
              accion: FilledButton.icon(
                onPressed: _crear,
                icon: const Icon(Icons.add),
                label: const Text('Crear proyecto'),
              ),
            );
          }
          return RefreshIndicator(
            onRefresh: c.cargar,
            child: ListView.builder(
              controller: _desplazamiento,
              padding: const EdgeInsets.only(bottom: 96, top: 8),
              itemCount: c.proyectos.length + (c.hayMas ? 1 : 0) + 1,
              itemBuilder: (context, indice) {
                if (indice == 0) {
                  final r = c.resumen;
                  final ultimo = c.proyectos.firstOrNull;
                  if ((r == null && ultimo == null && !c.desdeCache) ||
                      c.busqueda.isNotEmpty) {
                    return const SizedBox.shrink();
                  }
                  final sinc = c.ultimaSincronizacion;
                  final horaSinc = sinc == null
                      ? ''
                      : ' (${sinc.hour.toString().padLeft(2, '0')}:${sinc.minute.toString().padLeft(2, '0')})';
                  return Column(
                    children: [
                      if (c.desdeCache)
                        Container(
                          width: double.infinity,
                          margin: const EdgeInsets.fromLTRB(12, 0, 12, 8),
                          padding: const EdgeInsets.symmetric(
                            horizontal: 12,
                            vertical: 8,
                          ),
                          decoration: BoxDecoration(
                            color: Colors.amber.withValues(alpha: 0.16),
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: Row(
                            children: [
                              const Icon(Icons.cloud_off, size: 16),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  'Mostrando datos guardados$horaSinc. Desliza para actualizar.',
                                  style: Theme.of(context).textTheme.bodySmall,
                                ),
                              ),
                            ],
                          ),
                        ),
                      if (r != null) _CabeceraPanel(resumen: r),
                      if (ultimo != null)
                        _TarjetaContinuar(
                          proyecto: ultimo,
                          alAbrir: () => _abrir(ultimo),
                          alIrVideoclip: () => Navigator.pushNamed(
                            context,
                            Rutas.nuevoVideoclip,
                            arguments: ArgsDelProyecto(ultimo.id),
                          ),
                          alIrFacial: () => Navigator.pushNamed(
                            context,
                            Rutas.reemplazoFacial,
                            arguments: ArgsDelProyecto(ultimo.id),
                          ),
                        ),
                    ],
                  );
                }
                final i = indice - 1;
                if (i >= c.proyectos.length) {
                  return const Padding(
                    padding: EdgeInsets.all(16),
                    child: Cargando(),
                  );
                }
                final p = c.proyectos[i];
                return Aparecer(
                  indice: i,
                  child: Card(
                    clipBehavior: Clip.antiAlias,
                    child: ListTile(
                      contentPadding: const EdgeInsets.fromLTRB(12, 8, 4, 8),
                      leading: _Portada(
                        api: c.api,
                        activoId: p.portadaActivoId,
                      ),
                      title: Text(
                        p.titulo,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      subtitle: Text(
                        p.descripcion?.isNotEmpty == true
                            ? p.descripcion!
                            : 'Actualizado ${formatoRelativo(p.actualizadoEn)}',
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                      ),
                      onTap: () => _abrir(p),
                      trailing: PopupMenuButton<String>(
                        onSelected: (accion) => switch (accion) {
                          'editar' => _editar(p),
                          'duplicar' => _duplicar(p),
                          _ => _eliminar(p),
                        },
                        itemBuilder: (_) => const [
                          PopupMenuItem(value: 'editar', child: Text('Editar')),
                          PopupMenuItem(
                            value: 'duplicar',
                            child: Text('Duplicar'),
                          ),
                          PopupMenuItem(
                            value: 'eliminar',
                            child: Text('Eliminar'),
                          ),
                        ],
                      ),
                    ),
                  ),
                );
              },
            ),
          );
        },
      ),
    );
  }
}

class _CabeceraPanel extends StatelessWidget {
  const _CabeceraPanel({required this.resumen});

  final ResumenPanel resumen;

  @override
  Widget build(BuildContext context) {
    final esquema = Theme.of(context).colorScheme;
    final textos = Theme.of(context).textTheme;
    Widget cifra(IconData icono, int valor, String texto) => Expanded(
      child: Column(
        children: [
          Icon(icono, size: 20, color: esquema.primary),
          const SizedBox(height: 4),
          TweenAnimationBuilder<double>(
            tween: Tween(begin: 0, end: valor.toDouble()),
            duration: const Duration(milliseconds: 700),
            curve: Curves.easeOutCubic,
            builder: (context, v, _) => Text(
              '${v.round()}',
              style: textos.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
          ),
          Text(
            texto,
            style: textos.labelSmall?.copyWith(color: esquema.onSurfaceVariant),
            textAlign: TextAlign.center,
          ),
        ],
      ),
    );
    return TarjetaDestacada(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Tu estudio', style: textos.titleMedium),
            Text(
              resumen.procesosActivos > 0
                  ? 'Hay ${resumen.procesosActivos} proceso(s) trabajando ahora.'
                  : 'Todo al día. Crea algo nuevo.',
              style: textos.bodySmall?.copyWith(
                color: esquema.onSurfaceVariant,
              ),
            ),
            const SizedBox(height: 14),
            Row(
              children: [
                cifra(
                  Icons.album_outlined,
                  resumen.totalProyectos,
                  'Proyectos',
                ),
                cifra(Icons.folder_outlined, resumen.totalActivos, 'Archivos'),
                cifra(Icons.autorenew, resumen.procesosActivos, 'En curso'),
                cifra(
                  Icons.check_circle_outline,
                  resumen.procesosCompletados,
                  'Terminados',
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

/// PAN-01 / PAN-02 móvil: acceso rápido al proyecto más reciente.
class _TarjetaContinuar extends StatelessWidget {
  const _TarjetaContinuar({
    required this.proyecto,
    required this.alAbrir,
    required this.alIrVideoclip,
    required this.alIrFacial,
  });

  final Proyecto proyecto;
  final VoidCallback alAbrir;
  final VoidCallback alIrVideoclip;
  final VoidCallback alIrFacial;

  @override
  Widget build(BuildContext context) {
    final tema = Theme.of(context);
    return Card(
      margin: const EdgeInsets.fromLTRB(12, 8, 12, 4),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Chip(
                  visualDensity: VisualDensity.compact,
                  label: const Text('Continuar donde lo dejé'),
                  backgroundColor: tema.colorScheme.primary.withValues(
                    alpha: 0.16,
                  ),
                ),
                const Spacer(),
                TextButton(onPressed: alAbrir, child: const Text('Abrir')),
              ],
            ),
            Text(
              proyecto.titulo,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: tema.textTheme.titleMedium,
            ),
            const SizedBox(height: 10),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                ActionChip(
                  avatar: const Icon(Icons.folder_open, size: 16),
                  label: const Text('Archivos'),
                  onPressed: alAbrir,
                ),
                ActionChip(
                  avatar: const Icon(Icons.movie_creation_outlined, size: 16),
                  label: const Text('Videoclip'),
                  onPressed: alIrVideoclip,
                ),
                ActionChip(
                  avatar: const Icon(Icons.face_retouching_natural, size: 16),
                  label: const Text('Reemplazo facial'),
                  onPressed: alIrFacial,
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _Portada extends StatelessWidget {
  const _Portada({required this.api, required this.activoId});

  final ProyectosApi api;
  final String? activoId;

  @override
  Widget build(BuildContext context) {
    final id = activoId;
    final esquema = Theme.of(context).colorScheme;
    return ClipRRect(
      borderRadius: BorderRadius.circular(12),
      child: id == null
          ? Container(
              width: 52,
              height: 52,
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  colors: [esquema.primary, esquema.primaryContainer],
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                ),
              ),
              child: Icon(Icons.graphic_eq, color: esquema.onPrimary),
            )
          : ImagenFirmada(
              key: ValueKey(id),
              obtenerUrl: () => api.urlVista(id),
              alto: 52,
              ancho: 52,
            ),
    );
  }
}

class _HojaNuevoProyecto extends StatefulWidget {
  const _HojaNuevoProyecto({required this.controlador});

  final ProyectosControlador controlador;

  @override
  State<_HojaNuevoProyecto> createState() => _HojaNuevoProyectoState();
}

class _HojaNuevoProyectoState extends State<_HojaNuevoProyecto> {
  final _formulario = GlobalKey<FormState>();
  final _titulo = TextEditingController();
  final _descripcion = TextEditingController();
  bool _ocupado = false;
  String? _error;

  @override
  void dispose() {
    _titulo.dispose();
    _descripcion.dispose();
    super.dispose();
  }

  Future<void> _guardar() async {
    if (!_formulario.currentState!.validate()) return;
    setState(() {
      _ocupado = true;
      _error = null;
    });
    try {
      final p = await widget.controlador.crear(_titulo.text, _descripcion.text);
      if (mounted) Navigator.pop(context, p);
    } on ErrorApi catch (e) {
      setState(() => _error = e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.only(
        left: 24,
        right: 24,
        top: 24,
        bottom: MediaQuery.viewInsetsOf(context).bottom + 24,
      ),
      child: Form(
        key: _formulario,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Nuevo proyecto',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: 16),
            TextFormField(
              controller: _titulo,
              autofocus: true,
              textCapitalization: TextCapitalization.sentences,
              decoration: const InputDecoration(labelText: 'Nombre'),
              validator: validarTituloProyecto,
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _descripcion,
              maxLines: 3,
              decoration: const InputDecoration(
                labelText: 'Descripción (opcional)',
              ),
            ),
            if (_error != null) ...[
              const SizedBox(height: 12),
              Text(
                _error!,
                style: TextStyle(color: Theme.of(context).colorScheme.error),
              ),
            ],
            const SizedBox(height: 16),
            FilledButton(
              onPressed: _ocupado ? null : _guardar,
              child: const Text('Crear'),
            ),
          ],
        ),
      ),
    );
  }
}
