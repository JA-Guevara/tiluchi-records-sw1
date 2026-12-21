import 'package:flutter/material.dart';

import '../compartido/rutas.dart';
import '../compartido/sesion/sesion.dart';
import '../compartido/widgets/estados.dart';
import '../features/acceso/presentacion/pantalla_ingreso.dart';
import '../features/acceso/presentacion/pantalla_servidor.dart';
import '../features/notificaciones/dominio/aviso.dart';
import 'dependencias.dart';
import 'pantalla_inicio.dart';
import 'rutas.dart';
import 'tema.dart';

class TiluchiApp extends StatefulWidget {
  const TiluchiApp({super.key, required this.dependencias});

  final Dependencias dependencias;

  @override
  State<TiluchiApp> createState() => _TiluchiAppState();
}

class _TiluchiAppState extends State<TiluchiApp> {
  final _navegador = GlobalKey<NavigatorState>();
  EstadoSesion? _anterior;
  String? _procesoPendiente;

  Dependencias get _d => widget.dependencias;

  @override
  void initState() {
    super.initState();
    _d.sesion.addListener(_alCambiarSesion);
    _arrancar();
  }

  Future<void> _arrancar() async {
    await _d.avisosLocales.iniciar(_abrirProceso);
    await _d.pushFcm.iniciar(
      alRecibirEnPrimerPlano: (push) {
        if (_d.sesion.estado == EstadoSesion.activa) {
          _d.notificacionesControlador.alRecibirPushPrimerPlano(push);
        }
      },
      alAbrirDesdePush: _abrirDesdePush,
      alRenovarToken: (token) async {
        if (_d.sesion.estado == EstadoSesion.activa) {
          await _d.notificacionesControlador.actualizarTokenPush(token);
        }
      },
    );
    await _d.sesion.cargar();
    await _d.accesoControlador.restaurarSesion();
  }

  void _abrirDesdePush(AvisoPushEntrante push) {
    final procesoId = push.procesoIdEfectivo;
    if (procesoId == null || procesoId.isEmpty) return;
    if (_d.sesion.estado != EstadoSesion.activa) {
      _procesoPendiente = procesoId;
      return;
    }
    _abrirProceso(procesoId);
  }

  /// Al tocar un aviso del sistema se abre el proceso (MRF-15).
  void _abrirProceso(String procesoId) {
    if (_d.sesion.estado != EstadoSesion.activa) {
      _procesoPendiente = procesoId;
      return;
    }
    _navegador.currentState?.pushNamed(
      Rutas.proceso,
      arguments: ArgsProceso(procesoId),
    );
  }

  /// Al entrar o salir de la sesión se vuelve a la raíz y se despachan enlaces push pendientes.
  void _alCambiarSesion() {
    final estado = _d.sesion.estado;
    if (_anterior != null && _anterior != estado) {
      _navegador.currentState?.popUntil((r) => r.isFirst);
    }
    _anterior = estado;
    if (estado == EstadoSesion.activa && _procesoPendiente != null) {
      final pendiente = _procesoPendiente!;
      _procesoPendiente = null;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _abrirProceso(pendiente);
      });
    }
  }

  @override
  void dispose() {
    _d.sesion.removeListener(_alCambiarSesion);
    _d.pushFcm.cerrar();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'TiluchiRecords',
      debugShowCheckedModeBanner: false,
      navigatorKey: _navegador,
      theme: temaClaro(),
      darkTheme: temaOscuro(),
      themeMode: ThemeMode.dark,
      onGenerateRoute: (ajustes) => generarRuta(ajustes, _d),
      home: ListenableBuilder(
        listenable: _d.sesion,
        builder: (context, _) => switch (_d.sesion.estado) {
          EstadoSesion.iniciando => const Scaffold(body: Cargando()),
          EstadoSesion.sinServidor => PantallaServidor(
            sesion: _d.sesion,
            api: _d.acceso,
          ),
          EstadoSesion.sinSesion => PantallaIngreso(
            controlador: _d.accesoControlador,
            servidor: _d.sesion.servidor,
          ),
          EstadoSesion.activa => PantallaInicio(dependencias: _d),
        },
      ),
    );
  }
}
