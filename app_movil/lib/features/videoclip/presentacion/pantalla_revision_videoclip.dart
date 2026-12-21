import 'package:flutter/material.dart';

import '../../../compartido/formato.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../../../compartido/widgets/estados.dart';
import '../../../compartido/widgets/imagen_firmada.dart';
import '../datos/videoclip_api.dart';
import '../dominio/escena.dart';
import 'editor_escena.dart';

/// RF-50 a RF-53: revisión del guion y de las imágenes del videoclip.
class PantallaRevisionVideoclip extends StatefulWidget {
  const PantallaRevisionVideoclip({
    super.key,
    required this.api,
    required this.proyectoId,
    required this.procesoId,
  });

  final VideoclipApi api;
  final String proyectoId;
  final String procesoId;

  @override
  State<PantallaRevisionVideoclip> createState() =>
      _PantallaRevisionVideoclipState();
}

class _PantallaRevisionVideoclipState extends State<PantallaRevisionVideoclip> {
  DetalleVideoclip? _detalle;
  List<Escena> _escenas = const [];
  bool _cambios = false;
  bool _cargando = true;
  bool _ocupado = false;
  int? _regenerando;
  String? _error;

  @override
  void initState() {
    super.initState();
    _cargar();
  }

  EtapaRevision get _etapa => etapaRevision(_detalle!.intermedio, _escenas);

  Future<void> _cargar() async {
    setState(() {
      _cargando = true;
      _error = null;
    });
    try {
      final d = await widget.api.detalle(widget.procesoId);
      _detalle = d;
      _escenas = List.of(d.escenas);
      _cambios = false;
    } on ErrorApi catch (e) {
      _error = e.mensaje;
    } finally {
      if (mounted) setState(() => _cargando = false);
    }
  }

  Future<void> _irAlProceso() => Navigator.pushReplacementNamed(
    context,
    Rutas.proceso,
    arguments: ArgsProceso(widget.procesoId),
  );

  Future<void> _guardarGuion({required bool aprobar}) async {
    final motivo = validarEscenas(_escenas);
    if (motivo != null) {
      mostrarMensaje(context, motivo);
      return;
    }
    setState(() => _ocupado = true);
    try {
      final mensaje = await widget.api.revisarGuion(
        widget.proyectoId,
        widget.procesoId,
        _escenas,
        aprobar: aprobar,
      );
      if (!mounted) return;
      mostrarMensaje(context, mensaje);
      if (aprobar) {
        await _irAlProceso();
      } else {
        setState(() => _cambios = false);
      }
    } on ErrorApi catch (e) {
      if (mounted) mostrarMensaje(context, e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  Future<void> _aprobarImagenes() async {
    setState(() => _ocupado = true);
    try {
      final mensaje = await widget.api.aprobarImagenes(widget.procesoId);
      if (!mounted) return;
      mostrarMensaje(context, mensaje);
      await _irAlProceso();
    } on ErrorApi catch (e) {
      if (mounted) mostrarMensaje(context, e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  Future<void> _editar(int indice) async {
    final editada = await showModalBottomSheet<Escena>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) =>
          EditorEscena(escena: _escenas[indice], numero: indice + 1),
    );
    if (editada == null) return;
    setState(() {
      _escenas = List.of(_escenas)..[indice] = editada;
      _cambios = true;
    });
  }

  Future<void> _regenerar(int indice) async {
    final e = _escenas[indice];
    final prompt = TextEditingController(text: e.promptVisual);
    final semilla = TextEditingController(text: e.semilla?.toString() ?? '');
    final ok = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text('Regenerar escena ${indice + 1}'),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: prompt,
                minLines: 2,
                maxLines: 6,
                decoration: const InputDecoration(
                  labelText: 'Descripción de la imagen',
                ),
              ),
              TextField(
                controller: semilla,
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(
                  labelText: 'Semilla (opcional)',
                  helperText: 'Vacío para una variación nueva.',
                ),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Regenerar'),
          ),
        ],
      ),
    );
    final textoPrompt = prompt.text.trim();
    final valorSemilla = int.tryParse(semilla.text.trim());
    prompt.dispose();
    semilla.dispose();
    if (ok != true) return;
    setState(() => _regenerando = indice);
    try {
      final mensaje = await widget.api.regenerarEscena(
        widget.proyectoId,
        widget.procesoId,
        indice,
        prompt: textoPrompt.isEmpty || textoPrompt == e.promptVisual
            ? null
            : textoPrompt,
        semilla: valorSemilla,
      );
      if (!mounted) return;
      mostrarMensaje(context, mensaje);
      await _cargar();
    } on ErrorApi catch (err) {
      if (mounted) mostrarMensaje(context, err.mensaje);
    } finally {
      if (mounted) setState(() => _regenerando = null);
    }
  }

