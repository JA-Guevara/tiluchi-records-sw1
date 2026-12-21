import 'package:flutter/material.dart';

import '../../../compartido/formato.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../../../compartido/widgets/estados.dart';
import '../datos/reemplazo_facial_api.dart';
import 'reemplazo_controlador.dart';
import 'widgets_reemplazo.dart';

/// MRF-11: reemplazo facial con consentimiento obligatorio.
class PantallaReemplazoFacial extends StatefulWidget {
  const PantallaReemplazoFacial({
    super.key,
    required this.api,
    required this.proyectoId,
  });

  final ReemplazoFacialApi api;
  final String proyectoId;

  @override
  State<PantallaReemplazoFacial> createState() =>
      _PantallaReemplazoFacialState();
}

class _PantallaReemplazoFacialState extends State<PantallaReemplazoFacial> {
  late final ReemplazoControlador _c = ReemplazoControlador(
    widget.api,
    widget.proyectoId,
  )..cargar();
  bool _acepto = false;
  bool _lanzando = false;

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  Future<void> _subir(String categoria) async {
    await Navigator.pushNamed(
      context,
      Rutas.subirArchivo,
      arguments: ArgsSubirArchivo(
        widget.proyectoId,
        categoriaSugerida: categoria,
      ),
    );
    await _c.cargar();
  }

  Future<void> _registrar() async {
    final mensaje = await _c.registrarConsentimiento();
    if (mounted && mensaje != null) mostrarMensaje(context, mensaje);
  }

  Future<void> _revocar() async {
    final ok = await confirmar(
      context,
      titulo: 'Revocar consentimiento',
      mensaje:
          'Se eliminarán las fotos, miniaturas y resultados asociados. '
          'No se puede deshacer.',
      aceptar: 'Revocar',
      peligroso: true,
    );
    if (!ok) return;
    final mensaje = await _c.revocar();
    if (mounted && mensaje != null) mostrarMensaje(context, mensaje);
  }

  Future<void> _analizar() async {
    final mensaje = await _c.analizar();
    if (mounted && mensaje != null) mostrarMensaje(context, mensaje);
  }

