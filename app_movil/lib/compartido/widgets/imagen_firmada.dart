import 'package:flutter/material.dart';

/// Muestra una imagen cuya URL firmada se pide al backend en el momento.
class ImagenFirmada extends StatefulWidget {
  const ImagenFirmada({
    super.key,
    required this.obtenerUrl,
    this.ajuste = BoxFit.cover,
    this.alto,
    this.ancho,
  });

  final Future<Uri> Function() obtenerUrl;
  final BoxFit ajuste;
  final double? alto;
  final double? ancho;

  @override
  State<ImagenFirmada> createState() => _ImagenFirmadaState();
}

class _ImagenFirmadaState extends State<ImagenFirmada> {
  late Future<Uri> _url = widget.obtenerUrl();

  @override
  Widget build(BuildContext context) {
    final fondo = Theme.of(context).colorScheme.surfaceContainerHighest;
    Widget marco(Widget hijo) => Container(
      width: widget.ancho,
      height: widget.alto,
      color: fondo,
      alignment: Alignment.center,
      child: hijo,
    );
    return FutureBuilder<Uri>(
      future: _url,
      builder: (context, estado) {
        if (estado.hasError) {
          return marco(
            IconButton(
              tooltip: 'Reintentar',
              icon: const Icon(Icons.broken_image_outlined),
              onPressed: () => setState(() => _url = widget.obtenerUrl()),
            ),
          );
        }
        final url = estado.data;
        if (url == null) {
          return marco(
            const SizedBox.square(
              dimension: 20,
              child: CircularProgressIndicator(strokeWidth: 2),
            ),
          );
        }
        return Image.network(
          url.toString(),
          width: widget.ancho,
          height: widget.alto,
          fit: widget.ajuste,
          errorBuilder: (_, _, _) =>
              marco(const Icon(Icons.broken_image_outlined)),
        );
      },
    );
  }
}
