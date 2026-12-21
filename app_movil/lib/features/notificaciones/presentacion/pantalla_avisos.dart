import 'package:flutter/material.dart';

import '../../../compartido/formato.dart';
import '../../../compartido/rutas.dart';
import '../../../compartido/widgets/estados.dart';
import '../dominio/aviso.dart';
import 'notificaciones_controlador.dart';

/// MRF-15 y MRF-16: bandeja de avisos y preferencias por tipo de evento.
class PantallaAvisos extends StatefulWidget {
  const PantallaAvisos({super.key, required this.controlador});

  final NotificacionesControlador controlador;

  @override
  State<PantallaAvisos> createState() => _PantallaAvisosState();
}

class _PantallaAvisosState extends State<PantallaAvisos> {
  bool? _activos;

  @override
  void initState() {
    super.initState();
    widget.controlador.avisosActivos().then((v) {
      if (mounted) setState(() => _activos = v);
    });
    widget.controlador.cargarPreferencias();
  }

  Future<void> _activar() async {
    final ok = await widget.controlador.activarAvisos();
    if (!mounted) return;
    setState(() => _activos = ok);
    mostrarMensaje(
      context,
      ok
          ? (widget.controlador.pushRegistrado
                ? 'Listo. Recibirás avisos push incluso con la app cerrada.'
                : 'Listo. Te avisaremos mientras la app esté abierta.')
          : 'No se concedió el permiso. Puedes activarlo en Ajustes.',
    );
  }

  Future<void> _abrir(Aviso aviso) async {
    await widget.controlador.marcarLeido(aviso);
    if (!mounted) return;
    final procesoId = aviso.procesoId ?? procesoIdDesdeEnlace(aviso.enlace);
    if (procesoId == null || procesoId.isEmpty) return;
    await Navigator.pushNamed(
      context,
      Rutas.proceso,
      arguments: ArgsProceso(procesoId),
    );
  }

  Future<void> _abrirPreferencias() async {
    final c = widget.controlador;
    if (c.preferencias == null) {
      await c.cargarPreferencias();
    }
    if (!mounted) return;
    await showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (ctx) => ListenableBuilder(
        listenable: c,
        builder: (ctx, _) {
          final pref = c.preferencias;
          if (pref == null) {
            return const SizedBox(height: 180, child: Cargando());
          }
          return SafeArea(
            child: ListView(
              shrinkWrap: true,
              padding: const EdgeInsets.fromLTRB(16, 0, 16, 20),
              children: [
                Text(
                  'Preferencias de avisos',
                  style: Theme.of(ctx).textTheme.titleMedium,
                ),
                const SizedBox(height: 4),
                Text(
                  c.pushRegistrado
                      ? 'Push FCM activo en este dispositivo (llega incluso con la app cerrada).'
                      : (c.pushDisponible
                            ? 'Push FCM disponible: activa los permisos para recibir avisos con la app cerrada.'
                            : 'Modo bandeja local: los avisos se consultan mientras la app está abierta.'),
                  style: Theme.of(ctx).textTheme.bodySmall,
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Notificaciones push'),
                  subtitle: const Text('Activa o pausa avisos fuera de la app'),
                  value: pref.pushHabilitado,
                  onChanged: (v) =>
                      c.guardarPreferencias(pref.copiar(pushHabilitado: v)),
                ),
                const Divider(),
                for (final tipo in pref.tiposDisponibles)
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: Text(etiquetaTipoAviso(tipo)),
                    value: !pref.tiposSilenciados.contains(tipo),
                    onChanged: (activo) {
                      final conjunto = {...pref.tiposSilenciados};
                      if (activo) {
                        conjunto.remove(tipo);
                      } else {
                        conjunto.add(tipo);
                      }
                      c.guardarPreferencias(
                        pref.copiar(tiposSilenciados: conjunto),
                      );
                    },
                  ),
                const SizedBox(height: 8),
                OutlinedButton.icon(
                  onPressed: () async {
                    final ok = await c.enviarPrueba();
                    if (ctx.mounted) Navigator.pop(ctx);
                    if (!mounted) return;
                    mostrarMensaje(
                      context,
                      ok
                          ? 'Aviso de prueba enviado a tu bandeja.'
                          : (c.error ??
                                'No se pudo enviar el aviso de prueba.'),
                    );
                  },
                  icon: const Icon(Icons.notifications_active_outlined),
                  label: const Text('Enviar aviso de prueba'),
                ),
              ],
            ),
          );
        },
      ),
    );
  }

  IconData _iconoDe(Aviso a) => switch (a.estado ?? a.tipo) {
    'COMPLETED' || 'PROCESO_COMPLETADO' => Icons.check_circle_outline,
    'FAILED' || 'PROCESO_FALLIDO' => Icons.error_outline,
    'WAITING_USER' || 'REVISION_PENDIENTE' => Icons.rate_review_outlined,
    'CONSENTIMIENTO_REVOCADO' => Icons.privacy_tip_outlined,
    'CUENTA_BLOQUEADA' => Icons.lock_outline,
    'PRUEBA' => Icons.notifications_active_outlined,
    _ => Icons.info_outline,
  };

  @override
  Widget build(BuildContext context) {
    final c = widget.controlador;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Avisos'),
        actions: [
          IconButton(
            tooltip: 'Preferencias',
            icon: const Icon(Icons.tune_outlined),
            onPressed: _abrirPreferencias,
          ),
          ListenableBuilder(
            listenable: c,
            builder: (context, _) => TextButton(
              onPressed: c.noLeidos == 0 ? null : c.marcarTodos,
              child: const Text('Marcar todo'),
            ),
          ),
        ],
      ),
      body: ListenableBuilder(
        listenable: c,
        builder: (context, _) {
          final cabecera = <Widget>[
            if (_activos == false)
              Card(
                child: ListTile(
                  leading: const Icon(Icons.notifications_off_outlined),
                  title: const Text('Los avisos del sistema están apagados'),
                  subtitle: const Text(
                    'Actívalos para enterarte cuando termine un proceso.',
                  ),
                  trailing: FilledButton(
                    onPressed: _activar,
                    child: const Text('Activar'),
                  ),
                ),
              ),
          ];
          if (c.cargando && c.avisos.isEmpty) return const Cargando();
          if (c.error != null && c.avisos.isEmpty) {
            return VistaError(mensaje: c.error!, alReintentar: c.cargar);
          }
          return RefreshIndicator(
            onRefresh: c.cargar,
            child: ListView(
              children: [
                ...cabecera,
                if (c.avisos.isEmpty)
                  const SizedBox(
                    height: 360,
                    child: EstadoVacio(
                      icono: Icons.notifications_none,
                      titulo: 'No tienes avisos',
                      detalle: 'Aquí aparecerán tus procesos y alertas.',
                    ),
                  ),
                for (final a in c.avisos)
                  ListTile(
                    leading: Icon(_iconoDe(a)),
                    title: Text(
                      a.titulo,
                      style: a.leido
                          ? null
                          : const TextStyle(fontWeight: FontWeight.bold),
                    ),
                    subtitle: Text(
                      '${a.cuerpo}\n${formatoRelativo(a.creadaEn)}',
                    ),
                    isThreeLine: true,
                    trailing: a.leido
                        ? (a.tieneProceso
                              ? const Icon(Icons.chevron_right)
                              : null)
                        : Icon(
                            Icons.circle,
                            size: 10,
                            color: Theme.of(context).colorScheme.primary,
                          ),
                    onTap: () => _abrir(a),
                  ),
              ],
            ),
          );
        },
      ),
    );
  }
}
