import 'dart:async';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:path_provider/path_provider.dart';
import 'package:record/record.dart';

import '../../../compartido/formato.dart';
import '../../../compartido/widgets/estados.dart';

/// MRF-06: grabar audio con el micrófono (AAC en .m4a, `audio/mp4`).
/// Devuelve el archivo grabado al cerrar con "Usar grabación".
class PantallaGrabarAudio extends StatefulWidget {
  const PantallaGrabarAudio({super.key});

  @override
  State<PantallaGrabarAudio> createState() => _PantallaGrabarAudioState();
}

class _PantallaGrabarAudioState extends State<PantallaGrabarAudio> {
  final _grabador = AudioRecorder();
  Timer? _reloj;
  StreamSubscription<Amplitude>? _nivel;
  Duration _transcurrido = Duration.zero;
  double _volumen = 0;
  bool _grabando = false;
  File? _archivo;

  Future<void> _iniciar() async {
    if (!await _grabador.hasPermission()) {
      if (mounted) {
        mostrarMensaje(
          context,
          'Necesito permiso para usar el micrófono. Actívalo en Ajustes.',
        );
      }
      return;
    }
    final carpeta = await getTemporaryDirectory();
    final ahora = DateTime.now();
    final nombre =
        'grabacion_${ahora.year}${_dos(ahora.month)}${_dos(ahora.day)}_'
        '${_dos(ahora.hour)}${_dos(ahora.minute)}${_dos(ahora.second)}.m4a';
    await _grabador.start(
      const RecordConfig(
        encoder: AudioEncoder.aacLc,
        bitRate: 192000,
        sampleRate: 44100,
      ),
      path: '${carpeta.path}/$nombre',
    );
    _nivel = _grabador
        .onAmplitudeChanged(const Duration(milliseconds: 150))
        .listen((a) {
          // dBFS va de -160 (silencio) a 0 (máximo).
          setState(() => _volumen = ((a.current + 50) / 50).clamp(0, 1));
        });
    _transcurrido = Duration.zero;
    _reloj = Timer.periodic(const Duration(seconds: 1), (_) {
      setState(() => _transcurrido += const Duration(seconds: 1));
    });
    setState(() {
      _grabando = true;
      _archivo = null;
    });
  }

  Future<void> _detener() async {
    final ruta = await _grabador.stop();
    _reloj?.cancel();
    await _nivel?.cancel();
    setState(() {
      _grabando = false;
      _volumen = 0;
      _archivo = ruta == null ? null : File(ruta);
    });
  }

  static String _dos(int n) => n.toString().padLeft(2, '0');

  @override
  void dispose() {
    _reloj?.cancel();
    _nivel?.cancel();
    _grabador.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final tema = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: const Text('Grabar audio')),
      body: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(
              formatoDuracion(_transcurrido.inSeconds),
              style: tema.textTheme.displayMedium,
            ),
            const SizedBox(height: 24),
            LinearProgressIndicator(
              value: _grabando ? _volumen : 0,
              minHeight: 8,
            ),
            const SizedBox(height: 48),
            IconButton.filled(
              iconSize: 64,
              style: IconButton.styleFrom(
                backgroundColor: _grabando ? tema.colorScheme.error : null,
              ),
              onPressed: _grabando ? _detener : _iniciar,
              icon: Icon(_grabando ? Icons.stop : Icons.mic),
            ),
            const SizedBox(height: 12),
            Text(
              _grabando ? 'Grabando… toca para detener' : 'Toca para grabar',
            ),
            const SizedBox(height: 48),
            if (_archivo != null && !_grabando)
              FilledButton.icon(
                onPressed: () => Navigator.pop(context, _archivo),
                icon: const Icon(Icons.upload),
                label: const Text('Usar grabación'),
              ),
          ],
        ),
      ),
    );
  }
}
