import 'package:flutter/material.dart';
import 'package:share_plus/share_plus.dart';

import '../../../compartido/formato.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../../../compartido/widgets/estados.dart';
import '../dominio/activo.dart';
import 'archivos_controlador.dart';

/// MRF-07 y MRF-08: archivos del proyecto, importar por enlace, muestra, reproducir y compartir.
class ListaArchivos extends StatelessWidget {
  const ListaArchivos({super.key, required this.controlador});

  final ArchivosControlador controlador;

  Future<void> _abrirImportarEnlace(BuildContext context) async {
    final importado = await showModalBottomSheet<Activo>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _HojaImportarEnlace(controlador: controlador),
    );
    if (importado != null && context.mounted) {
      mostrarMensaje(context, 'Importado: ${importado.nombreArchivo}');
    }
  }

  Future<void> _cargarMuestra(BuildContext context) async {
    try {
      final demo = await controlador.cargarMuestra();
      if (context.mounted) {
        mostrarMensaje(context, 'Muestra lista: ${demo.nombreArchivo}');
      }
    } on ErrorApi catch (e) {
      if (context.mounted) mostrarMensaje(context, e.mensaje);
    }
  }

  @override
  Widget build(BuildContext context) {
    final c = controlador;
    return ListenableBuilder(
      listenable: c,
      builder: (context, _) {
        if (c.cargando && c.activos.isEmpty) {
          return const EsqueletoLista(filas: 4);
        }
        if (c.error != null && c.activos.isEmpty) {
          return VistaError(mensaje: c.error!, alReintentar: c.cargar);
        }
        if (c.activos.isEmpty) {
          return EstadoVacio(
            icono: Icons.folder_open,
            titulo: 'Sin archivos todavía',
            detalle:
                'Sube desde tu celular, pega un enlace de audio/vídeo o carga una pista de muestra.',
            accion: Wrap(
              alignment: WrapAlignment.center,
              spacing: 8,
              runSpacing: 8,
              children: [
                FilledButton.icon(
                  onPressed: () => _abrirImportarEnlace(context),
                  icon: const Icon(Icons.link),
                  label: const Text('Importar enlace'),
                ),
                OutlinedButton.icon(
                  onPressed: () => _cargarMuestra(context),
                  icon: const Icon(Icons.music_note),
                  label: const Text('Cargar muestra'),
                ),
              ],
            ),
          );
        }
        return RefreshIndicator(
          onRefresh: c.cargar,
          child: ListView(
            padding: const EdgeInsets.only(bottom: 96),
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
                child: Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    ActionChip(
                      avatar: const Icon(Icons.link, size: 16),
                      label: const Text('Importar enlace'),
                      onPressed: () => _abrirImportarEnlace(context),
                    ),
                    ActionChip(
                      avatar: const Icon(Icons.music_note, size: 16),
                      label: const Text('Cargar muestra'),
                      onPressed: () => _cargarMuestra(context),
                    ),
                  ],
                ),
              ),
              if (c.resultados.isNotEmpty) ...[
                const _Titulo('Resultados'),
                for (final a in c.resultados) _FilaActivo(a, c),
              ],
              if (c.subidos.isNotEmpty) ...[
                const _Titulo('Subidos'),
                for (final a in c.subidos) _FilaActivo(a, c),
              ],
            ],
          ),
        );
      },
    );
  }
}

class _HojaImportarEnlace extends StatefulWidget {
  const _HojaImportarEnlace({required this.controlador});

  final ArchivosControlador controlador;

  @override
  State<_HojaImportarEnlace> createState() => _HojaImportarEnlaceState();
}

class _HojaImportarEnlaceState extends State<_HojaImportarEnlace> {
  final _url = TextEditingController();
  final _nombre = TextEditingController();
  String _modo = 'audio';
  bool _cargando = false;
  String? _error;

  @override
  void dispose() {
    _url.dispose();
    _nombre.dispose();
    super.dispose();
  }

