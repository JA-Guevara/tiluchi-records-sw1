import 'package:flutter/foundation.dart';

import '../../../compartido/red/errores.dart';
import '../datos/archivos_api.dart';
import '../dominio/activo.dart';

class ArchivosControlador extends ChangeNotifier {
  ArchivosControlador(this.api, this.proyectoId);

  final ArchivosApi api;
  final String proyectoId;

  List<Activo> _activos = const [];
  bool _cargando = false;
  String? _error;

  List<Activo> get activos => _activos;
  List<Activo> get subidos => _activos.where((a) => !a.generado).toList();
  List<Activo> get resultados => _activos.where((a) => a.generado).toList();
  List<Activo> get audiosListos =>
      _activos.where((a) => a.listo && a.esAudio && !a.generado).toList();
  List<Activo> get videosListos =>
      _activos.where((a) => a.listo && a.esVideo).toList();
  List<Activo> get fotosListas => _activos
      .where(
        (a) =>
            a.listo &&
            (a.tipo == 'FACE_SWAP_SOURCE_IMAGE' ||
                a.tipo == 'PROJECT_COVER_IMAGE'),
      )
      .toList();
  List<Activo> get imagenesListas =>
      _activos.where((a) => a.listo && a.esImagen).toList();
  bool get cargando => _cargando;
  String? get error => _error;

  Future<void> cargar() async {
    _cargando = true;
    _error = null;
    notifyListeners();
    try {
      _activos = await api.listar(proyectoId);
    } on ErrorApi catch (e) {
      _error = e.mensaje;
    } finally {
      _cargando = false;
      notifyListeners();
    }
  }

  Future<void> eliminar(Activo activo) async {
    await api.eliminar(activo.id);
    _activos = _activos.where((a) => a.id != activo.id).toList();
    notifyListeners();
  }

  Future<Activo> importarEnlace({
    required String url,
    String modo = 'audio',
    String? nombre,
  }) async {
    final nuevo = await api.importarEnlace(
      proyectoId,
      url: url,
      modo: modo,
      nombre: nombre,
    );
    _activos = [nuevo, ..._activos];
    notifyListeners();
    return nuevo;
  }

  Future<Activo> cargarMuestra() async {
    final nuevo = await api.cargarMuestra(proyectoId);
    _activos = [nuevo, ..._activos];
    notifyListeners();
    return nuevo;
  }
}
