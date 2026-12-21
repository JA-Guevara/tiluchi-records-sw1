import '../../../compartido/formato.dart';

class Proyecto {
  const Proyecto({
    required this.id,
    required this.titulo,
    this.descripcion,
    this.portadaActivoId,
    this.creadoEn,
    this.actualizadoEn,
  });

  final String id;
  final String titulo;
  final String? descripcion;
  final String? portadaActivoId;
  final DateTime? creadoEn;
  final DateTime? actualizadoEn;

  factory Proyecto.desdeJson(Map<String, dynamic> json) => Proyecto(
    id: json['id'] as String,
    titulo: json['titulo'] as String,
    descripcion: json['descripcion'] as String?,
    portadaActivoId: json['portada_activo_id'] as String?,
    creadoEn: fechaDesdeJson(json['creado_en']),
    actualizadoEn: fechaDesdeJson(json['actualizado_en']),
  );

  Map<String, Object?> aJson() => {
    'id': id,
    'titulo': titulo,
    'descripcion': descripcion,
    'portada_activo_id': portadaActivoId,
    'creado_en': creadoEn?.toIso8601String(),
    'actualizado_en': actualizadoEn?.toIso8601String(),
  };
}

class PaginaProyectos {
  const PaginaProyectos(this.items, this.total, this.pagina, this.tamano);

  final List<Proyecto> items;
  final int total;
  final int pagina;
  final int tamano;

  bool get hayMas => pagina * tamano < total;

  factory PaginaProyectos.desdeJson(Map<String, dynamic> json) =>
      PaginaProyectos(
        [
          for (final item in (json['items'] as List<dynamic>))
            Proyecto.desdeJson(item as Map<String, dynamic>),
        ],
        json['total'] as int,
        json['pagina'] as int,
        json['tamano'] as int,
      );
}

String? validarTituloProyecto(String? valor) {
  final texto = valor?.trim() ?? '';
  if (texto.isEmpty) return 'Ponle un nombre al proyecto.';
  if (texto.length > 150) return 'El nombre no puede superar 150 caracteres.';
  return null;
}

/// Cifras del panel (`GET /panel/resumen`).
class ResumenPanel {
  const ResumenPanel({
    required this.totalProyectos,
    required this.totalActivos,
    required this.procesosActivos,
    required this.procesosCompletados,
  });

  final int totalProyectos;
  final int totalActivos;
  final int procesosActivos;
  final int procesosCompletados;

  factory ResumenPanel.desdeJson(Map<String, dynamic> json) => ResumenPanel(
    totalProyectos: (json['total_proyectos'] as num?)?.toInt() ?? 0,
    totalActivos: (json['total_activos'] as num?)?.toInt() ?? 0,
    procesosActivos: (json['procesos_activos'] as num?)?.toInt() ?? 0,
    procesosCompletados: (json['procesos_completados'] as num?)?.toInt() ?? 0,
  );
}
