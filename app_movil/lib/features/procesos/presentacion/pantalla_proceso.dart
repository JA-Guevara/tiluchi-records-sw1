import 'package:flutter/material.dart';

import '../../../compartido/rutas.dart';
import '../../../compartido/widgets/estados.dart';
import '../datos/procesos_api.dart';
import '../dominio/proceso.dart';
import 'proceso_controlador.dart';

/// MRF-13: avance en vivo, etapas, cancelar y reintentar.
class PantallaProceso extends StatefulWidget {
  const PantallaProceso({
    super.key,
    required this.api,
    required this.procesoId,
  });

  final ProcesosApi api;
  final String procesoId;

  @override
  State<PantallaProceso> createState() => _PantallaProcesoState();
}

class _PantallaProcesoState extends State<PantallaProceso> {
  late final ProcesoControlador _c = ProcesoControlador(
    widget.api,
    widget.procesoId,
  )..iniciar();

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  Future<void> _cancelar() async {
    final ok = await confirmar(
      context,
      titulo: 'Cancelar proceso',
      mensaje: '¿Seguro que quieres cancelarlo?',
      aceptar: 'Cancelar proceso',
      peligroso: true,
    );
    if (!ok) return;
    final mensaje = await _c.cancelar();
    if (mounted && mensaje != null) mostrarMensaje(context, mensaje);
  }

  Future<void> _reintentar() async {
    final mensaje = await _c.reintentar();
    if (mounted && mensaje != null) mostrarMensaje(context, mensaje);
  }

  Future<void> _revisarLetra(Proceso p) async {
    await Navigator.pushNamed(
      context,
      Rutas.revisionLetra,
      arguments: ArgsRevisionLetra(p.proyectoId, p.id),
    );
    await _c.iniciar();
  }

  Future<void> _revisarVideoclip(Proceso p) async {
    await Navigator.pushNamed(
      context,
      Rutas.revisionVideoclip,
      arguments: ArgsRevisionVideoclip(p.proyectoId, p.id),
    );
    await _c.iniciar();
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: _c,
      builder: (context, _) {
        final p = _c.proceso;
        return Scaffold(
          appBar: AppBar(
            title: Text(p?.nombre ?? 'Proceso'),
            actions: [
              if (_c.enVivo)
                const Padding(
                  padding: EdgeInsets.only(right: 16),
                  child: Chip(
                    avatar: Icon(Icons.circle, size: 10, color: Colors.green),
                    label: Text('En vivo'),
                  ),
                ),
            ],
          ),
          body: p == null
              ? (_c.error != null
                    ? VistaError(mensaje: _c.error!, alReintentar: _c.iniciar)
                    : const Cargando())
              : RefreshIndicator(
                  onRefresh: _c.recargar,
                  child: ListView(
                    padding: const EdgeInsets.all(16),
                    children: [
                      _Resumen(proceso: p),
                      const SizedBox(height: 16),
                      if (p.esperaRevisionLetra)
                        Card(
                          color: Theme.of(
                            context,
                          ).colorScheme.tertiaryContainer,
                          child: ListTile(
                            leading: const Icon(Icons.lyrics_outlined),
                            title: const Text(
                              'La letra está lista para revisar',
                            ),
                            subtitle: const Text(
                              'Corrígela y aprueba para continuar con el video.',
                            ),
                            trailing: FilledButton(
                              onPressed: () => _revisarLetra(p),
                              child: const Text('Revisar'),
                            ),
                          ),
                        ),
                      if (p.esperaRevisionVideoclip)
                        Card(
                          color: Theme.of(
                            context,
                          ).colorScheme.tertiaryContainer,
                          child: ListTile(
                            leading: const Icon(Icons.movie_edit),
                            title: const Text(
                              'El videoclip espera tu revisión',
                            ),
                            subtitle: const Text(
                              'Revisa el guion o las imágenes para continuar.',
                            ),
                            trailing: FilledButton(
                              onPressed: () => _revisarVideoclip(p),
                              child: const Text('Revisar'),
                            ),
                          ),
                        ),
                      if (p.estado == EstadoProceso.esperandoUsuario &&
                          !p.esKaraoke &&
                          !p.esVideoclip)
                        const Card(
                          child: ListTile(
                            leading: Icon(Icons.desktop_windows_outlined),
                            title: Text('Espera tu revisión'),
                            subtitle: Text(
                              'Por ahora esta revisión se hace desde la web.',
                            ),
                          ),
                        ),
                      if (p.etapas.isNotEmpty) ...[
                        Text(
                          'Etapas',
                          style: Theme.of(context).textTheme.titleSmall,
                        ),
                        for (final e in p.etapas) _FilaEtapa(etapa: e),
                      ],
                      const SizedBox(height: 24),
                      if (p.puedeCancelar)
                        OutlinedButton.icon(
                          onPressed: _c.ocupado ? null : _cancelar,
                          icon: const Icon(Icons.stop_circle_outlined),
                          label: const Text('Cancelar'),
                        ),
                      if (p.puedeReintentar)
                        FilledButton.icon(
                          onPressed: _c.ocupado ? null : _reintentar,
                          icon: const Icon(Icons.refresh),
                          label: const Text('Reintentar'),
                        ),
                      if (p.estado == EstadoProceso.completado)
                        const Padding(
                          padding: EdgeInsets.only(top: 8),
                          child: Text(
                            'El resultado está en la pestaña Archivos del proyecto.',
                            textAlign: TextAlign.center,
                          ),
                        ),
                    ],
                  ),
                ),
        );
      },
    );
  }
}

