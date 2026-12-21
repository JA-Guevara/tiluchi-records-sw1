import 'package:flutter/material.dart';

class EstadoVacio extends StatelessWidget {
  const EstadoVacio({
    super.key,
    required this.icono,
    required this.titulo,
    this.detalle,
    this.accion,
  });

  final IconData icono;
  final String titulo;
  final String? detalle;
  final Widget? accion;

  @override
  Widget build(BuildContext context) {
    final tema = Theme.of(context);
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              padding: const EdgeInsets.all(22),
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: tema.colorScheme.primary.withValues(alpha: 0.12),
                border: Border.all(
                  color: tema.colorScheme.primary.withValues(alpha: 0.35),
                ),
              ),
              child: Icon(icono, size: 44, color: tema.colorScheme.primary),
            ),
            const SizedBox(height: 16),
            Text(
              titulo,
              style: tema.textTheme.titleMedium,
              textAlign: TextAlign.center,
            ),
            if (detalle != null) ...[
              const SizedBox(height: 8),
              Text(
                detalle!,
                style: tema.textTheme.bodyMedium?.copyWith(
                  color: tema.colorScheme.onSurfaceVariant,
                ),
                textAlign: TextAlign.center,
              ),
            ],
            if (accion != null) ...[const SizedBox(height: 20), accion!],
          ],
        ),
      ),
    );
  }
}

class VistaError extends StatelessWidget {
  const VistaError({
    super.key,
    required this.mensaje,
    required this.alReintentar,
  });

  final String mensaje;
  final VoidCallback alReintentar;

  @override
  Widget build(BuildContext context) => EstadoVacio(
    icono: Icons.cloud_off_outlined,
    titulo: 'Algo salió mal',
    detalle: mensaje,
    accion: FilledButton.icon(
      onPressed: alReintentar,
      icon: const Icon(Icons.refresh),
      label: const Text('Reintentar'),
    ),
  );
}

class Cargando extends StatelessWidget {
  const Cargando({super.key});

  @override
  Widget build(BuildContext context) =>
      const Center(child: CircularProgressIndicator());
}

/// UI-03: esqueletos de carga con la forma de tarjetas (respeta reducir movimiento).
class EsqueletoLista extends StatelessWidget {
  const EsqueletoLista({super.key, this.filas = 3});

  final int filas;

  @override
  Widget build(BuildContext context) {
    final base = Theme.of(context).colorScheme.surfaceContainerHighest;
    return Semantics(
      label: 'Cargando contenido',
      child: ListView.separated(
        padding: const EdgeInsets.all(16),
        itemCount: filas,
        separatorBuilder: (_, _) => const SizedBox(height: 12),
        itemBuilder: (_, _) => Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(16),
            color: base.withValues(alpha: 0.45),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                height: 14,
                width: 140,
                decoration: BoxDecoration(
                  color: base,
                  borderRadius: BorderRadius.circular(8),
                ),
              ),
              const SizedBox(height: 10),
              Container(
                height: 11,
                width: double.infinity,
                decoration: BoxDecoration(
                  color: base.withValues(alpha: 0.7),
                  borderRadius: BorderRadius.circular(8),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

void mostrarMensaje(BuildContext context, String texto) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(content: Text(texto)));
}

Future<bool> confirmar(
  BuildContext context, {
  required String titulo,
  required String mensaje,
  List<String>? detalles,
  String? palabraConfirmacion,
  String aceptar = 'Aceptar',
  bool peligroso = false,
}) async {
  final ctrl = TextEditingController();
  final resultado = await showDialog<bool>(
    context: context,
    builder: (contexto) => StatefulBuilder(
      builder: (contexto, setEstado) {
        final habilitado =
            palabraConfirmacion == null ||
            ctrl.text.trim().toUpperCase() ==
                palabraConfirmacion.trim().toUpperCase();
        return AlertDialog(
          title: Text(titulo),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(mensaje),
              if (detalles != null && detalles.isNotEmpty) ...[
                const SizedBox(height: 12),
                for (final d in detalles)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 4),
                    child: Text(
                      '• $d',
                      style: Theme.of(contexto).textTheme.bodySmall,
                    ),
                  ),
              ],
              if (palabraConfirmacion != null) ...[
                const SizedBox(height: 12),
                TextField(
                  controller: ctrl,
                  onChanged: (_) => setEstado(() {}),
                  decoration: InputDecoration(
                    labelText: 'Escribe $palabraConfirmacion para confirmar',
                  ),
                ),
              ],
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(contexto, false),
              child: const Text('Cancelar'),
            ),
            FilledButton(
              style: peligroso
                  ? FilledButton.styleFrom(
                      backgroundColor: Theme.of(contexto).colorScheme.error,
                    )
                  : null,
              onPressed: habilitado
                  ? () => Navigator.pop(contexto, true)
                  : null,
              child: Text(aceptar),
            ),
          ],
        );
      },
    ),
  );
  ctrl.dispose();
  return resultado ?? false;
}

/// Hace aparecer un elemento de una lista con un leve desplazamiento,
/// escalonado según su posición.
class Aparecer extends StatelessWidget {
  const Aparecer({super.key, required this.indice, required this.child});

  final int indice;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final retraso = (indice.clamp(0, 8)) * 40;
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: Duration(milliseconds: 320 + retraso),
      curve: Curves.easeOutCubic,
      builder: (context, t, hijo) => Opacity(
        opacity: t,
        child: Transform.translate(
          offset: Offset(0, 12 * (1 - t)),
          child: hijo,
        ),
      ),
      child: child,
    );
  }
}
