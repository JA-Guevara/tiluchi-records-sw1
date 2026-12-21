import 'package:flutter/material.dart';

import '../dominio/escena.dart';

/// Hoja modal para editar una escena del guion antes de generar las imágenes.
class EditorEscena extends StatefulWidget {
  const EditorEscena({super.key, required this.escena, required this.numero});

  final Escena escena;
  final int numero;

  @override
  State<EditorEscena> createState() => _EditorEscenaState();
}

class _EditorEscenaState extends State<EditorEscena> {
  late final _titulo = TextEditingController(text: widget.escena.titulo);
  late final _descripcion = TextEditingController(
    text: widget.escena.descripcion,
  );
  late final _prompt = TextEditingController(text: widget.escena.promptVisual);
  late final _inicio = TextEditingController(text: _num(widget.escena.inicio));
  late final _fin = TextEditingController(text: _num(widget.escena.fin));
  late String _movimiento = widget.escena.movimiento;
  String? _error;

  static String _num(double v) =>
      v == v.roundToDouble() ? v.toStringAsFixed(0) : v.toStringAsFixed(1);

  @override
  void dispose() {
    for (final c in [_titulo, _descripcion, _prompt, _inicio, _fin]) {
      c.dispose();
    }
    super.dispose();
  }

  void _aceptar() {
    final inicio = double.tryParse(_inicio.text.replaceAll(',', '.'));
    final fin = double.tryParse(_fin.text.replaceAll(',', '.'));
    if (inicio == null || fin == null) {
      setState(() => _error = 'Inicio y fin deben ser números en segundos.');
      return;
    }
    final escena = widget.escena.copiar(
      titulo: _titulo.text.trim(),
      descripcion: _descripcion.text.trim(),
      promptVisual: _prompt.text.trim(),
      inicio: inicio,
      fin: fin,
      movimiento: _movimiento,
    );
    final motivo = validarEscenas([escena]);
    if (motivo != null) {
      setState(() => _error = motivo.replaceAll('escena 1', 'escena'));
      return;
    }
    Navigator.pop(context, escena);
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.fromLTRB(
        16,
        0,
        16,
        16 + MediaQuery.viewInsetsOf(context).bottom,
      ),
      child: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              'Escena ${widget.numero}',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            TextField(
              controller: _titulo,
              decoration: const InputDecoration(labelText: 'Título'),
            ),
            TextField(
              controller: _descripcion,
              minLines: 1,
              maxLines: 3,
              decoration: const InputDecoration(labelText: 'Descripción'),
            ),
            TextField(
              controller: _prompt,
              minLines: 2,
              maxLines: 5,
              decoration: const InputDecoration(labelText: 'Imagen a generar'),
            ),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _inicio,
                    keyboardType: const TextInputType.numberWithOptions(
                      decimal: true,
                    ),
                    decoration: const InputDecoration(labelText: 'Inicio (s)'),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: TextField(
                    controller: _fin,
                    keyboardType: const TextInputType.numberWithOptions(
                      decimal: true,
                    ),
                    decoration: const InputDecoration(labelText: 'Fin (s)'),
                  ),
                ),
              ],
            ),
            DropdownButtonFormField<String>(
              initialValue: _movimiento,
              decoration: const InputDecoration(labelText: 'Movimiento'),
              items: [
                for (final m in movimientos)
                  DropdownMenuItem(
                    value: m,
                    child: Text(nombresMovimiento[m]!),
                  ),
              ],
              onChanged: (v) => setState(() => _movimiento = v!),
            ),
            if (_error != null)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(
                  _error!,
                  style: TextStyle(color: Theme.of(context).colorScheme.error),
                ),
              ),
            const SizedBox(height: 16),
            FilledButton(onPressed: _aceptar, child: const Text('Aplicar')),
          ],
        ),
      ),
    );
  }
}
