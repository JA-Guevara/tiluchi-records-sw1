import 'package:flutter/material.dart';

import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../../../compartido/widgets/estados.dart';
import '../datos/karaoke_api.dart';
import '../dominio/plantilla_karaoke.dart';

/// MRF-09 + KAR-03: lanzar karaoke con selección de estilo y vista previa.
class PantallaNuevoKaraoke extends StatefulWidget {
  const PantallaNuevoKaraoke({
    super.key,
    required this.api,
    required this.proyectoId,
    required this.audios,
  });

  final KaraokeApi api;
  final String proyectoId;
  final List<OpcionArchivo> audios;

  @override
  State<PantallaNuevoKaraoke> createState() => _PantallaNuevoKaraokeState();
}

class _PantallaNuevoKaraokeState extends State<PantallaNuevoKaraoke> {
  late String? _audio = widget.audios.isEmpty ? null : widget.audios.first.id;
  String _calidad = 'alta';
  String _idioma = 'es';
  String _plantillaId = plantillasKaraoke.first.id;
  bool _revisar = false;
  bool _soloSeparar = false;
  double _vozGuia = 0;
  bool _enviando = false;

  static const _idiomas = {
    'es': 'Español',
    'en': 'Inglés',
    'pt': 'Portugués',
    '': 'Detectar automáticamente',
  };

  PlantillaKaraoke get _plantilla => plantillaKaraokePorId(_plantillaId);

  Future<void> _crear() async {
    final audio = _audio;
    if (audio == null) return;
    setState(() => _enviando = true);
    try {
      final procesoId = _soloSeparar
          ? await widget.api.separar(
              widget.proyectoId,
              audioActivoId: audio,
              calidad: _calidad,
            )
          : await widget.api.crear(
              widget.proyectoId,
              audioActivoId: audio,
              calidad: _calidad,
              idioma: _idioma.isEmpty ? null : _idioma,
              pausarRevisionLetra: _revisar,
              volumenVozGuia: _vozGuia,
              estilo: _plantilla.aEstiloJson(),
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
      if (mounted) setState(() => _enviando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (widget.audios.isEmpty) {
      return Scaffold(
        appBar: AppBar(title: const Text('Nuevo karaoke')),
        body: const EstadoVacio(
          icono: Icons.music_off_outlined,
          titulo: 'No hay audios en este proyecto',
          detalle: 'Sube primero un audio desde la pestaña Archivos.',
        ),
      );
    }
    return Scaffold(
      appBar: AppBar(title: const Text('Nuevo karaoke')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          DropdownButtonFormField<String>(
            initialValue: _audio,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Canción'),
            items: [
              for (final a in widget.audios)
                DropdownMenuItem(
                  value: a.id,
                  child: Text(a.nombre, overflow: TextOverflow.ellipsis),
                ),
            ],
            onChanged: (v) => setState(() => _audio = v),
          ),
          const SizedBox(height: 16),
          SegmentedButton<bool>(
            segments: const [
              ButtonSegment(value: false, label: Text('Karaoke completo')),
              ButtonSegment(value: true, label: Text('Solo separar')),
            ],
            selected: {_soloSeparar},
            onSelectionChanged: (s) => setState(() => _soloSeparar = s.first),
          ),
          const SizedBox(height: 16),
          Text(
            'Calidad de separación',
            style: Theme.of(context).textTheme.titleSmall,
          ),
          RadioGroup<String>(
            groupValue: _calidad,
            onChanged: (v) => setState(() => _calidad = v ?? 'alta'),
            child: const Column(
              children: [
                RadioListTile(
                  value: 'alta',
                  title: Text('Máxima calidad (más lento)'),
                  subtitle: Text(
                    'Separa voz e instrumental con mayor limpieza.',
                  ),
                ),
                RadioListTile(
                  value: 'rapida',
                  title: Text('Rápido'),
                  subtitle: Text('Ideal para pruebas rápidas.'),
                ),
              ],
            ),
          ),
          if (!_soloSeparar) ...[
            const SizedBox(height: 8),
            DropdownButtonFormField<String>(
              initialValue: _idioma,
              decoration: const InputDecoration(
                labelText: 'Idioma de la letra',
              ),
              items: [
                for (final e in _idiomas.entries)
                  DropdownMenuItem(value: e.key, child: Text(e.value)),
              ],
              onChanged: (v) => setState(() => _idioma = v ?? ''),
            ),
            const SizedBox(height: 16),
            Text(
              'Estilo de subtítulos',
              style: Theme.of(context).textTheme.titleSmall,
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final p in plantillasKaraoke)
                  ChoiceChip(
                    label: Text(p.nombre),
                    selected: _plantillaId == p.id,
                    onSelected: (_) => setState(() => _plantillaId = p.id),
                  ),
              ],
            ),
            const SizedBox(height: 8),
            _VistaPreviaKaraokeMovil(plantilla: _plantilla),
            const SizedBox(height: 8),
            SwitchListTile(
              value: _revisar,
              onChanged: (v) => setState(() => _revisar = v),
              title: const Text('Pausar para revisar la letra (opcional)'),
              subtitle: const Text(
                'Si está apagado, genera el karaoke automáticamente de principio a fin.',
              ),
            ),
            ListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('Voz guía'),
              subtitle: Slider(
                value: _vozGuia,
                divisions: 10,
                label: '${(_vozGuia * 100).round()} %',
                onChanged: (v) => setState(() => _vozGuia = v),
              ),
              trailing: Text('${(_vozGuia * 100).round()} %'),
            ),
          ],
          const SizedBox(height: 24),
          FilledButton.icon(
            onPressed: _enviando || _audio == null ? null : _crear,
            icon: const Icon(Icons.mic_external_on),
            label: Text(_soloSeparar ? 'Separar' : 'Crear karaoke'),
          ),
          const SizedBox(height: 8),
          Text(
            'El proceso corre en la PC con la IA local. Puedes cerrar la app: '
            'verás el aviso en la bandeja cuando termine.',
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ),
    );
  }
}

Color _colorDesdeHex(String hex) {
  final limpio = hex.replaceFirst('#', '');
  final valor = int.tryParse(limpio, radix: 16) ?? 0x0F172A;
  return Color(0xFF000000 | valor);
}

class _VistaPreviaKaraokeMovil extends StatelessWidget {
  const _VistaPreviaKaraokeMovil({required this.plantilla});

