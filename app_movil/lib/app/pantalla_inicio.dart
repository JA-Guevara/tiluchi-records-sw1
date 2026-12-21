import 'package:flutter/material.dart';

import '../features/asistente/presentacion/burbuja_tiluchi.dart';
import '../features/asistente/presentacion/pantalla_asistente.dart';
import '../features/notificaciones/presentacion/pantalla_avisos.dart';
import '../features/perfil/presentacion/pantalla_perfil.dart';
import '../features/proyectos/presentacion/pantalla_proyectos.dart';
import 'dependencias.dart';

/// Inicio con sesión: proyectos, avisos (con contador) y perfil.
class PantallaInicio extends StatefulWidget {
  const PantallaInicio({super.key, required this.dependencias});

  final Dependencias dependencias;

  @override
  State<PantallaInicio> createState() => _PantallaInicioState();
}

class _PantallaInicioState extends State<PantallaInicio>
    with WidgetsBindingObserver {
  int _indice = 0;

  Dependencias get _d => widget.dependencias;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _d.notificacionesControlador.iniciarConsulta();
    _d.notificacionesControlador.registrarPushSiProcede();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState estado) {
    if (estado == AppLifecycleState.resumed) {
      _d.notificacionesControlador.iniciarConsulta();
    } else if (estado == AppLifecycleState.paused) {
      _d.notificacionesControlador.detenerConsulta();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _d.notificacionesControlador.detenerConsulta();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final avisos = _d.notificacionesControlador;
    final pantallaActual = switch (_indice) {
      0 => 'proyectos',
      2 => 'avisos',
      3 => 'perfil',
      _ => 'asistente',
    };
    return Stack(
      children: [
        Scaffold(
          body: IndexedStack(
            index: _indice,
            children: [
              PantallaProyectos(controlador: _d.proyectosControlador),
              PantallaAsistente(api: _d.asistente),
              PantallaAvisos(controlador: avisos),
              PantallaPerfil(
                api: _d.perfil,
                sesion: _d.sesion,
                alCerrarSesion: _d.cerrarSesion,
              ),
            ],
          ),
          bottomNavigationBar: ListenableBuilder(
            listenable: avisos,
            builder: (context, _) => NavigationBar(
              selectedIndex: _indice,
              onDestinationSelected: (i) => setState(() => _indice = i),
              destinations: [
                const NavigationDestination(
                  icon: Icon(Icons.library_music_outlined),
                  selectedIcon: Icon(Icons.library_music),
                  label: 'Proyectos',
                ),
                const NavigationDestination(
                  icon: Icon(Icons.auto_awesome_outlined),
                  selectedIcon: Icon(Icons.auto_awesome),
                  label: 'Asistente',
                ),
                NavigationDestination(
                  icon: Badge(
                    isLabelVisible: avisos.noLeidos > 0,
                    label: Text('${avisos.noLeidos}'),
                    child: const Icon(Icons.notifications_outlined),
                  ),
                  selectedIcon: const Icon(Icons.notifications),
                  label: 'Avisos',
                ),
                const NavigationDestination(
                  icon: Icon(Icons.person_outline),
                  selectedIcon: Icon(Icons.person),
                  label: 'Perfil',
                ),
              ],
            ),
          ),
        ),
        if (_indice != 1)
          ListenableBuilder(
            listenable: avisos,
            builder: (context, _) => BurbujaTiluchi(
              api: _d.asistente,
              pantalla: pantallaActual,
              conSugerencia: avisos.avisos.any(
                (a) =>
                    !a.leido &&
                    (a.tipo == 'PROCESO_FALLIDO' ||
                        a.tipo == 'REVISION_PENDIENTE'),
              ),
              margenInferior: 84,
            ),
          ),
      ],
    );
  }
}