class _Resumen extends StatelessWidget {
  const _Resumen({required this.proceso});

  final Proceso proceso;

  @override
  Widget build(BuildContext context) {
    final p = proceso;
    final tema = Theme.of(context);
    final color = switch (p.estado) {
      EstadoProceso.completado => Colors.green,
      EstadoProceso.fallido => tema.colorScheme.error,
      EstadoProceso.esperandoUsuario => tema.colorScheme.tertiary,
      _ => tema.colorScheme.primary,
    };
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(Icons.circle, size: 12, color: color),
                const SizedBox(width: 8),
                Text(p.estado.etiqueta, style: tema.textTheme.titleMedium),
                const Spacer(),
                Text('${p.progreso} %', style: tema.textTheme.titleMedium),
              ],
            ),
            const SizedBox(height: 12),
            LinearProgressIndicator(
              value: p.estado == EstadoProceso.pendiente
                  ? null
                  : p.progreso / 100,
            ),
            const SizedBox(height: 12),
            if (p.etapaActual != null) Text('Etapa: ${p.etapaActual}'),
            if (p.estado == EstadoProceso.pendiente && p.posicionCola != null)
              Text('Posición en la cola: ${p.posicionCola}'),
            if (p.tiempoEstimadoSegundos != null && p.estado.activo)
              Text(
                'Tiempo estimado: ~${(p.tiempoEstimadoSegundos! / 60).ceil()} min',
              ),
            if (p.mensajeError != null) ...[
              const SizedBox(height: 8),
              Text(
                p.mensajeError!,
                style: TextStyle(color: tema.colorScheme.error),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _FilaEtapa extends StatelessWidget {
  const _FilaEtapa({required this.etapa});

  final Etapa etapa;

  @override
  Widget build(BuildContext context) {
    final icono = switch (etapa.estado) {
      EstadoProceso.completado => const Icon(
        Icons.check_circle,
        color: Colors.green,
      ),
      EstadoProceso.procesando => const SizedBox.square(
        dimension: 20,
        child: CircularProgressIndicator(strokeWidth: 2),
      ),
      EstadoProceso.fallido => Icon(
        Icons.error,
        color: Theme.of(context).colorScheme.error,
      ),
      _ => const Icon(Icons.radio_button_unchecked),
    };
    return ListTile(
      contentPadding: EdgeInsets.zero,
      leading: icono,
      title: Text(etapa.nombre),
      subtitle: etapa.mensaje != null ? Text(etapa.mensaje!) : null,
      trailing: etapa.estado == EstadoProceso.procesando
          ? Text('${etapa.progreso} %')
          : null,
    );
  }
}
