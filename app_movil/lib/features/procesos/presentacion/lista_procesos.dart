import 'package:flutter/material.dart';

import '../../../compartido/formato.dart';
import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../../../compartido/widgets/estados.dart';
import '../datos/procesos_api.dart';
import '../dominio/proceso.dart';

class ProcesosProyectoControlador extends ChangeNotifier {
  ProcesosProyectoControlador(this._api, this.proyectoId);

  final ProcesosApi _api;
  final String proyectoId;

  List<Proceso> _procesos = const [];
  EstadoCola? _cola;
  bool _cargando = false;
  String? _error;

  List<Proceso> get procesos => _procesos;
  EstadoCola? get cola => _cola;
  bool get cargando => _cargando;
  String? get error => _error;

  Future<void> cargar() async {
    _cargando = true;
    _error = null;
    notifyListeners();
    try {
      final procesos = await _api.listarDeProyecto(proyectoId);
      procesos.sort(
        (a, b) =>
            (b.creadoEn ?? DateTime(0)).compareTo(a.creadoEn ?? DateTime(0)),
      );
      _procesos = procesos;
      _cola = await _api.estadoCola();
    } on ErrorApi catch (e) {
      _error = e.mensaje;
    } finally {
      _cargando = false;
      notifyListeners();
    }
  }
}

/// MRF-13: procesos del proyecto y estado de la cola.
class ListaProcesos extends StatelessWidget {
  const ListaProcesos({super.key, required this.controlador});

  final ProcesosProyectoControlador controlador;

  @override
  Widget build(BuildContext context) {
    final c = controlador;
    return ListenableBuilder(
      listenable: c,
      builder: (context, _) {
        if (c.cargando && c.procesos.isEmpty) return const Cargando();
        if (c.error != null && c.procesos.isEmpty) {
          return VistaError(mensaje: c.error!, alReintentar: c.cargar);
        }
        final cola = c.cola;
        return RefreshIndicator(
          onRefresh: c.cargar,
          child: ListView(
            padding: const EdgeInsets.only(bottom: 96),
            children: [
              if (cola != null && !cola.iaDisponible)
                Card(
                  color: Theme.of(context).colorScheme.errorContainer,
                  child: ListTile(
                    leading: const Icon(Icons.power_off_outlined),
                    title: const Text('La IA local está apagada'),
                    subtitle: Text(
                      '${cola.detalle} Los procesos esperan en la cola y '
                      'arrancan solos al encenderla.',
                    ),
                  ),
                ),
              if (c.procesos.isEmpty)
                const SizedBox(
                  height: 320,
                  child: EstadoVacio(
                    icono: Icons.auto_awesome_outlined,
                    titulo: 'Sin procesos todavía',
                    detalle: 'Crea un karaoke desde el botón de abajo.',
                  ),
                ),
              for (final p in c.procesos)
                ListTile(
                  leading: _IconoEstado(p.estado),
                  title: Text(p.nombre),
                  subtitle: Text(
                    '${p.estado.etiqueta}'
                    '${p.estado.activo ? ' · ${p.progreso} %' : ''}'
                    ' · ${formatoRelativo(p.creadoEn)}',
                  ),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () async {
                    await Navigator.pushNamed(
                      context,
                      Rutas.proceso,
                      arguments: ArgsProceso(p.id),
                    );
                    await c.cargar();
                  },
                ),
            ],
          ),
        );
      },
    );
  }
}

class _IconoEstado extends StatelessWidget {
  const _IconoEstado(this.estado);

  final EstadoProceso estado;

  @override
  Widget build(BuildContext context) => switch (estado) {
    EstadoProceso.completado => const Icon(
      Icons.check_circle,
      color: Colors.green,
    ),
    EstadoProceso.fallido => Icon(
      Icons.error,
      color: Theme.of(context).colorScheme.error,
    ),
    EstadoProceso.cancelado => const Icon(Icons.cancel_outlined),
    EstadoProceso.esperandoUsuario => Icon(
      Icons.rate_review_outlined,
      color: Theme.of(context).colorScheme.tertiary,
    ),
    EstadoProceso.procesando => const SizedBox.square(
      dimension: 24,
      child: CircularProgressIndicator(strokeWidth: 2.5),
    ),
    _ => const Icon(Icons.schedule),
  };
}
