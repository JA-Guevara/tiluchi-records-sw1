import 'package:flutter/material.dart';

import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../../../compartido/widgets/estados.dart';
import '../../../compartido/widgets/imagen_firmada.dart';
import '../datos/proyectos_api.dart';
import '../dominio/proyecto.dart';

/// Edita título y descripción. Devuelve el proyecto guardado o `null`.
Future<Proyecto?> editarProyecto(
  BuildContext context,
  ProyectosApi api,
  Proyecto proyecto,
) => showModalBottomSheet<Proyecto>(
  context: context,
  isScrollControlled: true,
  showDragHandle: true,
  builder: (_) => _HojaEditar(api: api, proyecto: proyecto),
);

/// Duplica el proyecto con un título nuevo. Devuelve la copia o `null`.
Future<Proyecto?> duplicarProyecto(
  BuildContext context,
  ProyectosApi api,
  Proyecto proyecto,
) async {
  final titulo = TextEditingController(text: 'Copia de ${proyecto.titulo}');
  final nuevo = await showDialog<String>(
    context: context,
    builder: (contexto) => AlertDialog(
      title: const Text('Duplicar proyecto'),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Text(
            'La copia comparte los mismos archivos, sin volver a subirlos.',
          ),
          TextField(
            controller: titulo,
            autofocus: true,
            maxLength: 150,
            decoration: const InputDecoration(labelText: 'Título de la copia'),
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(contexto),
          child: const Text('Cancelar'),
        ),
        FilledButton(
          onPressed: () => Navigator.pop(contexto, titulo.text),
          child: const Text('Duplicar'),
        ),
      ],
    ),
  );
  titulo.dispose();
  if (nuevo == null || !context.mounted) return null;
  final motivo = validarTituloProyecto(nuevo);
  if (motivo != null) {
    mostrarMensaje(context, motivo);
    return null;
  }
  try {
    final copia = await api.duplicar(proyecto.id, nuevo);
    if (context.mounted) mostrarMensaje(context, 'Proyecto duplicado.');
    return copia;
  } on ErrorApi catch (e) {
    if (context.mounted) mostrarMensaje(context, e.mensaje);
    return null;
  }
}

/// Valor que devuelve [elegirPortada] cuando se pide subir una imagen nueva.
const String subirPortadaNueva = '__subir__';

/// Elige la portada entre las imágenes del proyecto.
/// Devuelve el proyecto actualizado, [subirPortadaNueva] o `null`.
Future<Object?> elegirPortada(
  BuildContext context,
  ProyectosApi api,
  String proyectoId,
  List<OpcionArchivo> imagenes, {
  String? actual,
}) async {
  final elegido = await showModalBottomSheet<String>(
    context: context,
    showDragHandle: true,
    isScrollControlled: true,
    builder: (contexto) => SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text('Portada', style: Theme.of(contexto).textTheme.titleLarge),
            const SizedBox(height: 12),
            if (imagenes.isEmpty)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 16),
                child: Text('Aún no hay imágenes en este proyecto.'),
              )
            else
              ConstrainedBox(
                constraints: BoxConstraints(
                  maxHeight: MediaQuery.sizeOf(contexto).height * 0.5,
                ),
                child: GridView.count(
                  crossAxisCount: 3,
                  shrinkWrap: true,
                  mainAxisSpacing: 8,
                  crossAxisSpacing: 8,
                  children: [
                    for (final img in imagenes)
                      InkWell(
                        onTap: () => Navigator.pop(contexto, img.id),
                        child: Stack(
                          fit: StackFit.expand,
                          children: [
                            ClipRRect(
                              borderRadius: BorderRadius.circular(8),
                              child: ImagenFirmada(
                                obtenerUrl: () => api.urlVista(img.id),
                              ),
                            ),
                            if (img.id == actual)
                              const Align(
                                alignment: Alignment.topRight,
                                child: Padding(
                                  padding: EdgeInsets.all(4),
                                  child: Icon(
                                    Icons.check_circle,
                                    color: Colors.white,
                                  ),
                                ),
                              ),
                          ],
                        ),
                      ),
                  ],
                ),
              ),
            const SizedBox(height: 12),
            OutlinedButton.icon(
              onPressed: () => Navigator.pop(contexto, subirPortadaNueva),
              icon: const Icon(Icons.add_photo_alternate_outlined),
              label: const Text('Subir una imagen nueva'),
            ),
          ],
        ),
      ),
    ),
  );
  if (elegido == null || elegido == subirPortadaNueva || !context.mounted) {
    return elegido;
  }
  try {
    final proyecto = await api.actualizar(proyectoId, portadaActivoId: elegido);
    if (context.mounted) mostrarMensaje(context, 'Portada actualizada.');
    return proyecto;
  } on ErrorApi catch (e) {
    if (context.mounted) mostrarMensaje(context, e.mensaje);
    return null;
  }
}

class _HojaEditar extends StatefulWidget {
  const _HojaEditar({required this.api, required this.proyecto});

  final ProyectosApi api;
  final Proyecto proyecto;

  @override
  State<_HojaEditar> createState() => _HojaEditarState();
}

class _HojaEditarState extends State<_HojaEditar> {
  late final _titulo = TextEditingController(text: widget.proyecto.titulo);
  late final _descripcion = TextEditingController(
    text: widget.proyecto.descripcion ?? '',
  );
  bool _ocupado = false;
  String? _error;

  @override
  void dispose() {
    _titulo.dispose();
    _descripcion.dispose();
    super.dispose();
  }

  Future<void> _guardar() async {
    final motivo = validarTituloProyecto(_titulo.text);
    if (motivo != null) {
      setState(() => _error = motivo);
      return;
    }
    setState(() {
      _ocupado = true;
      _error = null;
    });
    try {
      final p = await widget.api.actualizar(
        widget.proyecto.id,
        titulo: _titulo.text,
        descripcion: _descripcion.text,
      );
      if (mounted) Navigator.pop(context, p);
    } on ErrorApi catch (e) {
      if (mounted) setState(() => _error = e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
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
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Editar proyecto',
            style: Theme.of(context).textTheme.titleLarge,
          ),
          TextField(
            controller: _titulo,
            maxLength: 150,
            enabled: !_ocupado,
            decoration: const InputDecoration(labelText: 'Título'),
          ),
          TextField(
            controller: _descripcion,
            maxLength: 2000,
            minLines: 2,
            maxLines: 5,
            enabled: !_ocupado,
            decoration: const InputDecoration(labelText: 'Descripción'),
          ),
          if (_error != null)
            Text(
              _error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          const SizedBox(height: 12),
          FilledButton(
            onPressed: _ocupado ? null : _guardar,
            child: const Text('Guardar'),
          ),
        ],
      ),
    );
  }
}
