import 'dart:io';

import 'package:flutter/foundation.dart';

import '../../../compartido/formato.dart';
import '../../../compartido/red/errores.dart';
import '../datos/archivos_api.dart';
import '../dominio/activo.dart';

enum EtapaSubida { inicial, subiendo, confirmando, lista, error }

/// MRF-06: subir con progreso y reintento si se corta la red.
class SubidaControlador extends ChangeNotifier {
  SubidaControlador(this._api, this.proyectoId, {this.intentosAutomaticos = 3});

  final ArchivosApi _api;
  final String proyectoId;
  final int intentosAutomaticos;

  EtapaSubida _etapa = EtapaSubida.inicial;
  double _avance = 0;
  String? _error;
  File? _archivo;
  String? _nombre;
  String? _tipoMime;
  CategoriaSubida _categoria = CategoriaSubida.audio;
  SubidaFirmada? _firmada;
  Activo? _resultado;

  EtapaSubida get etapa => _etapa;
  double get avance => _avance;
  String? get error => _error;
  String? get nombre => _nombre;
  Activo? get resultado => _resultado;
  bool get ocupado =>
      _etapa == EtapaSubida.subiendo || _etapa == EtapaSubida.confirmando;
  bool get puedeReintentar => _etapa == EtapaSubida.error && _archivo != null;

  /// Valida el archivo elegido. Devuelve el motivo si no se puede subir.
  Future<String?> elegir(
    File archivo,
    String nombre,
    CategoriaSubida categoria, {
    String? tipoMime,
  }) async {
    final mime = normalizarMime(tipoMime, nombre);
    final motivo = validarArchivoSubida(
      categoria,
      mime,
      await archivo.length(),
    );
    if (motivo != null) return motivo;
    _archivo = archivo;
    _nombre = nombre;
    _tipoMime = mime;
    _categoria = categoria;
    _firmada = null;
    _etapa = EtapaSubida.inicial;
    _error = null;
    _avance = 0;
    notifyListeners();
    return null;
  }

  Future<void> subir() async {
    final archivo = _archivo;
    if (archivo == null || ocupado) return;
    _etapa = EtapaSubida.subiendo;
    _error = null;
    notifyListeners();
    try {
      final tamano = await archivo.length();
      var firmada = _firmada;
      if (firmada == null || !firmada.vigente) {
        firmada = await _api.solicitarSubida(
          proyectoId,
          nombreArchivo: _nombre!,
          tipoMime: _tipoMime!,
          tamano: tamano,
          tipoActivo: _categoria.tipoActivo,
        );
        _firmada = firmada;
      }
      await _transferirConReintentos(firmada, archivo);
      _etapa = EtapaSubida.confirmando;
      notifyListeners();
      _resultado = await _api.confirmar(firmada.activoId);
      _etapa = EtapaSubida.lista;
    } on ErrorApi catch (e) {
      _etapa = EtapaSubida.error;
      _error = e.mensaje;
    } finally {
      notifyListeners();
    }
  }

  Future<void> _transferirConReintentos(
    SubidaFirmada firmada,
    File archivo,
  ) async {
    for (var intento = 1; ; intento++) {
      try {
        _avance = 0;
        await _api.transferir(
          firmada,
          archivo,
          _tipoMime!,
          alAvanzar: (a) {
            _avance = a;
            notifyListeners();
          },
        );
        return;
      } on ErrorApi catch (e) {
        if (!e.esSinConexion || intento >= intentosAutomaticos) rethrow;
        await Future<void>.delayed(Duration(seconds: 2 * intento));
      }
    }
  }
}

/// MIME confiable: el que da el sistema si es conocido, si no por extensión.
String normalizarMime(String? tipoMime, String nombre) {
  final limpio = tipoMime?.split(';').first.trim().toLowerCase() ?? '';
  if (limpio.isEmpty || limpio == 'application/octet-stream') {
    return tipoMimeDesdeNombre(nombre);
  }
  return limpio;
}
