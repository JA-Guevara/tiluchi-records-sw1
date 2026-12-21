import 'package:flutter/material.dart';

import '../../../compartido/red/errores.dart';
import '../../../compartido/widgets/estados.dart';
import '../datos/karaoke_api.dart';
import '../dominio/segmento.dart';

/// MRF-10: revisar y corregir la letra transcrita antes de renderizar.
class PantallaRevisionLetra extends StatefulWidget {
  const PantallaRevisionLetra({
    super.key,
    required this.api,
    required this.proyectoId,
    required this.procesoId,
  });

  final KaraokeApi api;
  final String proyectoId;
  final String procesoId;

  @override
  State<PantallaRevisionLetra> createState() => _PantallaRevisionLetraState();
}

class _PantallaRevisionLetraState extends State<PantallaRevisionLetra> {
  List<Segmento>? _segmentos;
  List<TextEditingController> _textos = const [];
  String? _error;
  bool _guardando = false;

  @override
  void initState() {
    super.initState();
    _cargar();
  }

  Future<void> _cargar() async {
    setState(() => _error = null);
    try {
      final segmentos = await widget.api.segmentos(widget.procesoId);
      for (final t in _textos) {
        t.dispose();
      }
      setState(() {
        _segmentos = segmentos;
        _textos = [
          for (final s in segmentos) TextEditingController(text: s.texto),
        ];
      });
    } on ErrorApi catch (e) {
      setState(() => _error = e.mensaje);
    }
  }

  Future<void> _guardar({required bool aprobar}) async {
    final segmentos = _segmentos;
    if (segmentos == null) return;
    final editados = segmentosEditados(segmentos, [
      for (final t in _textos) t.text,
    ]);
    if (editados.isEmpty) {
      mostrarMensaje(context, 'La letra no puede quedar vacía.');
      return;
    }
    if (aprobar) {
      final ok = await confirmar(
        context,
        titulo: 'Aprobar letra',
        mensaje: 'Se generará el video del karaoke con esta letra.',
        aceptar: 'Aprobar',
      );
      if (!ok || !mounted) return;
    }
    setState(() => _guardando = true);
    try {
      final mensaje = await widget.api.revisarLetra(
        widget.proyectoId,
        widget.procesoId,
        editados,
        aprobar: aprobar,
      );
      if (!mounted) return;
      mostrarMensaje(context, mensaje);
      if (aprobar) Navigator.pop(context, true);
    } on ErrorApi catch (e) {
      if (mounted) mostrarMensaje(context, e.mensaje);
    } finally {
      if (mounted) setState(() => _guardando = false);
    }
  }

  @override
  void dispose() {
    for (final t in _textos) {
      t.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final segmentos = _segmentos;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Revisar letra'),
        actions: [
          TextButton(
            onPressed: _guardando || segmentos == null
                ? null
                : () => _guardar(aprobar: false),
            child: const Text('Guardar'),
          ),
        ],
      ),
      bottomNavigationBar: segmentos == null || segmentos.isEmpty
          ? null
          : SafeArea(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: FilledButton.icon(
                  onPressed: _guardando ? null : () => _guardar(aprobar: true),
                  icon: const Icon(Icons.check),
                  label: const Text('Aprobar y generar video'),
                ),
              ),
            ),
      body: _error != null
          ? VistaError(mensaje: _error!, alReintentar: _cargar)
          : segmentos == null
          ? const Cargando()
          : segmentos.isEmpty
          ? const EstadoVacio(
              icono: Icons.lyrics_outlined,
              titulo: 'No hay letra transcrita',
              detalle: 'El proceso todavía no tiene segmentos para revisar.',
            )
          : ListView.separated(
              padding: const EdgeInsets.all(12),
              itemCount: segmentos.length,
              separatorBuilder: (_, _) => const SizedBox(height: 8),
              itemBuilder: (context, i) {
                final s = segmentos[i];
                return TextField(
                  controller: _textos[i],
                  maxLines: null,
                  decoration: InputDecoration(
                    labelText:
                        '${tiempoSegmento(s.inicio)} – ${tiempoSegmento(s.fin)}',
                    helperText: s.traduccion,
                  ),
                );
              },
            ),
    );
  }
}
