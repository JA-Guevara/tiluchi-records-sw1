import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:share_plus/share_plus.dart';

import '../../../compartido/formato.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/widgets/estados.dart';
import '../datos/asistente_api.dart';
import '../dominio/conversacion.dart';
import 'asistente_controlador.dart';

/// RF-64 a RF-68: chat creativo del proyecto y sugerencia de publicación.
class PantallaAsistente extends StatefulWidget {
  const PantallaAsistente({super.key, required this.api, this.proyectoId});

  final AsistenteApi api;

  /// `null` = asistente general, sin proyecto.
  final String? proyectoId;

  @override
  State<PantallaAsistente> createState() => _PantallaAsistenteState();
}

class _PantallaAsistenteState extends State<PantallaAsistente> {
  late final AsistenteControlador _c = AsistenteControlador(
    widget.api,
    widget.proyectoId,
  )..cargarConversaciones();
  final _texto = TextEditingController();
  final _desplazamiento = ScrollController();

  static const _sugerencias = [
    'Dame ideas para el estribillo',
    'Propón un concepto visual para el videoclip',
    '¿Cómo mejoro la mezcla de voz?',
  ];

  @override
  void initState() {
    super.initState();
    _c.addListener(_bajar);
  }

  @override
  void dispose() {
    _c.removeListener(_bajar);
    _c.dispose();
    _texto.dispose();
    _desplazamiento.dispose();
    super.dispose();
  }

  void _bajar() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_desplazamiento.hasClients) {
        _desplazamiento.jumpTo(_desplazamiento.position.maxScrollExtent);
      }
    });
  }

  Future<void> _enviar([String? texto]) async {
    final mensaje = texto ?? _texto.text;
    if (mensaje.trim().isEmpty) return;
    _texto.clear();
    final error = await _c.enviar(mensaje);
    if (mounted && error != null) mostrarMensaje(context, error);
  }

  Future<void> _historial() async {
    await _c.cargarConversaciones();
    if (!mounted) return;
    await showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (contexto) => ListenableBuilder(
        listenable: _c,
        builder: (contexto, _) {
          if (_c.conversaciones.isEmpty) {
            return const SizedBox(
              height: 200,
              child: EstadoVacio(
                icono: Icons.forum_outlined,
                titulo: 'Aún no hay conversaciones',
              ),
            );
          }
          return ListView(
            shrinkWrap: true,
            children: [
              for (final conv in _c.conversaciones)
                ListTile(
                  selected: conv.id == _c.conversacionId,
                  leading: const Icon(Icons.chat_bubble_outline),
                  title: Text(
                    conv.titulo,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                  subtitle: Text(formatoRelativo(conv.actualizadoEn)),
                  onTap: () {
                    Navigator.pop(contexto);
                    _c.abrir(conv.id);
                  },
                  trailing: IconButton(
                    tooltip: 'Eliminar',
                    icon: const Icon(Icons.delete_outline),
                    onPressed: () => _eliminar(conv),
                  ),
                ),
            ],
          );
        },
      ),
    );
  }

  Future<void> _eliminar(ResumenConversacion conv) async {
    final ok = await confirmar(
      context,
      titulo: 'Eliminar conversación',
      mensaje: 'Se borrará «${conv.titulo}» y sus mensajes.',
      aceptar: 'Eliminar',
      peligroso: true,
    );
    if (!ok) return;
    final mensaje = await _c.eliminar(conv.id);
    if (mounted && mensaje != null) mostrarMensaje(context, mensaje);
  }

  Future<void> _publicacion() => showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    showDragHandle: true,
    builder: (_) =>
        _HojaPublicacion(api: widget.api, proyectoId: widget.proyectoId!),
  );

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Asistente creativo'),
        actions: [
          if (widget.proyectoId != null) ...[
            IconButton(
              tooltip: 'Texto para publicar',
              onPressed: _publicacion,
              icon: const Icon(Icons.campaign_outlined),
            ),
            IconButton(
              tooltip: 'Historial',
              onPressed: _historial,
              icon: const Icon(Icons.history),
            ),
          ],
          IconButton(
            tooltip: 'Nueva conversación',
            onPressed: _c.nueva,
            icon: const Icon(Icons.add_comment_outlined),
          ),
        ],
      ),
      body: ListenableBuilder(
        listenable: _c,
        builder: (context, _) => Column(
          children: [
            Expanded(child: _lista(context)),
            if (_c.error != null)
              MaterialBanner(
                content: Text(_c.error!),
                actions: [
                  TextButton(onPressed: _c.nueva, child: const Text('Nueva')),
                ],
              ),
            _entrada(context),
          ],
        ),
      ),
    );
  }

  Widget _lista(BuildContext context) {
    if (_c.cargando) return const Cargando();
    if (_c.mensajes.isEmpty) {
      return ListView(
        padding: const EdgeInsets.all(24),
        children: [
          const Icon(Icons.auto_awesome, size: 48),
          const SizedBox(height: 12),
          Text(
            widget.proyectoId == null
                ? 'Pregúntale sobre letras, ideas visuales, mezcla o cómo usar TiluchiRecords.'
                : 'Pregúntale sobre letras, ideas visuales o la producción de este proyecto.',
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodyLarge,
          ),
          const SizedBox(height: 16),
          Wrap(
            alignment: WrapAlignment.center,
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final s in _sugerencias)
                ActionChip(label: Text(s), onPressed: () => _enviar(s)),
            ],
          ),
        ],
      );
    }
    return ListView.builder(
      controller: _desplazamiento,
      padding: const EdgeInsets.all(12),
      itemCount: _c.mensajes.length,
      itemBuilder: (context, i) => _Burbuja(
        mensaje: _c.mensajes[i],
        escribiendo: _c.respondiendo && i == _c.mensajes.length - 1,
      ),
    );
  }

  Widget _entrada(BuildContext context) => SafeArea(
    top: false,
    child: Padding(
      padding: const EdgeInsets.fromLTRB(12, 4, 8, 8),
      child: Row(
        children: [
          Expanded(
            child: TextField(
              controller: _texto,
              minLines: 1,
              maxLines: 5,
              maxLength: 4000,
              textInputAction: TextInputAction.send,
              onSubmitted: (_) => _enviar(),
              decoration: const InputDecoration(
                hintText: 'Escribe tu mensaje',
                counterText: '',
              ),
            ),
          ),
          IconButton.filled(
            tooltip: 'Enviar',
            onPressed: _c.respondiendo ? null : _enviar,
            icon: const Icon(Icons.send),
          ),
        ],
      ),
    ),
  );
}