  final PlantillaKaraoke plantilla;

  @override
  Widget build(BuildContext context) {
    final alineacion = switch (plantilla.posicion) {
      'superior' => Alignment.topCenter,
      'centro' => Alignment.center,
      _ => Alignment.bottomCenter,
    };
    final fondo = _colorDesdeHex(plantilla.colorFondo);
    final primario = _colorDesdeHex(plantilla.colorPrimario);
    final secundario = _colorDesdeHex(plantilla.colorSecundario);
    final contorno = _colorDesdeHex(plantilla.colorContorno);

    return Semantics(
      label:
          'Vista previa del estilo ${plantilla.nombre}: ${plantilla.descripcion}',
      child: AspectRatio(
        aspectRatio: 16 / 9,
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 220),
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: fondo,
            borderRadius: BorderRadius.circular(14),
            border: Border.all(
              color: Theme.of(context).colorScheme.outlineVariant,
            ),
          ),
          child: Stack(
            children: [
              Positioned(
                top: 0,
                left: 0,
                child: Text(
                  'Vista previa · ${plantilla.nombre}',
                  style: TextStyle(
                    fontSize: 11,
                    color: secundario.withValues(alpha: 0.75),
                  ),
                ),
              ),
              if (plantilla.cuentaRegresiva)
                Positioned(
                  top: 0,
                  right: 0,
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 6,
                      vertical: 2,
                    ),
                    decoration: BoxDecoration(
                      color: primario.withValues(alpha: 0.18),
                      borderRadius: BorderRadius.circular(999),
                    ),
                    child: Text(
                      '3 · 2 · 1',
                      style: TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.w700,
                        color: primario,
                      ),
                    ),
                  ),
                ),
              Align(
                alignment: alineacion,
                child: Padding(
                  padding: const EdgeInsets.symmetric(vertical: 10),
                  child: RichText(
                    textAlign: TextAlign.center,
                    text: TextSpan(
                      style: TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.w800,
                        shadows: [
                          Shadow(
                            color: contorno,
                            blurRadius: 4,
                            offset: const Offset(0, 1.5),
                          ),
                        ],
                      ),
                      children: [
                        TextSpan(
                          text: 'Canta fuerte ',
                          style: TextStyle(color: primario),
                        ),
                        TextSpan(
                          text: 'tu canción',
                          style: TextStyle(color: secundario),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
