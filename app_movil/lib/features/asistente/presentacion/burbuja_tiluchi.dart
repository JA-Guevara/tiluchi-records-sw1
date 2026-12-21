import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../../../compartido/widgets/estados.dart';
import '../../../compartido/widgets/icono_tiluchi.dart';
import '../datos/asistente_api.dart';
import '../dominio/conversacion.dart';
import 'asistente_controlador.dart';

/// IA-01/02/03/04/06 (§5.6): burbuja flotante arrastrable de Tiluchi en móvil.
/// Respeta la barra inferior y el botón principal (RNF-UX-06) y abre una hoja modal.
class BurbujaTiluchi extends StatefulWidget {
  const BurbujaTiluchi({
    super.key,
    required this.api,
    required this.pantalla,
    this.proyectoId,
    this.procesoId,
    this.conSugerencia = false,
    this.margenInferior = 16,
  });

  final AsistenteApi api;
  final String pantalla;
  final String? proyectoId;
  final String? procesoId;
  final bool conSugerencia;
  final double margenInferior;

  @override
  State<BurbujaTiluchi> createState() => _BurbujaTiluchiState();
}

class _BurbujaTiluchiState extends State<BurbujaTiluchi> {
  Offset? _posicion;

  void _abrirHoja() {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => FractionallySizedBox(
        heightFactor: 0.86,
        child: _HojaAsistenteFlotante(
          api: widget.api,
          pantalla: widget.pantalla,
          proyectoId: widget.proyectoId,
          procesoId: widget.procesoId,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final tam = MediaQuery.sizeOf(context);
    final seguro = MediaQuery.paddingOf(context);
    const diametro = 56.0;
    final defecto = Offset(
      tam.width - diametro - 16,
      tam.height - diametro - seguro.bottom - widget.margenInferior - 96,
    );
    final pos = _posicion ?? defecto;
    final x = pos.dx.clamp(12.0, tam.width - diametro - 12.0);
    final y = pos.dy.clamp(
      seguro.top + 64.0,
      tam.height - diametro - seguro.bottom - widget.margenInferior - 64.0,
    );

    return Positioned(
      left: x,
      top: y,
      child: GestureDetector(
        onPanUpdate: (d) => setState(() => _posicion = Offset(x, y) + d.delta),
        onPanEnd: (_) {
          // Se acomoda al borde izquierdo o derecho más cercano.
          final destinoX = (x + diametro / 2) < tam.width / 2
              ? 16.0
              : tam.width - diametro - 16.0;
          setState(() => _posicion = Offset(destinoX, y));
        },
        child: Semantics(
          button: true,
          label: 'Abrir asistente creativo Tiluchi',
          child: Material(
            elevation: 6,
            shape: const CircleBorder(),
            color: Theme.of(context).colorScheme.primary,
            child: InkWell(
              customBorder: const CircleBorder(),
              onTap: _abrirHoja,
              child: SizedBox(
                width: diametro,
                height: diametro,
                child: Stack(
                  alignment: Alignment.center,
                  children: [
                    IconoTiluchi(
                      tamano: 30,
                      color: Theme.of(context).colorScheme.onPrimary,
                    ),
                    if (widget.conSugerencia)
                      Positioned(
                        top: 6,
                        right: 6,
                        child: Container(
                          width: 12,
                          height: 12,
                          decoration: BoxDecoration(
                            color: Theme.of(context).colorScheme.error,
                            shape: BoxShape.circle,
                            border: Border.all(color: Colors.black, width: 1.5),
                          ),
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _HojaAsistenteFlotante extends StatefulWidget {
  const _HojaAsistenteFlotante({
    required this.api,
    required this.pantalla,
    this.proyectoId,
    this.procesoId,
  });

  final AsistenteApi api;
  final String pantalla;
  final String? proyectoId;
  final String? procesoId;

  @override
  State<_HojaAsistenteFlotante> createState() => _HojaAsistenteFlotanteState();
}

class _HojaAsistenteFlotanteState extends State<_HojaAsistenteFlotante> {
  late final AsistenteControlador _c = AsistenteControlador(
    widget.api,
    widget.proyectoId,
    pantalla: widget.pantalla,
    procesoId: widget.procesoId,
  );
  final _texto = TextEditingController();
  final _scroll = ScrollController();
  String? _ejecutando;

  @override
  void initState() {
    super.initState();
    _c.addListener(_alCambiar);
  }

  @override
  void dispose() {
    _c.removeListener(_alCambiar);
    _c.dispose();
    _texto.dispose();
    _scroll.dispose();
    super.dispose();
  }

  void _alCambiar() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scroll.hasClients) {
        _scroll.jumpTo(_scroll.position.maxScrollExtent);
      }
    });
  }

  Future<void> _enviar([String? texto]) async {
    final msg = texto ?? _texto.text;
    if (msg.trim().isEmpty) return;
    _texto.clear();
    final err = await _c.enviar(msg);
    if (mounted && err != null) mostrarMensaje(context, err);
  }

  Future<void> _confirmar(int idxMsg, int idxAcc, AccionSugerida accion) async {
    final clave = '$idxMsg-$idxAcc';
    setState(() => _ejecutando = clave);
    try {
      final res = await _c.confirmarAccion(idxMsg, idxAcc, accion);
      if (!mounted) return;
      mostrarMensaje(context, res.mensaje);
      if (res.proyectoCreadoId != null) {
        Navigator.pop(context);
        await Navigator.pushNamed(
          context,
          Rutas.proyecto,
          arguments: ArgsProyecto(
            res.proyectoCreadoId!,
            res.proyectoCreadoTitulo ?? 'Proyecto',
          ),
        );
      } else if (res.procesoAbrirId != null) {
        Navigator.pop(context);
        await Navigator.pushNamed(
          context,
          Rutas.proceso,
          arguments: ArgsProceso(res.procesoAbrirId!),
        );
      }
    } on ErrorApi catch (e) {
      if (mounted) mostrarMensaje(context, e.mensaje);
    } finally {
      if (mounted) setState(() => _ejecutando = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final chips = chipsPorPantallaAsistente(widget.pantalla);
    final colores = Theme.of(context).colorScheme;
    return ListenableBuilder(
      listenable: _c,
      builder: (context, _) => Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 0, 8, 8),
            child: Row(
              children: [
                CircleAvatar(
                  backgroundColor: colores.primary,
                  child: IconoTiluchi(tamano: 22, color: colores.onPrimary),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Tiluchi',
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      Text(
                        'Viendo: ${etiquetaPantallaAsistente(widget.pantalla)}',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ],
                  ),
                ),
                IconButton(
                  tooltip: 'Nueva conversación',
                  onPressed: _c.nueva,
                  icon: const Icon(Icons.refresh),
                ),
              ],
            ),
          ),
          if (esProveedorRespaldo(_c.ultimoProveedor))
            Container(
              width: double.infinity,
              color: Colors.amber.withValues(alpha: 0.18),
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
              child: const Text(
                'Guía local activa (sin IA generativa en este momento).',
                style: TextStyle(fontSize: 12),
              ),
            ),
          const Divider(height: 1),
          Expanded(
            child: _c.mensajes.isEmpty
                ? ListView(
                    padding: const EdgeInsets.all(20),
                    children: [
                      Text(
                        '¡Hola! Soy Tiluchi. Pregúntame sobre lo que estás haciendo en '
                        '${etiquetaPantallaAsistente(widget.pantalla)}.',
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                      const SizedBox(height: 14),
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: [
                          for (final s in chips)
                            ActionChip(
                              label: Text(s),
                              onPressed: () => _enviar(s),
                            ),
                        ],
                      ),
                    ],
                  )
                : ListView.builder(
                    controller: _scroll,
                    padding: const EdgeInsets.all(12),
                    itemCount: _c.mensajes.length,
                    itemBuilder: (context, i) {
                      final m = _c.mensajes[i];
                      final mio = m.deUsuario;
                      return Align(
                        alignment: mio
                            ? Alignment.centerRight
                            : Alignment.centerLeft,
                        child: Container(
                          margin: const EdgeInsets.symmetric(vertical: 4),
                          padding: const EdgeInsets.all(12),
                          constraints: BoxConstraints(
                            maxWidth: MediaQuery.sizeOf(context).width * 0.86,
                          ),
                          decoration: BoxDecoration(
                            color: mio
                                ? colores.primaryContainer
                                : colores.surfaceContainerHighest,
                            borderRadius: BorderRadius.circular(16),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              if (!mio)
                                Row(
                                  mainAxisAlignment:
                                      MainAxisAlignment.spaceBetween,
                                  children: [
                                    Text(
                                      etiquetaProveedorAsistente(m.proveedor),
                                      style: Theme.of(
                                        context,
                                      ).textTheme.labelSmall,
                                    ),
                                    if (m.contenido.isNotEmpty)
                                      InkWell(
                                        onTap: () {
                                          Clipboard.setData(
                                            ClipboardData(
                                              text: _limpiarTextoAsistente(
                                                m.contenido,
                                              ),
                                            ),
                                          );
                                          mostrarMensaje(
                                            context,
                                            'Texto copiado.',
                                          );
                                        },
                                        child: const Icon(Icons.copy, size: 14),
                                      ),
                                  ],
                                ),
                              if (!mio) const SizedBox(height: 4),
                              m.contenido.isEmpty && _c.respondiendo
                                  ? const LinearProgressIndicator()
                                  : mio
                                  ? SelectableText(m.contenido)
                                  : _TextoFormateadoTiluchi(texto: m.contenido),
                              for (var j = 0; j < m.acciones.length; j++) ...[
                                const SizedBox(height: 8),
                                Card(
                                  margin: EdgeInsets.zero,
                                  child: Padding(
                                    padding: const EdgeInsets.all(10),
                                    child: Column(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        Text(
                                          m.acciones[j].titulo,
                                          style: const TextStyle(
                                            fontWeight: FontWeight.bold,
                                            fontSize: 13,
                                          ),
                                        ),
                                        const SizedBox(height: 2),
                                        Text(
                                          m.acciones[j].descripcion,
                                          style: Theme.of(
                                            context,
                                          ).textTheme.bodySmall,
                                        ),
                                        const SizedBox(height: 8),
                                        Row(
                                          children: [
                                            FilledButton.tonal(
                                              onPressed: _ejecutando != null
                                                  ? null
                                                  : () => _confirmar(
                                                      i,
                                                      j,
                                                      m.acciones[j],
                                                    ),
                                              child: const Text('Confirmar'),
                                            ),
                                            const SizedBox(width: 8),
                                            TextButton(
                                              onPressed: _ejecutando != null
                                                  ? null
                                                  : () => _c.descartarAccion(
                                                      i,
                                                      j,
                                                    ),
                                              child: const Text('Descartar'),
                                            ),
                                          ],
                                        ),
                                      ],
                                    ),
                                  ),
                                ),
                              ],
                            ],
                          ),
                        ),
                      );
                    },
                  ),
          ),
          SafeArea(
            top: false,
            child: Padding(
              padding: EdgeInsets.fromLTRB(
                12,
                6,
                8,
                8 + MediaQuery.viewInsetsOf(context).bottom,
              ),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _texto,
                      minLines: 1,
                      maxLines: 4,
                      textInputAction: TextInputAction.send,
                      onSubmitted: (_) => _enviar(),
                      decoration: const InputDecoration(
                        hintText: 'Pregúntale a Tiluchi…',
                      ),
                    ),
                  ),
                  const SizedBox(width: 6),
                  _c.respondiendo
                      ? IconButton.outlined(
                          tooltip: 'Detener',
                          onPressed: _c.detener,
                          icon: const Icon(Icons.stop),
                        )
                      : IconButton.filled(
                          tooltip: 'Enviar',
                          onPressed: _enviar,
                          icon: const Icon(Icons.send),
                        ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

final _reBloqueAcciones = RegExp(
  r'```acciones[\s\S]*?(?:```|$)',
  caseSensitive: false,
);
final _reNegrita = RegExp(r'\*\*([^*]+)\*\*');

String _limpiarTextoAsistente(String texto) =>
    texto.replaceAll(_reBloqueAcciones, '').trim();

class _TextoFormateadoTiluchi extends StatelessWidget {
  const _TextoFormateadoTiluchi({required this.texto});

  final String texto;

  @override
  Widget build(BuildContext context) {
    final limpio = _limpiarTextoAsistente(texto);
    final spans = <TextSpan>[];
    var inicio = 0;
    for (final m in _reNegrita.allMatches(limpio)) {
      if (m.start > inicio) {
        spans.add(TextSpan(text: limpio.substring(inicio, m.start)));
      }
      spans.add(
        TextSpan(
          text: m.group(1),
          style: const TextStyle(fontWeight: FontWeight.w700),
        ),
      );
      inicio = m.end;
    }
    if (inicio < limpio.length) {
      spans.add(TextSpan(text: limpio.substring(inicio)));
    }
    return SelectableText.rich(
      TextSpan(
        style: Theme.of(context).textTheme.bodyMedium,
        children: spans.isEmpty ? [TextSpan(text: limpio)] : spans,
      ),
    );
  }
}
