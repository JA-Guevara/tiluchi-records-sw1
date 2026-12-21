import 'package:flutter/material.dart';
import 'package:share_plus/share_plus.dart';
import 'package:video_player/video_player.dart';

import '../../../compartido/red/errores.dart';
import '../../../compartido/widgets/estados.dart';
import '../datos/archivos_api.dart';

/// MRF-07: reproducir audio o video dentro de la app (URL firmada temporal).
class PantallaReproductor extends StatefulWidget {
  const PantallaReproductor({
    super.key,
    required this.api,
    required this.activoId,
    required this.nombre,
    required this.tipoMime,
  });

  final ArchivosApi api;
  final String activoId;
  final String nombre;
  final String tipoMime;

  @override
  State<PantallaReproductor> createState() => _PantallaReproductorState();
}

class _PantallaReproductorState extends State<PantallaReproductor> {
  VideoPlayerController? _video;
  String? _error;
  bool _compartiendo = false;

  bool get _esAudio => widget.tipoMime.startsWith('audio/');

  @override
  void initState() {
    super.initState();
    _preparar();
  }

  Future<void> _preparar() async {
    setState(() => _error = null);
    try {
      final temporal = await widget.api.vista(widget.activoId);
      final video = VideoPlayerController.networkUrl(temporal.url);
      await video.initialize();
      if (!mounted) {
        await video.dispose();
        return;
      }
      setState(() => _video = video);
      await video.play();
    } on ErrorApi catch (e) {
      setState(() => _error = e.mensaje);
    } on Exception {
      setState(() => _error = 'No se pudo reproducir este archivo.');
    }
  }

  Future<void> _compartir() async {
    setState(() => _compartiendo = true);
    try {
      final archivo = await widget.api.descargarArchivo(widget.activoId);
      await SharePlus.instance.share(
        ShareParams(files: [XFile(archivo.path)], subject: widget.nombre),
      );
    } on ErrorApi catch (e) {
      if (mounted) mostrarMensaje(context, e.mensaje);
    } finally {
      if (mounted) setState(() => _compartiendo = false);
    }
  }

  @override
  void dispose() {
    _video?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final video = _video;
    return Scaffold(
      appBar: AppBar(
        title: Text(widget.nombre, overflow: TextOverflow.ellipsis),
        actions: [
          IconButton(
            tooltip: 'Descargar o compartir',
            onPressed: _compartiendo ? null : _compartir,
            icon: _compartiendo
                ? const SizedBox.square(
                    dimension: 20,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.share),
          ),
        ],
      ),
      body: _error != null
          ? VistaError(mensaje: _error!, alReintentar: _preparar)
          : video == null
          ? const Cargando()
          : Column(
              children: [
                Expanded(
                  child: Center(
                    child: _esAudio
                        ? Icon(
                            Icons.graphic_eq,
                            size: 120,
                            color: Theme.of(context).colorScheme.primary,
                          )
                        : AspectRatio(
                            aspectRatio: video.value.aspectRatio,
                            child: VideoPlayer(video),
                          ),
                  ),
                ),
                VideoProgressIndicator(
                  video,
                  allowScrubbing: true,
                  padding: const EdgeInsets.symmetric(horizontal: 16),
                ),
                ValueListenableBuilder(
                  valueListenable: video,
                  builder: (context, valor, _) => Padding(
                    padding: const EdgeInsets.all(16),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        IconButton(
                          iconSize: 32,
                          onPressed: () => video.seekTo(
                            valor.position - const Duration(seconds: 10),
                          ),
                          icon: const Icon(Icons.replay_10),
                        ),
                        IconButton.filled(
                          iconSize: 48,
                          onPressed: valor.isPlaying ? video.pause : video.play,
                          icon: Icon(
                            valor.isPlaying ? Icons.pause : Icons.play_arrow,
                          ),
                        ),
                        IconButton(
                          iconSize: 32,
                          onPressed: () => video.seekTo(
                            valor.position + const Duration(seconds: 10),
                          ),
                          icon: const Icon(Icons.forward_10),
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
