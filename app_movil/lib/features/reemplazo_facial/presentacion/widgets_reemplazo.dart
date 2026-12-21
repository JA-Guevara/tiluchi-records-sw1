import 'package:flutter/material.dart';

import '../../../compartido/widgets/imagen_firmada.dart';
import '../dominio/reemplazo.dart';
import 'reemplazo_controlador.dart';

/// Tarjeta numerada para cada etapa del flujo guiado de reemplazo facial.
class PasoReemplazo extends StatelessWidget {
  const PasoReemplazo({
    super.key,
    required this.numero,
    required this.titulo,
    required this.listo,
    required this.child,
  });

  final int numero;
  final String titulo;
  final bool listo;
  final Widget child;

  @override
  Widget build(BuildContext context) => Card(
    margin: const EdgeInsets.only(bottom: 12),
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              CircleAvatar(
                radius: 14,
                backgroundColor: listo ? Colors.green : null,
                child: listo
                    ? const Icon(Icons.check, size: 16, color: Colors.white)
                    : Text('$numero'),
              ),
              const SizedBox(width: 12),
              Text(titulo, style: Theme.of(context).textTheme.titleMedium),
            ],
          ),
          const SizedBox(height: 12),
          child,
        ],
      ),
    ),
  );
}

/// Selector que empareja cada rostro detectado del video con una foto fuente.
class SeleccionRostros extends StatelessWidget {
  const SeleccionRostros({
    super.key,
    required this.controlador,
    required this.alSubirFoto,
  });

  final ReemplazoControlador controlador;
  final VoidCallback alSubirFoto;

  @override
  Widget build(BuildContext context) {
    final c = controlador;
    if (c.fotos.isEmpty) {
      return OutlinedButton.icon(
        onPressed: alSubirFoto,
        icon: const Icon(Icons.add_a_photo_outlined),
        label: const Text('Subir una foto de rostro'),
      );
    }
    final rostros = c.analisis?.rostros ?? const <Rostro>[];
    final filas = rostros.isEmpty
        ? [
            _FilaRostro(
              controlador: c,
              indice: 0,
              titulo: 'Rostro principal',
              detalle: 'Sin análisis: se usa el primer rostro del inicio.',
            ),
          ]
        : [
            for (final r in rostros)
              _FilaRostro(
                controlador: c,
                indice: r.indice,
                titulo: 'Rostro ${r.indice + 1}',
                detalle: [
                  if (r.segundo != null)
                    'segundo ${r.segundo!.toStringAsFixed(1)}',
                  if (r.apariciones != null) '${r.apariciones} apariciones',
                ].join(' · '),
                miniatura: r.miniaturaActivoId,
              ),
          ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        ...filas,
        TextButton.icon(
          onPressed: alSubirFoto,
          icon: const Icon(Icons.add_a_photo_outlined),
          label: const Text('Subir otra foto'),
        ),
      ],
    );
  }
}

class _FilaRostro extends StatelessWidget {
  const _FilaRostro({
    required this.controlador,
    required this.indice,
    required this.titulo,
    required this.detalle,
    this.miniatura,
  });

  final ReemplazoControlador controlador;
  final int indice;
  final String titulo;
  final String detalle;
  final String? miniatura;

  @override
  Widget build(BuildContext context) {
    final c = controlador;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(8),
            child: miniatura == null
                ? Container(
                    width: 64,
                    height: 64,
                    color: Theme.of(
                      context,
                    ).colorScheme.surfaceContainerHighest,
                    child: const Icon(Icons.face),
                  )
                : ImagenFirmada(
                    obtenerUrl: () => c.api.urlVista(miniatura!),
                    ancho: 64,
                    alto: 64,
                  ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(titulo, style: Theme.of(context).textTheme.titleSmall),
                if (detalle.isNotEmpty)
                  Text(detalle, style: Theme.of(context).textTheme.bodySmall),
                DropdownButton<String?>(
                  isExpanded: true,
                  value: c.fotoPorRostro[indice],
                  hint: const Text('No reemplazar'),
                  items: [
                    const DropdownMenuItem<String?>(
                      value: null,
                      child: Text('No reemplazar'),
                    ),
                    for (final f in c.fotos)
                      DropdownMenuItem<String?>(
                        value: f.id,
                        child: Text(f.nombre, overflow: TextOverflow.ellipsis),
                      ),
                  ],
                  onChanged: (v) => c.elegirFoto(indice, v),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
