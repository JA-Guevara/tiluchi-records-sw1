import 'package:flutter/material.dart';

/// Fondo de las pantallas de acceso: negro con un halo del color principal.
class FondoMarca extends StatelessWidget {
  const FondoMarca({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    final esquema = Theme.of(context).colorScheme;
    return DecoratedBox(
      decoration: BoxDecoration(
        color: Theme.of(context).scaffoldBackgroundColor,
        gradient: RadialGradient(
          center: const Alignment(0, -1.1),
          radius: 1.2,
          colors: [
            esquema.primary.withValues(alpha: 0.22),
            Theme.of(context).scaffoldBackgroundColor,
          ],
        ),
      ),
      child: child,
    );
  }
}

/// Logo con halo y nombre de la marca, con una entrada animada suave.
class EncabezadoMarca extends StatelessWidget {
  const EncabezadoMarca({super.key, this.subtitulo, this.tamano = 88});

  final String? subtitulo;
  final double tamano;

  @override
  Widget build(BuildContext context) {
    final esquema = Theme.of(context).colorScheme;
    final textos = Theme.of(context).textTheme;
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: const Duration(milliseconds: 600),
      curve: Curves.easeOutCubic,
      builder: (context, t, hijo) => Opacity(
        opacity: t,
        child: Transform.translate(
          offset: Offset(0, 16 * (1 - t)),
          child: hijo,
        ),
      ),
      child: Column(
        children: [
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: esquema.surfaceContainerHigh,
              border: Border.all(color: esquema.primary.withValues(alpha: 0.5)),
              boxShadow: [
                BoxShadow(
                  color: esquema.primary.withValues(alpha: 0.35),
                  blurRadius: 32,
                  spreadRadius: 2,
                ),
              ],
            ),
            child: Image.asset(
              'assets/logo.png',
              height: tamano,
              width: tamano,
            ),
          ),
          const SizedBox(height: 16),
          RichText(
            text: TextSpan(
              style: textos.headlineSmall?.copyWith(color: esquema.onSurface),
              children: [
                const TextSpan(text: 'Tiluchi'),
                TextSpan(
                  text: 'Records',
                  style: TextStyle(color: esquema.primary),
                ),
              ],
            ),
          ),
          if (subtitulo != null) ...[
            const SizedBox(height: 6),
            Text(
              subtitulo!,
              textAlign: TextAlign.center,
              style: textos.bodyMedium?.copyWith(
                color: esquema.onSurfaceVariant,
              ),
            ),
          ],
        ],
      ),
    );
  }
}

/// Tarjeta con el degradado del color principal (cabeceras destacadas).
class TarjetaDestacada extends StatelessWidget {
  const TarjetaDestacada({super.key, required this.child, this.margen});

  final Widget child;
  final EdgeInsetsGeometry? margen;

  @override
  Widget build(BuildContext context) {
    final esquema = Theme.of(context).colorScheme;
    return Container(
      margin: margen ?? const EdgeInsets.fromLTRB(12, 8, 12, 8),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(22),
        gradient: LinearGradient(
          colors: [
            esquema.primary.withValues(alpha: 0.28),
            esquema.primaryContainer.withValues(alpha: 0.35),
            esquema.surfaceContainerHigh,
          ],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        border: Border.all(color: esquema.primary.withValues(alpha: 0.3)),
      ),
      child: child,
    );
  }
}