  Future<void> _lanzar({required bool vistaPrevia}) async {
    setState(() => _lanzando = true);
    try {
      final procesoId = vistaPrevia
          ? await _c.vistaPrevia()
          : await _c.reemplazar();
      if (!mounted) return;
      await Navigator.pushReplacementNamed(
        context,
        Rutas.proceso,
        arguments: ArgsProceso(procesoId),
      );
    } on ErrorApi catch (e) {
      if (mounted) mostrarMensaje(context, e.mensaje);
    } finally {
      if (mounted) setState(() => _lanzando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Reemplazo facial')),
      body: ListenableBuilder(
        listenable: _c,
        builder: (context, _) {
          if (_c.cargando && _c.textoOficial.isEmpty) return const Cargando();
          if (_c.error != null && _c.textoOficial.isEmpty) {
            return VistaError(mensaje: _c.error!, alReintentar: _c.cargar);
          }
          final vigente = _c.vigente;
          return RefreshIndicator(
            onRefresh: _c.cargar,
            child: ListView(
              padding: const EdgeInsets.all(16),
              children: [
                PasoReemplazo(
                  numero: 1,
                  titulo: 'Consentimiento',
                  listo: vigente != null,
                  child: vigente != null
                      ? ListTile(
                          contentPadding: EdgeInsets.zero,
                          leading: const Icon(
                            Icons.verified_user,
                            color: Colors.green,
                          ),
                          title: const Text('Consentimiento vigente'),
                          subtitle: Text(
                            'Registrado ${formatoFecha(vigente.creadoEn)}',
                          ),
                          trailing: TextButton(
                            onPressed: _c.ocupado ? null : _revocar,
                            child: const Text('Revocar'),
                          ),
                        )
                      : Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Container(
                              constraints: const BoxConstraints(maxHeight: 180),
                              padding: const EdgeInsets.all(12),
                              decoration: BoxDecoration(
                                border: Border.all(
                                  color: Theme.of(context).dividerColor,
                                ),
                                borderRadius: BorderRadius.circular(8),
                              ),
                              child: SingleChildScrollView(
                                child: Text(_c.textoOficial),
                              ),
                            ),
                            CheckboxListTile(
                              contentPadding: EdgeInsets.zero,
                              value: _acepto,
                              onChanged: (v) =>
                                  setState(() => _acepto = v ?? false),
                              title: const Text(
                                'Confirmo tener el permiso de las personas que aparecen.',
                              ),
                            ),
                            FilledButton(
                              onPressed: _acepto && !_c.ocupado
                                  ? _registrar
                                  : null,
                              child: const Text('Registrar consentimiento'),
                            ),
                          ],
                        ),
                ),
                PasoReemplazo(
                  numero: 2,
                  titulo: 'Video de destino',
                  listo: _c.video != null,
                  child: _c.videos.isEmpty
                      ? OutlinedButton.icon(
                          onPressed: () => _subir('video'),
                          icon: const Icon(Icons.video_call_outlined),
                          label: const Text('Subir un video'),
                        )
                      : Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            DropdownButtonFormField<String>(
                              initialValue: _c.video,
                              isExpanded: true,
                              decoration: const InputDecoration(
                                labelText: 'Video',
                              ),
                              items: [
                                for (final v in _c.videos)
                                  DropdownMenuItem(
                                    value: v.id,
                                    child: Text(
                                      v.nombre,
                                      overflow: TextOverflow.ellipsis,
                                    ),
                                  ),
                              ],
                              onChanged: _c.elegirVideo,
                            ),
                            const SizedBox(height: 8),
                            OutlinedButton.icon(
                              onPressed: _c.analizando || _c.video == null
                                  ? null
                                  : _analizar,
                              icon: _c.analizando
                                  ? const SizedBox.square(
                                      dimension: 18,
                                      child: CircularProgressIndicator(
                                        strokeWidth: 2,
                                      ),
                                    )
                                  : const Icon(Icons.face_retouching_natural),
                              label: Text(
                                _c.analizando
                                    ? 'Analizando rostros…'
                                    : _c.analisis == null
                                    ? 'Analizar rostros'
                                    : 'Volver a analizar',
                              ),
                            ),
                          ],
                        ),
                ),
                PasoReemplazo(
                  numero: 3,
                  titulo: 'Rostros y fotos',
                  listo: _c.pares.isNotEmpty,
                  child: SeleccionRostros(
                    controlador: _c,
                    alSubirFoto: () => _subir('fotoRostro'),
                  ),
                ),
                PasoReemplazo(
                  numero: 4,
                  titulo: 'Generar',
                  listo: false,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      SegmentedButton<String>(
                        segments: const [
                          ButtonSegment(value: 'rapida', label: Text('Rápida')),
                          ButtonSegment(
                            value: 'alta',
                            label: Text('Alta calidad'),
                          ),
                        ],
                        selected: {_c.calidad},
                        onSelectionChanged: (s) => _c.elegirCalidad(s.first),
                      ),
                      if (_c.motivoBloqueo != null) ...[
                        const SizedBox(height: 8),
                        Text(
                          'Falta: ${_c.motivoBloqueo}',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ],
                      const SizedBox(height: 12),
                      OutlinedButton.icon(
                        onPressed: _c.motivoBloqueo != null || _lanzando
                            ? null
                            : () => _lanzar(vistaPrevia: true),
                        icon: const Icon(Icons.image_search),
                        label: const Text('Vista previa de un fotograma'),
                      ),
                      const SizedBox(height: 8),
                      FilledButton.icon(
                        onPressed: _c.motivoBloqueo != null || _lanzando
                            ? null
                            : () => _lanzar(vistaPrevia: false),
                        icon: const Icon(Icons.movie_filter_outlined),
                        label: Text(
                          _c.pares.length > 1
                              ? 'Reemplazar ${_c.pares.length} rostros'
                              : 'Generar video',
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        'El resultado lleva la marca visible "Generado con IA".',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          );
        },
      ),
    );
  }
}
