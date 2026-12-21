import 'package:flutter/material.dart';
import 'package:share_plus/share_plus.dart';

import '../../../compartido/formato.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../../../compartido/widgets/estados.dart';
import '../dominio/activo.dart';
import 'archivos_controlador.dart';

/// MRF-07 y MRF-08: archivos del proyecto, reproducir, compartir y eliminar.
class ListaArchivos extends StatelessWidget {
  const ListaArchivos({super.key, required this.controlador});

  final ArchivosControlador controlador;

  @override
  Widget build(BuildContext context) {
    final c = controlador;
    return ListenableBuilder(
      listenable: c,
      builder: (context, _) {
        if (c.cargando && c.activos.isEmpty) return const Cargando();
        if (c.error != null && c.activos.isEmpty) {
          return VistaError(mensaje: c.error!, alReintentar: c.cargar);
        }
        if (c.activos.isEmpty) {
          return const EstadoVacio(
            icono: Icons.folder_open,
            titulo: 'Sin archivos todavía',
            detalle: 'Sube un audio o un video con el botón de abajo.',
          );
        }
        return RefreshIndicator(
          onRefresh: c.cargar,
          child: ListView(
            padding: const EdgeInsets.only(bottom: 96),
            children: [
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
