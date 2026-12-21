import 'package:flutter/material.dart';

import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../../../compartido/widgets/estados.dart';
import '../datos/karaoke_api.dart';

/// RF-33: mezclar mi voz grabada con la pista instrumental.
class PantallaMezcla extends StatefulWidget {
  const PantallaMezcla({
    super.key,
    required this.api,
    required this.proyectoId,
  });

  final KaraokeApi api;
  final String proyectoId;

  @override
  State<PantallaMezcla> createState() => _PantallaMezclaState();
}

class _PantallaMezclaState extends State<PantallaMezcla> {
  List<OpcionArchivo> _instrumentales = const [];
  List<OpcionArchivo> _tomas = const [];
  String? _instrumental;
  String? _toma;
  double _voz = 1;
  double _pista = 0.85;
  double _desfase = 0;
  bool _cargando = true;
  bool _ocupado = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _cargar();
  }

  Future<void> _cargar() async {
    setState(() {
      _cargando = true;
      _error = null;
    });
    try {
      final r = await widget.api.pistasParaMezcla(widget.proyectoId);
      _instrumentales = r.instrumentales;
      _tomas = r.tomas;
      if (!_instrumentales.any((a) => a.id == _instrumental)) {
        _instrumental = _instrumentales.firstOrNull?.id;
      }
      if (!_tomas.any((a) => a.id == _toma)) _toma = _tomas.firstOrNull?.id;
    } on ErrorApi catch (e) {
      _error = e.mensaje;
    } finally {
      if (mounted) setState(() => _cargando = false);
    }
  }

  Future<void> _grabarToma() async {
    await Navigator.pushNamed(
      context,
      Rutas.subirArchivo,
      arguments: ArgsSubirArchivo(
        widget.proyectoId,
        categoriaSugerida: 'grabacion',
      ),
    );
    await _cargar();
  }

  Future<void> _mezclar() async {
    setState(() => _ocupado = true);
    try {
      final procesoId = await widget.api.mezclar(
        widget.proyectoId,
        instrumentalId: _instrumental!,
        tomaId: _toma!,
        volumenVoz: _voz,
        volumenPista: _pista,
        desfaseMs: _desfase.round(),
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
      appBar: AppBar(title: const Text('Mezclar mi voz')),
      body: _cuerpo(context),
    );
  }

  Widget _cuerpo(BuildContext context) {
    if (_cargando && _instrumentales.isEmpty && _tomas.isEmpty) {
      return const Cargando();
    }
    if (_error != null) {
      return VistaError(mensaje: _error!, alReintentar: _cargar);
    }
    if (_instrumentales.isEmpty) {
      return const EstadoVacio(
        icono: Icons.graphic_eq,
        titulo: 'Aún no hay pista instrumental',
        detalle:
            'Crea un karaoke o separa la voz de una canción para obtenerla.',
      );
    }
    if (_tomas.isEmpty) {
      return EstadoVacio(
        icono: Icons.mic_none,
        titulo: 'Graba tu voz',
        detalle: 'Graba una toma cantando sobre la pista y luego vuelve aquí.',
        accion: FilledButton.icon(
          onPressed: _grabarToma,
          icon: const Icon(Icons.mic),
          label: const Text('Grabar toma'),
        ),
      );
    }
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        DropdownButtonFormField<String>(
          initialValue: _instrumental,
          isExpanded: true,
          decoration: const InputDecoration(labelText: 'Pista instrumental'),
          items: [
            for (final a in _instrumentales)
              DropdownMenuItem(
                value: a.id,
                child: Text(a.nombre, overflow: TextOverflow.ellipsis),
              ),
          ],
          onChanged: _ocupado ? null : (v) => setState(() => _instrumental = v),
        ),
        const SizedBox(height: 12),
        DropdownButtonFormField<String>(
          initialValue: _toma,
          isExpanded: true,
          decoration: const InputDecoration(labelText: 'Mi toma de voz'),
          items: [
            for (final a in _tomas)
              DropdownMenuItem(
                value: a.id,
                child: Text(a.nombre, overflow: TextOverflow.ellipsis),
              ),
          ],
          onChanged: _ocupado ? null : (v) => setState(() => _toma = v),
        ),
        TextButton.icon(
          onPressed: _ocupado ? null : _grabarToma,
          icon: const Icon(Icons.mic),
          label: const Text('Grabar otra toma'),
        ),
        const SizedBox(height: 8),
        _Deslizador(
          titulo: 'Volumen de mi voz',
          valor: _voz,
          max: 2,
          texto: '${(_voz * 100).round()} %',
          alCambiar: _ocupado ? null : (v) => setState(() => _voz = v),
        ),
        _Deslizador(
          titulo: 'Volumen de la pista',
          valor: _pista,
          max: 2,
          texto: '${(_pista * 100).round()} %',
          alCambiar: _ocupado ? null : (v) => setState(() => _pista = v),
        ),
        _Deslizador(
          titulo: 'Sincronía de la voz',
          valor: _desfase,
          min: -3000,
          max: 3000,
          divisiones: 120,
          texto: '${_desfase.round()} ms',
          ayuda: 'Negativo adelanta tu voz; positivo la retrasa.',
          alCambiar: _ocupado ? null : (v) => setState(() => _desfase = v),
        ),
        const SizedBox(height: 16),
        FilledButton.icon(
          onPressed: _ocupado || _instrumental == null || _toma == null
              ? null
              : _mezclar,
          icon: const Icon(Icons.merge_type),
          label: const Text('Crear mezcla'),
        ),
      ],
    );
  }
}

class _Deslizador extends StatelessWidget {
  const _Deslizador({
    required this.titulo,
    required this.valor,
    required this.texto,
    required this.alCambiar,
    this.min = 0,
    this.max = 1,
    this.divisiones = 40,
    this.ayuda,
  });

  final String titulo;
  final double valor;
  final String texto;
  final ValueChanged<double>? alCambiar;
  final double min;
  final double max;
  final int divisiones;
  final String? ayuda;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Row(
        children: [
          Expanded(child: Text(titulo)),
          Text(texto, style: Theme.of(context).textTheme.labelLarge),
        ],
      ),
      Slider(
        value: valor,
        min: min,
        max: max,
        divisions: divisiones,
        onChanged: alCambiar,
      ),
      if (ayuda != null)
        Text(ayuda!, style: Theme.of(context).textTheme.bodySmall),
    ],
  );
}
