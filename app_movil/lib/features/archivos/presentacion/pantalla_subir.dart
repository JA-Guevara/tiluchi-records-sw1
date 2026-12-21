import 'dart:io';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../../../compartido/widgets/estados.dart';
import '../datos/archivos_api.dart';
import '../dominio/activo.dart';
import 'pantalla_grabar_audio.dart';
import 'subida_controlador.dart';

/// MRF-06: grabar o elegir material desde el celular y subirlo al proyecto.
class PantallaSubir extends StatefulWidget {
  const PantallaSubir({
    super.key,
    required this.api,
    required this.proyectoId,
    this.categoriaSugerida,
  });

  final ArchivosApi api;
  final String proyectoId;

  /// Nombre de una [CategoriaSubida] para destacar la opción que corresponde.
  final String? categoriaSugerida;

  @override
  State<PantallaSubir> createState() => _PantallaSubirState();
}

class _PantallaSubirState extends State<PantallaSubir> {
  late final SubidaControlador _c = SubidaControlador(
    widget.api,
    widget.proyectoId,
  );
  final _selector = ImagePicker();

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  Future<void> _grabarAudio(CategoriaSubida categoria) async {
    final archivo = await Navigator.push<File>(
      context,
      MaterialPageRoute(builder: (_) => const PantallaGrabarAudio()),
    );
    if (archivo == null) return;
    final nombre = archivo.uri.pathSegments.last;
    await _usar(archivo, nombre, 'audio/mp4', categoria);
  }

  Future<void> _video(ImageSource origen) async {
    final video = await _selector.pickVideo(
      source: origen,
      maxDuration: const Duration(minutes: 10),
    );
    if (video == null) return;
    await _usar(
      File(video.path),
      video.name,
      video.mimeType,
      CategoriaSubida.video,
    );
  }

  Future<void> _foto(ImageSource origen, CategoriaSubida categoria) async {
    // Con calidad < 100 el selector vuelve a codificar en JPEG (evita HEIC).
    final foto = await _selector.pickImage(
      source: origen,
      imageQuality: 90,
      maxWidth: 2048,
      maxHeight: 2048,
    );
    if (foto == null) return;
    await _usar(File(foto.path), foto.name, foto.mimeType, categoria);
  }

  Future<void> _audioArchivo() async {
    final elegidos = await FilePicker.pickFiles(type: FileType.audio);
    if (elegidos.isEmpty) return;
    final archivo = elegidos.first;
    final ruta = archivo.path;
    if (ruta == null) {
      if (mounted) mostrarMensaje(context, 'No se pudo leer ese archivo.');
      return;
    }
    await _usar(File(ruta), archivo.name, null, CategoriaSubida.audio);
  }

  Future<void> _usar(
    File archivo,
    String nombre,
    String? mime,
    CategoriaSubida categoria,
  ) async {
    final motivo = await _c.elegir(archivo, nombre, categoria, tipoMime: mime);
    if (!mounted) return;
    if (motivo != null) {
      mostrarMensaje(context, motivo);
      return;
    }
    final conexion = await Connectivity().checkConnectivity();
    final soloDatos =
        conexion.contains(ConnectivityResult.mobile) &&
        !conexion.contains(ConnectivityResult.wifi) &&
        !conexion.contains(ConnectivityResult.ethernet);
    if (soloDatos && mounted) {
      final seguir = await confirmar(
        context,
        titulo: 'Estás usando datos móviles',
        mensaje: 'La subida puede consumir bastantes datos. ¿Quieres seguir?',
        aceptar: 'Subir igual',
      );
      if (!seguir) return;
    }
    await _c.subir();
  }