  Future<bool> _puedeSalir() async {
    if (!_cambios) return true;
    return confirmar(
      context,
      titulo: 'Cambios sin guardar',
      mensaje: 'Si sales ahora perderás los cambios del guion.',
      aceptar: 'Salir',
      peligroso: true,
    );
  }

  @override
  Widget build(BuildContext context) {
    return PopScope(
      canPop: !_cambios,
      onPopInvokedWithResult: (salio, _) async {
        if (salio) return;
        final navegador = Navigator.of(context);
        if (await _puedeSalir()) navegador.pop();
      },
      child: Scaffold(
        appBar: AppBar(
          title: Text(
            _detalle == null
                ? 'Revisión del videoclip'
                : _etapa == EtapaRevision.guion
                ? 'Revisar guion'
                : 'Revisar imágenes',
          ),
          actions: [
            IconButton(
              tooltip: 'Actualizar',
              onPressed: _ocupado ? null : _cargar,
              icon: const Icon(Icons.refresh),
            ),
          ],
        ),
        body: _cuerpo(context),
        bottomNavigationBar: _barra(),
      ),
    );
  }

  Widget _cuerpo(BuildContext context) {
    if (_cargando && _detalle == null) return const Cargando();
    if (_error != null && _detalle == null) {
      return VistaError(mensaje: _error!, alReintentar: _cargar);
    }
    final d = _detalle!;
    if (d.estado != 'WAITING_USER') {
      return EstadoVacio(
        icono: Icons.hourglass_top,
        titulo: 'No hay nada que revisar ahora',
        detalle: 'El proceso está en estado ${d.estado}.',
        accion: FilledButton(
          onPressed: _irAlProceso,
          child: const Text('Ver proceso'),
        ),
      );
    }
    if (_escenas.isEmpty) {
      return const EstadoVacio(
        icono: Icons.movie_outlined,
        titulo: 'El guion no tiene escenas',
      );
    }
    final imagenes = _etapa == EtapaRevision.imagenes;
    return ListView.separated(
      padding: const EdgeInsets.all(12),
      itemCount: _escenas.length + 1,
      separatorBuilder: (_, _) => const SizedBox(height: 8),
      itemBuilder: (context, i) {
        if (i == 0) {
          return Text(
            imagenes
                ? 'Revisa cada imagen. Puedes regenerar las que no te gusten y luego aprobar para animar y montar el videoclip.'
                : 'Toca una escena para editarla. Guarda tus cambios o apruébalos para generar las imágenes.',
            style: Theme.of(context).textTheme.bodyMedium,
          );
        }
        final indice = i - 1;
        final e = _escenas[indice];
        final imagen = e.imagenGeneradaActivoId ?? e.imagenPropiaActivoId;
        return Card(
          clipBehavior: Clip.antiAlias,
          child: InkWell(
            onTap: imagenes || _ocupado ? null : () => _editar(indice),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (imagenes)
                  AspectRatio(
                    aspectRatio: 16 / 9,
                    child: _regenerando == indice
                        ? const Center(child: CircularProgressIndicator())
                        : imagen == null
                        ? const Center(
                            child: Icon(Icons.image_not_supported_outlined),
                          )
                        : ImagenFirmada(
                            key: ValueKey(imagen),
                            obtenerUrl: () => widget.api.urlVista(imagen),
                          ),
                  ),
                ListTile(
                  title: Text('${indice + 1}. ${e.titulo}'),
                  subtitle: Text(
                    '${formatoDuracion(e.inicio)}–${formatoDuracion(e.fin)} · '
                    '${nombresMovimiento[e.movimiento]}\n${e.promptVisual}',
                    maxLines: 3,
                    overflow: TextOverflow.ellipsis,
                  ),
                  isThreeLine: true,
                  trailing: imagenes
                      ? IconButton(
                          tooltip: 'Regenerar imagen',
                          onPressed: _ocupado || _regenerando != null
                              ? null
                              : () => _regenerar(indice),
                          icon: const Icon(Icons.autorenew),
                        )
                      : const Icon(Icons.edit_outlined),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget? _barra() {
    final d = _detalle;
    if (d == null || d.estado != 'WAITING_USER' || _escenas.isEmpty) {
      return null;
    }
    final bloqueado = _ocupado || _regenerando != null;
    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(12, 4, 12, 8),
        child: _etapa == EtapaRevision.imagenes
            ? FilledButton.icon(
                onPressed: bloqueado ? null : _aprobarImagenes,
                icon: const Icon(Icons.check),
                label: const Text('Aprobar imágenes y continuar'),
              )
            : Row(
                children: [
                  Expanded(
                    child: OutlinedButton(
                      onPressed: bloqueado || !_cambios
                          ? null
                          : () => _guardarGuion(aprobar: false),
                      child: const Text('Guardar'),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: FilledButton(
                      onPressed: bloqueado
                          ? null
                          : () => _guardarGuion(aprobar: true),
                      child: const Text('Aprobar guion'),
                    ),
                  ),
                ],
              ),
      ),
    );
  }
}