  Future<void> _importar() async {
    final textoUrl = _url.text.trim();
    if (textoUrl.isEmpty) {
      setState(() => _error = 'Pega un enlace HTTP o HTTPS válido.');
      return;
    }
    setState(() {
      _cargando = true;
      _error = null;
    });
    try {
      final activo = await widget.controlador.importarEnlace(
        url: textoUrl,
        modo: _modo,
        nombre: _nombre.text,
      );
      if (mounted) Navigator.pop(context, activo);
    } on ErrorApi catch (e) {
      if (mounted) setState(() => _error = e.mensaje);
    } finally {
      if (mounted) setState(() => _cargando = false);
    }
  }

  @override
  Widget build(BuildContext context) => Padding(
    padding: EdgeInsets.fromLTRB(
      20,
      4,
      20,
      20 + MediaQuery.viewInsetsOf(context).bottom,
    ),
    child: Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          'Importar desde enlace',
          style: Theme.of(context).textTheme.titleMedium,
        ),
        const SizedBox(height: 6),
        Text(
          'Pega un enlace directo (.mp3/.mp4) o de SoundCloud, Vimeo, Archive.org o YouTube.',
          style: Theme.of(context).textTheme.bodySmall,
        ),
        const SizedBox(height: 12),
        TextField(
          controller: _url,
          keyboardType: TextInputType.url,
          decoration: const InputDecoration(
            labelText: 'Enlace (URL)',
            hintText: 'https://...',
          ),
        ),
        const SizedBox(height: 12),
        SegmentedButton<String>(
          segments: const [
            ButtonSegment(value: 'audio', label: Text('Solo audio')),
            ButtonSegment(value: 'video', label: Text('Vídeo completo')),
          ],
          selected: {_modo},
          onSelectionChanged: (s) => setState(() => _modo = s.first),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: _nombre,
          decoration: const InputDecoration(
            labelText: 'Nombre personalizado (opcional)',
          ),
        ),
        if (_error != null) ...[
          const SizedBox(height: 8),
          Text(
            _error!,
            style: TextStyle(
              color: Theme.of(context).colorScheme.error,
              fontSize: 12,
            ),
          ),
        ],
        const SizedBox(height: 16),
        FilledButton.icon(
          onPressed: _cargando ? null : _importar,
          icon: _cargando
              ? const SizedBox(
                  width: 16,
                  height: 16,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : const Icon(Icons.download),
          label: Text(_cargando ? 'Importando…' : 'Importar enlace'),
        ),
      ],
    ),
  );
}

class _Titulo extends StatelessWidget {
  const _Titulo(this.texto);
  final String texto;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.fromLTRB(16, 16, 16, 4),
    child: Text(texto, style: Theme.of(context).textTheme.titleSmall),
  );
}

class _FilaActivo extends StatelessWidget {
  const _FilaActivo(this.activo, this.controlador);

  final Activo activo;
  final ArchivosControlador controlador;

  IconData get _icono {
    if (activo.esVideo) return Icons.movie_outlined;
    if (activo.esAudio) return Icons.graphic_eq;
    if (activo.esImagen) return Icons.image_outlined;
    return Icons.insert_drive_file_outlined;
  }

  Future<void> _compartir(BuildContext context) async {
    mostrarMensaje(context, 'Preparando el archivo…');
    try {
      final archivo = await controlador.api.descargarArchivo(activo.id);
      await SharePlus.instance.share(
        ShareParams(
          files: [XFile(archivo.path)],
          subject: activo.nombreArchivo,
        ),
      );
    } on ErrorApi catch (e) {
      if (context.mounted) mostrarMensaje(context, e.mensaje);
    }
  }