  Future<void> _elegirOrigenFoto(CategoriaSubida categoria) async {
    final origen = await showModalBottomSheet<ImageSource>(
      context: context,
      builder: (contexto) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              leading: const Icon(Icons.photo_camera_outlined),
              title: const Text('Tomar foto'),
              onTap: () => Navigator.pop(contexto, ImageSource.camera),
            ),
            ListTile(
              leading: const Icon(Icons.photo_library_outlined),
              title: const Text('Elegir de la galería'),
              onTap: () => Navigator.pop(contexto, ImageSource.gallery),
            ),
          ],
        ),
      ),
    );
    if (origen != null) await _foto(origen, categoria);
  }

  @override
  Widget build(BuildContext context) {
    final sugerida = widget.categoriaSugerida;
    bool destacar(CategoriaSubida c) => sugerida == c.name;
    return Scaffold(
      appBar: AppBar(title: const Text('Subir material')),
      body: ListenableBuilder(
        listenable: _c,
        builder: (context, _) {
          final libre = !_c.ocupado;
          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              if (_c.nombre != null) ...[
                _Estado(controlador: _c),
                const SizedBox(height: 8),
              ],
              const _Seccion('Audio'),
              _Opcion(
                icono: Icons.mic_none,
                titulo: 'Grabar audio',
                detalle: 'Graba con el micrófono del celular.',
                destacada: destacar(CategoriaSubida.audio),
                alPulsar: libre
                    ? () => _grabarAudio(CategoriaSubida.audio)
                    : null,
              ),
              _Opcion(
                icono: Icons.audio_file_outlined,
                titulo: 'Audio desde archivos',
                detalle: 'MP3, WAV, M4A, OGG o FLAC.',
                destacada: destacar(CategoriaSubida.audio),
                alPulsar: libre ? _audioArchivo : null,
              ),
              _Opcion(
                icono: Icons.record_voice_over_outlined,
                titulo: 'Grabar mi voz (toma)',
                detalle: 'Una toma cantada para mezclar con la pista.',
                destacada: destacar(CategoriaSubida.grabacion),
                alPulsar: libre
                    ? () => _grabarAudio(CategoriaSubida.grabacion)
                    : null,
              ),
              const _Seccion('Video'),
              _Opcion(
                icono: Icons.videocam_outlined,
                titulo: 'Grabar video',
                detalle: 'Con la cámara (máximo 10 minutos).',
                destacada: destacar(CategoriaSubida.video),
                alPulsar: libre ? () => _video(ImageSource.camera) : null,
              ),
              _Opcion(
                icono: Icons.video_library_outlined,
                titulo: 'Video de la galería',
                detalle: 'Un video que ya tienes en el celular.',
                destacada: destacar(CategoriaSubida.video),
                alPulsar: libre ? () => _video(ImageSource.gallery) : null,
              ),
              const _Seccion('Imágenes'),
              _Opcion(
                icono: Icons.face_outlined,
                titulo: 'Foto de rostro',
                detalle: 'Para el reemplazo facial. Necesita consentimiento.',
                destacada: destacar(CategoriaSubida.fotoRostro),
                alPulsar: libre
                    ? () => _elegirOrigenFoto(CategoriaSubida.fotoRostro)
                    : null,
              ),
              _Opcion(
                icono: Icons.image_outlined,
                titulo: 'Portada del proyecto',
                detalle: 'Una imagen para identificar el proyecto.',
                destacada: destacar(CategoriaSubida.portada),
                alPulsar: libre
                    ? () => _elegirOrigenFoto(CategoriaSubida.portada)
                    : null,
              ),
              const SizedBox(height: 12),
              Text(
                'Máximo 250 MB por archivo.',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
          );
        },
      ),
    );
  }
}

class _Seccion extends StatelessWidget {
  const _Seccion(this.texto);
  final String texto;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.fromLTRB(4, 16, 4, 4),
    child: Text(texto, style: Theme.of(context).textTheme.titleSmall),
  );
}

class _Opcion extends StatelessWidget {
  const _Opcion({
    required this.icono,
    required this.titulo,
    required this.detalle,
    required this.alPulsar,
    this.destacada = false,
  });

  final IconData icono;
  final String titulo;
  final String detalle;
  final VoidCallback? alPulsar;
  final bool destacada;

  @override
  Widget build(BuildContext context) => Card(
    color: destacada ? Theme.of(context).colorScheme.primaryContainer : null,
    child: ListTile(
      leading: Icon(icono, size: 32),
      title: Text(titulo),
      subtitle: Text(detalle),
      enabled: alPulsar != null,
      onTap: alPulsar,
    ),
  );
}

class _Estado extends StatelessWidget {
  const _Estado({required this.controlador});

  final SubidaControlador controlador;

  @override
  Widget build(BuildContext context) {
    final c = controlador;
    final tema = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(c.nombre!, style: tema.textTheme.titleSmall),
            const SizedBox(height: 12),
            switch (c.etapa) {
              EtapaSubida.inicial => const Text('Listo para subir.'),
              EtapaSubida.subiendo => Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  LinearProgressIndicator(value: c.avance),
                  const SizedBox(height: 8),
                  Text('Subiendo… ${(c.avance * 100).round()} %'),
                ],
              ),
              EtapaSubida.confirmando => const Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  LinearProgressIndicator(),
                  SizedBox(height: 8),
                  Text('Verificando el archivo en el servidor…'),
                ],
              ),
              EtapaSubida.lista => Row(
                children: [
                  const Icon(Icons.check_circle, color: Colors.green),
                  const SizedBox(width: 8),
                  const Expanded(child: Text('Archivo subido.')),
                  TextButton(
                    onPressed: () => Navigator.pop(context, true),
                    child: const Text('Volver al proyecto'),
                  ),
                ],
              ),
              EtapaSubida.error => Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    c.error ?? 'No se pudo subir.',
                    style: TextStyle(color: tema.colorScheme.error),
                  ),
                  const SizedBox(height: 8),
                  FilledButton.icon(
                    onPressed: c.puedeReintentar ? c.subir : null,
                    icon: const Icon(Icons.refresh),
                    label: const Text('Reintentar'),
                  ),
                ],
              ),
            },
          ],
        ),
      ),
    );
  }
}
