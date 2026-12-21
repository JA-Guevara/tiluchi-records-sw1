import 'dart:async';

import 'package:flutter/foundation.dart';

import '../../../compartido/cache/cache_local.dart';
import '../../../compartido/red/errores.dart';
import '../datos/proyectos_api.dart';
import '../dominio/proyecto.dart';

class ProyectosControlador extends ChangeNotifier {
  ProyectosControlador(this._api, {AlmacenCacheLocal? cache})
    : _cache = cache ?? const CacheLocalArchivo();

  static const _claveCache = 'proyectos_lista';

  final ProyectosApi _api;
  final AlmacenCacheLocal _cache;
  ProyectosApi get api => _api;
  ResumenPanel? _resumen;
  ResumenPanel? get resumen => _resumen;

  final List<Proyecto> _proyectos = [];
  bool _cargando = false;
  bool _cargandoMas = false;
  bool _hayMas = false;
  bool _desdeCache = false;
  DateTime? _ultimaSincronizacion;
  int _pagina = 1;
  String _busqueda = '';
  String? _error;

  List<Proyecto> get proyectos => List.unmodifiable(_proyectos);
  bool get cargando => _cargando;
  bool get cargandoMas => _cargandoMas;
  bool get hayMas => _hayMas;
  bool get desdeCache => _desdeCache;
  DateTime? get ultimaSincronizacion => _ultimaSincronizacion;
  String? get error => _error;
  String get busqueda => _busqueda;

  Future<void> cargar({String? busqueda}) async {
    if (busqueda != null) _busqueda = busqueda;
    _cargando = true;
    _error = null;
    notifyListeners();

    // MOV-03: mostrar caché inmediata mientras sincroniza con el servidor.
    if (_busqueda.isEmpty && _proyectos.isEmpty) {
      final entrada = await _cache.leer(_claveCache);
      if (entrada != null && entrada.datos is List) {
        final locales = [
          for (final item
              in (entrada.datos! as List).whereType<Map<String, dynamic>>())
            Proyecto.desdeJson(item),
        ];
        if (locales.isNotEmpty) {
          _proyectos
            ..clear()
            ..addAll(locales);
          _desdeCache = true;
          _ultimaSincronizacion = entrada.guardadoEn;
          notifyListeners();
        }
      }
    }

    unawaited(_cargarResumen());
    try {
      final pagina = await _api.listar(busqueda: _busqueda);
      _proyectos
        ..clear()
        ..addAll(pagina.items);
      _pagina = 1;
      _hayMas = pagina.hayMas;
      _desdeCache = false;
      _ultimaSincronizacion = DateTime.now();
      if (_busqueda.isEmpty) {
        unawaited(
          _cache.guardar(_claveCache, [
            for (final p in pagina.items) p.aJson(),
          ]),
        );
      }
    } on ErrorApi catch (e) {
      _error = e.mensaje;
      if (_proyectos.isNotEmpty) _desdeCache = true;
    } finally {
      _cargando = false;
      notifyListeners();
    }
  }

  Future<void> cargarMas() async {
    if (_cargandoMas || !_hayMas) return;
    _cargandoMas = true;
    notifyListeners();
    try {
      final pagina = await _api.listar(
        busqueda: _busqueda,
        pagina: _pagina + 1,
      );
      _proyectos.addAll(pagina.items);
      _pagina = pagina.pagina;
      _hayMas = pagina.hayMas;
    } on ErrorApi catch (e) {
      _error = e.mensaje;
    } finally {
      _cargandoMas = false;
      notifyListeners();
    }
  }

  /// Devuelve el proyecto creado o lanza [ErrorApi].
  Future<Proyecto> crear(String titulo, String? descripcion) async {
    final proyecto = await _api.crear(titulo, descripcion: descripcion);
    _proyectos.insert(0, proyecto);
    notifyListeners();
    return proyecto;
  }

  Future<void> eliminar(Proyecto proyecto) async {
    await _api.eliminar(proyecto.id);
    _proyectos.removeWhere((p) => p.id == proyecto.id);
    notifyListeners();
  }

  /// El resumen es informativo: si falla, la lista sigue funcionando.
  Future<void> _cargarResumen() async {
    try {
      _resumen = await _api.resumen();
      notifyListeners();
    } on ErrorApi {
      // Sin resumen no se muestra la cabecera.
    }
  }

  /// Reemplaza un proyecto editado en la lista.
  void reemplazar(Proyecto proyecto) {
    final i = _proyectos.indexWhere((p) => p.id == proyecto.id);
    if (i >= 0) {
      _proyectos[i] = proyecto;
      notifyListeners();
    }
  }

  void agregar(Proyecto proyecto) {
    _proyectos.insert(0, proyecto);
    notifyListeners();
    unawaited(_cargarResumen());
  }
}
