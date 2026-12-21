/// Plantillas visuales puras para el estudio de karaoke (KAR-03).
/// Dart puro: sin dependencias de Flutter ni de red.
class PlantillaKaraoke {
  const PlantillaKaraoke({
    required this.id,
    required this.nombre,
    required this.descripcion,
    required this.fuente,
    required this.tamanoFuente,
    required this.colorPrimario,
    required this.colorSecundario,
    required this.colorContorno,
    required this.colorFondo,
    required this.posicion,
    required this.cuentaRegresiva,
  });

  final String id;
  final String nombre;
  final String descripcion;
  final String fuente;
  final int tamanoFuente;
  final String colorPrimario;
  final String colorSecundario;
  final String colorContorno;
  final String colorFondo;
  final String posicion;
  final bool cuentaRegresiva;

  /// Convierte la plantilla al objeto `estilo` aceptado por `POST /karaoke`.
  Map<String, Object?> aEstiloJson() => {
    'fuente': fuente,
    'tamano_fuente': tamanoFuente,
    'color_primario': colorPrimario,
    'color_secundario': colorSecundario,
    'color_contorno': colorContorno,
    'posicion': posicion,
    'resaltado_por_palabra': true,
    'cuenta_regresiva': cuentaRegresiva,
    'tipo_fondo': 'color',
    'color_fondo': colorFondo,
    'fondo_activo_id': null,
    'mostrar_traduccion': false,
  };
}

const plantillasKaraoke = <PlantillaKaraoke>[
  PlantillaKaraoke(
    id: 'clasico',
    nombre: 'Clásico',
    descripcion: 'Dorado vibrante sobre azul noche.',
    fuente: 'Arial',
    tamanoFuente: 44,
    colorPrimario: '#FFD700',
    colorSecundario: '#FFFFFF',
    colorContorno: '#000000',
    colorFondo: '#0F172A',
    posicion: 'inferior',
    cuentaRegresiva: true,
  ),
  PlantillaKaraoke(
    id: 'neon',
    nombre: 'Neón',
    descripcion: 'Verde estudio luminoso en el centro.',
    fuente: 'Verdana',
    tamanoFuente: 48,
    colorPrimario: '#34D399',
    colorSecundario: '#E2E8F0',
    colorContorno: '#022C22',
    colorFondo: '#06170F',
    posicion: 'centro',
    cuentaRegresiva: true,
  ),
  PlantillaKaraoke(
    id: 'minimal',
    nombre: 'Minimal',
    descripcion: 'Blanco limpio y sobrio, sin cuenta regresiva.',
    fuente: 'Helvetica',
    tamanoFuente: 40,
    colorPrimario: '#F8FAFC',
    colorSecundario: '#94A3B8',
    colorContorno: '#09090B',
    colorFondo: '#111614',
    posicion: 'inferior',
    cuentaRegresiva: false,
  ),
];

PlantillaKaraoke plantillaKaraokePorId(String id) {
  for (final p in plantillasKaraoke) {
    if (p.id == id) return p;
  }
  return plantillasKaraoke.first;
}
