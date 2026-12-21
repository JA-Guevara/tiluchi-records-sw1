import 'package:flutter/material.dart';

/// Mascota vectorial original de TiluchiRecords: pájaro Tiluchi (hornero)
/// estilizado con acento de estudio, idéntico a `web/src/shared/ui/IconoTiluchi.tsx`.
class IconoTiluchi extends StatelessWidget {
  const IconoTiluchi({super.key, this.tamano = 28, this.color});

  final double tamano;
  final Color? color;

  @override
  Widget build(BuildContext context) {
    final tono = color ?? Theme.of(context).colorScheme.onPrimary;
    return Semantics(
      label: 'Asistente Tiluchi',
      child: SizedBox(
        width: tamano,
        height: tamano,
        child: CustomPaint(painter: _PintorTiluchi(tono)),
      ),
    );
  }
}

class _PintorTiluchi extends CustomPainter {
  const _PintorTiluchi(this.color);

  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    final sx = size.width / 48;
    final sy = size.height / 48;
    Offset p(double x, double y) => Offset(x * sx, y * sy);

    final cuerpo = Path()
      ..moveTo(11 * sx, 33 * sy)
      ..cubicTo(11 * sx, 21.5 * sy, 18.8 * sx, 13 * sy, 28.5 * sx, 13 * sy)
      ..cubicTo(33 * sx, 13 * sy, 36.2 * sx, 15.6 * sy, 36.8 * sx, 19.6 * sy)
      ..lineTo(42 * sx, 21.3 * sy)
      ..lineTo(36.5 * sx, 23.6 * sy)
      ..cubicTo(35.4 * sx, 31.3 * sy, 29.2 * sx, 37 * sy, 20.5 * sx, 37 * sy)
      ..lineTo(14.5 * sx, 37 * sy)
      ..lineTo(9 * sx, 40.5 * sy)
      ..close();

    canvas.drawPath(
      cuerpo,
      Paint()
        ..color = color.withValues(alpha: 0.96)
        ..style = PaintingStyle.fill,
    );

    final ala = Path()
      ..moveTo(16.5 * sx, 29.5 * sy)
      ..cubicTo(19.5 * sx, 24 * sy, 25.5 * sx, 22 * sy, 31 * sx, 23.8 * sy)
      ..cubicTo(27.5 * sx, 29.5 * sy, 22 * sx, 32.2 * sy, 16.5 * sx, 29.5 * sy)
      ..close();

    canvas.drawPath(
      ala,
      Paint()
        ..color = const Color(0xFF06170F).withValues(alpha: 0.28)
        ..style = PaintingStyle.fill,
    );

    final onda = Path()
      ..moveTo(20 * sx, 11.5 * sy)
      ..cubicTo(22.2 * sx, 9.2 * sy, 25.4 * sx, 8.4 * sy, 28.4 * sx, 9 * sy);
    canvas.drawPath(
      onda,
      Paint()
        ..color = color.withValues(alpha: 0.72)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.4 * sx
        ..strokeCap = StrokeCap.round,
    );

    canvas.drawCircle(
      p(30.5, 19.2),
      2.1 * sx,
      Paint()..color = const Color(0xFF06170F),
    );
    canvas.drawCircle(
      p(31.2, 18.6),
      0.75 * sx,
      Paint()..color = const Color(0xFFECFDF5),
    );
  }

  @override
  bool shouldRepaint(covariant _PintorTiluchi oldDelegate) =>
      oldDelegate.color != color;
}