  Future<void> _recortar(BuildContext context) async {
    final ok = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _HojaRecorte(activo: activo, controlador: controlador),
    );
    if (ok == true && context.mounted) {
      mostrarMensaje(context, 'Recorte creado.');
      await controlador.cargar();
    }
  }

  Future<void> _eliminar(BuildContext context) async {
    final ok = await confirmar(
      context,
      titulo: 'Eliminar archivo',
      mensaje: 'Se eliminará "${activo.nombreArchivo}". No se puede deshacer.',
      aceptar: 'Eliminar',
      peligroso: true,
    );
    if (!ok) return;
    try {
      await controlador.eliminar(activo);
    } on ErrorApi catch (e) {
      if (context.mounted) mostrarMensaje(context, e.mensaje);
    }
  }

  @override
  Widget build(BuildContext context) {
    final detalles = [
      activo.tipoLegible,
      if (activo.duracionSegundos != null)
        formatoDuracion(activo.duracionSegundos),
      formatoTamano(activo.tamanoBytes),
      if (!activo.listo) activo.estado == 'FAILED' ? 'falló' : 'subiendo',
    ].join(' · ');
    return ListTile(
      leading: Icon(_icono),
      title: Text(activo.nombreArchivo, overflow: TextOverflow.ellipsis),
      subtitle: Text(detalles),
      onTap: activo.reproducible
          ? () => Navigator.pushNamed(
              context,
              Rutas.reproductor,
              arguments: ArgsReproductor(
                activo.id,
                activo.nombreArchivo,
                activo.tipoMime,
              ),
            )
          : null,
      trailing: PopupMenuButton<String>(
        onSelected: (opcion) => switch (opcion) {
          'compartir' => _compartir(context),
          'recortar' => _recortar(context),
          _ => _eliminar(context),
        },
        itemBuilder: (_) => [
          if (activo.listo)
            const PopupMenuItem(
              value: 'compartir',
              child: Text('Descargar o compartir'),
            ),
          if (activo.reproducible && activo.duracionSegundos != null)
            const PopupMenuItem(value: 'recortar', child: Text('Recortar')),
          const PopupMenuItem(value: 'eliminar', child: Text('Eliminar')),
        ],
      ),
    );
  }
}

class _HojaRecorte extends StatefulWidget {
  const _HojaRecorte({required this.activo, required this.controlador});

  final Activo activo;
  final ArchivosControlador controlador;

  @override
  State<_HojaRecorte> createState() => _HojaRecorteState();
}

class _HojaRecorteState extends State<_HojaRecorte> {
  late final double _duracion = widget.activo.duracionSegundos!;
  late RangeValues _rango = RangeValues(0, _duracion);
  late final _nombre = TextEditingController(
    text: 'recorte_${widget.activo.nombreArchivo}',
  );
  bool _ocupado = false;

  @override
  void dispose() {
    _nombre.dispose();
    super.dispose();
  }

  Future<void> _guardar() async {
    final motivo = validarRecorte(_rango.start, _rango.end, _duracion);
    if (motivo != null) {
      mostrarMensaje(context, motivo);
      return;
    }
    setState(() => _ocupado = true);
    try {
      await widget.controlador.api.recortar(
        widget.activo.id,
        inicio: _rango.start,
        fin: _rango.end,
        nombre: _nombre.text,
      );
      if (mounted) Navigator.pop(context, true);
    } on ErrorApi catch (e) {
      if (mounted) mostrarMensaje(context, e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.fromLTRB(
        16,
        0,
        16,
        16 + MediaQuery.viewInsetsOf(context).bottom,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text('Recortar', style: Theme.of(context).textTheme.titleLarge),
          Text(widget.activo.nombreArchivo, overflow: TextOverflow.ellipsis),
          const SizedBox(height: 12),
          RangeSlider(
            values: _rango,
            max: _duracion,
            divisions: _duracion.ceil().clamp(1, 2000),
            labels: RangeLabels(
              formatoDuracion(_rango.start),
              formatoDuracion(_rango.end),
            ),
            onChanged: _ocupado ? null : (v) => setState(() => _rango = v),
          ),
          Text(
            '${formatoDuracion(_rango.start)} – ${formatoDuracion(_rango.end)} '
            '(${formatoDuracion(_rango.end - _rango.start)})',
            textAlign: TextAlign.center,
          ),
          TextField(
            controller: _nombre,
            maxLength: 160,
            enabled: !_ocupado,
            decoration: const InputDecoration(
              labelText: 'Nombre del nuevo archivo',
            ),
          ),
          const SizedBox(height: 8),
          FilledButton.icon(
            onPressed: _ocupado ? null : _guardar,
            icon: const Icon(Icons.content_cut),
            label: const Text('Crear recorte'),
          ),
        ],
      ),
    );
  }
}
