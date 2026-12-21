import 'dart:async';

import 'package:flutter/foundation.dart';

import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../datos/reemplazo_facial_api.dart';
import '../dominio/reemplazo.dart';

/// MRF-11: consentimiento, análisis de rostros y lanzamiento del reemplazo.
class ReemplazoControlador extends ChangeNotifier {
  ReemplazoControlador(this.api, this.proyectoId, {this.intervaloConsulta});

  final ReemplazoFacialApi api;
  final String proyectoId;
  final Duration? intervaloConsulta;

  bool _cargando = false;
  bool _ocupado = false;
  String? _error;
  String _textoOficial = '';
  List<Consentimiento> _consentimientos = const [];
  List<OpcionArchivo> _videos = const [];
  List<OpcionArchivo> _fotos = const [];
  Map<String, AnalisisRostros> _analisis = const {};
  String? _video;
  String? _analizandoProceso;
  String calidad = 'rapida';

  /// Foto elegida para cada rostro (clave: índice del rostro).
  final Map<int, String> _fotoPorRostro = {};
  bool _cerrado = false;

  bool get cargando => _cargando;
  bool get ocupado => _ocupado;
  String? get error => _error;
  String get textoOficial => _textoOficial;
  List<OpcionArchivo> get videos => _videos;
  List<OpcionArchivo> get fotos => _fotos;
  String? get video => _video;
  bool get analizando => _analizandoProceso != null;
  Consentimiento? get vigente =>
      _consentimientos.where((c) => c.vigente).firstOrNull;
  AnalisisRostros? get analisis => _video == null ? null : _analisis[_video];
  Map<int, String> get fotoPorRostro => Map.unmodifiable(_fotoPorRostro);

  /// Pares listos: rostros con foto. Sin análisis, un rostro por defecto.
  List<ParReemplazo> get pares {
    final rostros = analisis?.rostros ?? const <Rostro>[];
    if (rostros.isEmpty) {
      final foto = _fotoPorRostro[0];
      return foto == null ? const [] : [ParReemplazo(foto, 0, 0)];
    }
    return [
      for (final r in rostros)
        if (_fotoPorRostro[r.indice] != null)
          ParReemplazo(
            _fotoPorRostro[r.indice]!,
            r.frameReferencia,
            r.posicionRostro,
          ),
    ];
  }

  String? get motivoBloqueo => validarReemplazo(
    consentimientoId: vigente?.id,
    videoActivoId: _video,
    pares: pares,
  );

  Future<void> cargar() async {
    _cargando = true;
    _error = null;
    _notificar();
    try {
      final resultados = await Future.wait([
        api.textoOficial(),
        api.consentimientos(proyectoId),
        api.material(proyectoId),
        api.analisisCompletados(proyectoId),
      ]);
      _textoOficial = resultados[0] as String;
      _consentimientos = resultados[1] as List<Consentimiento>;
      final material =
          resultados[2]
              as ({List<OpcionArchivo> videos, List<OpcionArchivo> fotos});
      _videos = material.videos;
      _fotos = material.fotos;
      _analisis = resultados[3] as Map<String, AnalisisRostros>;
      if (_video == null || !_videos.any((v) => v.id == _video)) {
        _video = _videos.firstOrNull?.id;
      }
    } on ErrorApi catch (e) {
      _error = e.mensaje;
    } finally {
      _cargando = false;
      _notificar();
    }
  }

  void elegirVideo(String? id) {
    _video = id;
    _fotoPorRostro.clear();
    _notificar();
  }

  void elegirFoto(int rostro, String? fotoId) {
    if (fotoId == null) {
      _fotoPorRostro.remove(rostro);
    } else {
      _fotoPorRostro[rostro] = fotoId;
    }
    _notificar();
  }

  void elegirCalidad(String valor) {
    calidad = valor;
    _notificar();
  }

  Future<String?> registrarConsentimiento() => _accion(() async {
    final c = await api.registrarConsentimiento(proyectoId, _textoOficial);
    _consentimientos = [c, ..._consentimientos];
    return 'Consentimiento registrado.';
  });

  Future<String?> revocar() => _accion(() async {
    final c = vigente;
    if (c == null) return null;
    final mensaje = await api.revocar(proyectoId, c.id);
    await cargar();
    return mensaje;
  });

  /// Lanza el análisis y lo sigue hasta que termina.
  Future<String?> analizar() async {
    final video = _video;
    if (video == null) return 'Elige un video.';
    try {
      _analizandoProceso = await api.analizar(proyectoId, video);
      _notificar();
      return await _seguirAnalisis(video);
    } on ErrorApi catch (e) {
      return e.mensaje;
    } finally {
      _analizandoProceso = null;
      _notificar();
    }
  }

  Future<String?> _seguirAnalisis(String video) async {
    final espera = intervaloConsulta ?? const Duration(seconds: 3);
    while (!_cerrado && _analizandoProceso != null) {
      final estado = await api.estadoProceso(_analizandoProceso!);
      switch (estado.estado) {
        case 'COMPLETED':
          final a = AnalisisRostros.desdeResultado(estado.resultado);
          if (a != null) _analisis = {..._analisis, a.videoActivoId: a};
          _fotoPorRostro.clear();
          return a == null || a.rostros.isEmpty
              ? 'No se detectaron rostros en el video.'
              : 'Se detectaron ${a.rostros.length} rostro(s).';
        case 'FAILED' || 'CANCELLED':
          return estado.error ?? 'El análisis no terminó.';
      }
      await Future<void>.delayed(espera);
    }
    return null;
  }

  Future<String> vistaPrevia() => api.vistaPrevia(
    proyectoId: proyectoId,
    videoActivoId: _video!,
    consentimientoId: vigente!.id,
    par: pares.first,
    calidad: calidad,
  );

  Future<String> reemplazar() => api.reemplazar(
    proyectoId: proyectoId,
    videoActivoId: _video!,
    consentimientoId: vigente!.id,
    pares: pares,
    calidad: calidad,
  );

  Future<String?> _accion(Future<String?> Function() hacer) async {
    _ocupado = true;
    _notificar();
    try {
      return await hacer();
    } on ErrorApi catch (e) {
      return e.mensaje;
    } finally {
      _ocupado = false;
      _notificar();
    }
  }

  void _notificar() {
    if (!_cerrado) notifyListeners();
  }

  @override
  void dispose() {
    _cerrado = true;
    super.dispose();
  }
}