class _Burbuja extends StatelessWidget {
  const _Burbuja({required this.mensaje, required this.escribiendo});

  final MensajeChat mensaje;
  final bool escribiendo;

  @override
  Widget build(BuildContext context) {
    final colores = Theme.of(context).colorScheme;
    final mio = mensaje.deUsuario;
    return Align(
      alignment: mio ? Alignment.centerRight : Alignment.centerLeft,
      child: GestureDetector(
        onLongPress: mensaje.contenido.isEmpty
            ? null
            : () {
                Clipboard.setData(ClipboardData(text: mensaje.contenido));
                mostrarMensaje(context, 'Texto copiado.');
              },
        child: Container(
          margin: const EdgeInsets.symmetric(vertical: 4),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          constraints: BoxConstraints(
            maxWidth: MediaQuery.sizeOf(context).width * 0.82,
          ),
          decoration: BoxDecoration(
            color: mio
                ? colores.primaryContainer
                : colores.surfaceContainerHighest,
            borderRadius: BorderRadius.circular(16),
          ),
          child: mensaje.contenido.isEmpty && escribiendo
              ? const SizedBox(width: 32, child: LinearProgressIndicator())
              : SelectableText(mensaje.contenido),
        ),
      ),
    );
  }
}

class _HojaPublicacion extends StatefulWidget {
  const _HojaPublicacion({required this.api, required this.proyectoId});

  final AsistenteApi api;

  /// `null` = asistente general, sin proyecto.
  final String proyectoId;

  @override
  State<_HojaPublicacion> createState() => _HojaPublicacionState();
}

class _HojaPublicacionState extends State<_HojaPublicacion> {
  final _genero = TextEditingController();
  final _notas = TextEditingController();
  String _plataforma = 'youtube';
  Publicacion? _resultado;
  bool _ocupado = false;

  @override
  void dispose() {
    _genero.dispose();
    _notas.dispose();
    super.dispose();
  }

  Future<void> _generar() async {
    setState(() => _ocupado = true);
    try {
      final r = await widget.api.publicacion(
        widget.proyectoId,
        plataforma: _plataforma,
        genero: _genero.text,
        notas: _notas.text,
      );
      if (mounted) setState(() => _resultado = r);
    } on ErrorApi catch (e) {
      if (mounted) mostrarMensaje(context, e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final r = _resultado;
    return Padding(
      padding: EdgeInsets.fromLTRB(
        16,
        0,
        16,
        16 + MediaQuery.viewInsetsOf(context).bottom,
      ),
      child: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Texto para publicar',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: 8),
            SegmentedButton<String>(
              segments: const [
                ButtonSegment(value: 'youtube', label: Text('YouTube')),
                ButtonSegment(value: 'tiktok', label: Text('TikTok')),
                ButtonSegment(value: 'instagram', label: Text('Instagram')),
              ],
              selected: {_plataforma},
              onSelectionChanged: (s) => setState(() => _plataforma = s.first),
            ),
            TextField(
              controller: _genero,
              maxLength: 80,
              decoration: const InputDecoration(
                labelText: 'Género musical (opcional)',
              ),
            ),
            TextField(
              controller: _notas,
              maxLength: 600,
              maxLines: 3,
              minLines: 1,
              decoration: const InputDecoration(labelText: 'Notas (opcional)'),
            ),
            FilledButton.icon(
              onPressed: _ocupado ? null : _generar,
              icon: const Icon(Icons.auto_awesome),
              label: Text(r == null ? 'Generar' : 'Generar otra vez'),
            ),
            if (_ocupado) const LinearProgressIndicator(),
            if (r != null) ...[
              const SizedBox(height: 16),
              SelectableText(
                r.titulo,
                style: Theme.of(context).textTheme.titleMedium,
              ),
              const SizedBox(height: 8),
              SelectableText(r.descripcion),
              const SizedBox(height: 8),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: [for (final e in r.etiquetas) Chip(label: Text(e))],
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: () {
                        Clipboard.setData(ClipboardData(text: r.textoCompleto));
                        mostrarMensaje(context, 'Texto copiado.');
                      },
                      icon: const Icon(Icons.copy),
                      label: const Text('Copiar'),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: FilledButton.tonalIcon(
                      onPressed: () => SharePlus.instance.share(
                        ShareParams(text: r.textoCompleto, subject: r.titulo),
                      ),
                      icon: const Icon(Icons.share),
                      label: const Text('Compartir'),
                    ),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}
