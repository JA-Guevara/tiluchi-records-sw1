import 'package:flutter/material.dart';

import '../../../compartido/formato.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../../../compartido/widgets/estados.dart';
import '../datos/videoclip_api.dart';
import '../dominio/escena.dart';

/// RF-46 a RF-49: planifica un videoclip desde un audio del proyecto.
class PantallaNuevoVideoclip extends StatefulWidget {
  const PantallaNuevoVideoclip({
    super.key,
    required this.api,
    required this.proyectoId,
  });

  final VideoclipApi api;
  final String proyectoId;

  @override
  State<PantallaNuevoVideoclip> createState() => _PantallaNuevoVideoclipState();
}

class _PantallaNuevoVideoclipState extends State<PantallaNuevoVideoclip> {
  final _idea = TextEditingController();
  List<AudioDisponible> _audios = const [];
  List<KaraokeTerminado> _karaokes = const [];
  String? _audio;
  String? _karaoke;
  String _estilo = estilosVisuales.first;
  String _formato = formatosVideo.first;
  String _movimiento = movimientos.first;
  bool _revisarGuion = false;
  bool _revisarImagenes = false;
  List<Escena>? _ideas;
  bool _cargando = true;
  bool _ocupado = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _cargar();
  }

  @override
  void dispose() {
    _idea.dispose();
    super.dispose();
  }

  AudioDisponible? get _audioElegido =>
      _audios.where((a) => a.id == _audio).firstOrNull;

  Future<void> _cargar() async {
    setState(() {
      _cargando = true;
      _error = null;
    });
    try {
      final r = await Future.wait([
        widget.api.audios(widget.proyectoId),
        widget.api.karaokes(widget.proyectoId),
      ]);
      _audios = r[0] as List<AudioDisponible>;
      _karaokes = r[1] as List<KaraokeTerminado>;
      if (_audio == null || !_audios.any((a) => a.id == _audio)) {
        _audio = _audios.firstOrNull?.id;
      }
    } on ErrorApi catch (e) {
      _error = e.mensaje;
    } finally {
      if (mounted) setState(() => _cargando = false);
    }
  }

  Future<void> _subirAudio() async {
    await Navigator.pushNamed(
      context,
      Rutas.subirArchivo,
      arguments: ArgsSubirArchivo(
        widget.proyectoId,
        categoriaSugerida: 'audio',
      ),
    );
    await _cargar();
  }

  Future<void> _pedirIdeas() async {
    final idea = _idea.text.trim();
    if (idea.length < 3) {
      mostrarMensaje(context, 'Escribe primero la idea del videoclip.');
      return;
    }
    setState(() => _ocupado = true);
    try {
      final ideas = await widget.api.ideas(
        widget.proyectoId,
        tematica: idea,
        estilo: _estilo,
      );
      if (!mounted) return;
      final repartidas = distribuirEscenas(ideas, _audioElegido?.duracion);
      setState(() => _ideas = repartidas ?? ideas);
      if (repartidas == null) {
        mostrarMensaje(
          context,
          'No se conoce la duración del audio: las ideas se usarán solo como guía.',
        );
      }
    } on ErrorApi catch (e) {
      if (mounted) mostrarMensaje(context, e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  Future<void> _crear() async {
    final idea = _idea.text.trim();
    if (_audio == null) {
      mostrarMensaje(context, 'Elige un audio.');
      return;
    }
    if (idea.length < 3) {
      mostrarMensaje(context, 'Describe la idea del videoclip.');
      return;
    }
    setState(() => _ocupado = true);
    try {
      final usarIdeas =
          _ideas != null && _ideas!.every((e) => e.fin > e.inicio);
      final procesoId = await widget.api.planificar(
        widget.proyectoId,
        audioActivoId: _audio!,
        idea: idea,
        estilo: _estilo,
        formato: _formato,
        movimiento: _movimiento,
        revisarGuion: _revisarGuion,
        revisarImagenes: _revisarImagenes,
        karaokeProcesoId: _karaoke,
        escenasIniciales: usarIdeas ? _ideas : null,
      );
      if (!mounted) return;
      await Navigator.pushReplacementNamed(
        context,
        Rutas.proceso,
        arguments: ArgsProceso(procesoId),
      );
    } on ErrorApi catch (e) {
      if (mounted) mostrarMensaje(context, e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Nuevo videoclip')),
      body: _cuerpo(context),
    );
  }

  Widget _cuerpo(BuildContext context) {
    if (_cargando && _audios.isEmpty) return const Cargando();
    if (_error != null && _audios.isEmpty) {
      return VistaError(mensaje: _error!, alReintentar: _cargar);
    }
    if (_audios.isEmpty) {
      return EstadoVacio(
        icono: Icons.music_note_outlined,
        titulo: 'Necesitas un audio',
        detalle: 'Sube o graba la canción para crear el videoclip.',
        accion: FilledButton.icon(
          onPressed: _subirAudio,
          icon: const Icon(Icons.upload),
          label: const Text('Subir audio'),
        ),
      );
    }
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        DropdownButtonFormField<String>(
          initialValue: _audio,
          isExpanded: true,
          decoration: const InputDecoration(labelText: 'Canción'),
          items: [
            for (final a in _audios)
              DropdownMenuItem(
                value: a.id,
                child: Text(
                  a.duracion == null
                      ? a.nombre
                      : '${a.nombre} · ${formatoDuracion(a.duracion!)}',
                  overflow: TextOverflow.ellipsis,
                ),
              ),
          ],
          onChanged: _ocupado
              ? null
              : (v) => setState(() {
                  _audio = v;
                  _ideas = null;
                }),
        ),
        const SizedBox(height: 16),
        TextField(
          controller: _idea,
          minLines: 2,
          maxLines: 5,
          maxLength: 2000,
          enabled: !_ocupado,
          decoration: const InputDecoration(
            labelText: 'Idea del videoclip',
            hintText: 'Ej.: un viaje nocturno por Santa Cruz bajo la lluvia',
          ),
        ),
        Text('Estilo visual', style: Theme.of(context).textTheme.labelLarge),
        const SizedBox(height: 8),
        SizedBox(
          height: 86,
          child: ListView.separated(
            scrollDirection: Axis.horizontal,
            itemCount: estilosVisuales.length,
            separatorBuilder: (_, _) => const SizedBox(width: 10),
            itemBuilder: (context, idx) {
              final e = estilosVisuales[idx];
              final activo = _estilo == e;
              final colores = _gradienteEstilo(e);
              return GestureDetector(
                onTap: _ocupado ? null : () => setState(() => _estilo = e),
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 200),
                  width: 124,
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(14),
                    gradient: LinearGradient(
                      colors: colores,
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                    ),
                    border: Border.all(
                      color: activo
                          ? Theme.of(context).colorScheme.primary
                          : Colors.white24,
                      width: activo ? 2.5 : 1,
                    ),
                  ),
                  padding: const EdgeInsets.all(10),
                  alignment: Alignment.bottomLeft,
                  child: Text(
                    _capitalizar(e),
                    style: const TextStyle(
                      color: Colors.white,
                      fontWeight: FontWeight.bold,
                      shadows: [Shadow(color: Colors.black87, blurRadius: 6)],
                    ),
                  ),
                ),
              );
            },
          ),
        ),
        const SizedBox(height: 16),
        Text('Formato', style: Theme.of(context).textTheme.labelLarge),
        const SizedBox(height: 8),
        SegmentedButton<String>(
          segments: const [
            ButtonSegment(
              value: '16:9',
              label: Text('16:9'),
              icon: Icon(Icons.crop_landscape),
            ),
            ButtonSegment(
              value: '9:16',
              label: Text('9:16'),
              icon: Icon(Icons.crop_portrait),
            ),
            ButtonSegment(
              value: '1:1',
              label: Text('1:1'),
              icon: Icon(Icons.crop_square),
            ),
          ],
          selected: {_formato},
          onSelectionChanged: _ocupado
              ? null
              : (s) => setState(() => _formato = s.first),
        ),
        const SizedBox(height: 16),
        DropdownButtonFormField<String>(
          initialValue: _movimiento,
          decoration: const InputDecoration(labelText: 'Movimiento de cámara'),
          items: [
            for (final m in movimientos)
              DropdownMenuItem(value: m, child: Text(nombresMovimiento[m]!)),
          ],
          onChanged: _ocupado ? null : (v) => setState(() => _movimiento = v!),
        ),
        const SizedBox(height: 8),
        if (_karaokes.isNotEmpty)
          DropdownButtonFormField<String?>(
            initialValue: _karaoke,
            decoration: const InputDecoration(
              labelText: 'Subtítulos (opcional)',
            ),
            items: [
              const DropdownMenuItem(
                value: null,
                child: Text('Sin subtítulos'),
              ),
              for (final k in _karaokes)
                DropdownMenuItem(
                  value: k.procesoId,
                  child: Text(
                    k.creadoEn == null
                        ? 'Letra del karaoke'
                        : 'Letra del karaoke del ${formatoFecha(k.creadoEn)}',
                  ),
                ),
            ],
            onChanged: _ocupado ? null : (v) => setState(() => _karaoke = v),
          ),
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: const Text('Revisar el guion antes de generar'),
          value: _revisarGuion,
          onChanged: _ocupado ? null : (v) => setState(() => _revisarGuion = v),
        ),
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: const Text('Revisar las imágenes antes de animar'),
          value: _revisarImagenes,
          onChanged: _ocupado
              ? null
              : (v) => setState(() => _revisarImagenes = v),
        ),
        const Divider(height: 32),
        Row(
          children: [
            Expanded(
              child: Text(
                'Ideas del asistente',
                style: Theme.of(context).textTheme.titleMedium,
              ),
            ),
            TextButton.icon(
              onPressed: _ocupado ? null : _pedirIdeas,
              icon: const Icon(Icons.auto_awesome),
              label: Text(_ideas == null ? 'Sugerir escenas' : 'Otra vez'),
            ),
          ],
        ),
        if (_ideas != null)
          for (final e in _ideas!)
            ListTile(
              contentPadding: EdgeInsets.zero,
              dense: true,
              title: Text(e.titulo),
              subtitle: Text(
                e.descripcion.isEmpty ? e.promptVisual : e.descripcion,
              ),
              trailing: e.fin > e.inicio
                  ? Text(
                      '${formatoDuracion(e.inicio)}–${formatoDuracion(e.fin)}',
                    )
                  : null,
            ),
        if (_ideas != null)
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton(
              onPressed: _ocupado ? null : () => setState(() => _ideas = null),
              child: const Text('Descartar ideas'),
            ),
          ),
        const SizedBox(height: 16),
        FilledButton.icon(
          onPressed: _ocupado ? null : _crear,
          icon: _ocupado
              ? const SizedBox.square(
                  dimension: 18,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : const Icon(Icons.movie_creation_outlined),
          label: const Text('Crear videoclip'),
        ),
      ],
    );
  }

  static String _capitalizar(String s) =>
      s.isEmpty ? s : s[0].toUpperCase() + s.substring(1);

  static List<Color> _gradienteEstilo(String estilo) => switch (estilo) {
    'cinematografico' => const [Color(0xFF0F172A), Color(0xFF065F46)],
    'neon' => const [Color(0xFF09090B), Color(0xFF10B981), Color(0xFFEC4899)],
    'animado' => const [Color(0xFF1D4ED8), Color(0xFF38BDF8)],
    'acuarela' => const [Color(0xFF0D9488), Color(0xFF60A5FA)],
    'cyberpunk' => const [Color(0xFF1E1B4B), Color(0xFF7C3AED)],
    'vintage' => const [Color(0xFF451A03), Color(0xFFB45309)],
    _ => const [Color(0xFF18181B), Color(0xFF52525B)],
  };
}
