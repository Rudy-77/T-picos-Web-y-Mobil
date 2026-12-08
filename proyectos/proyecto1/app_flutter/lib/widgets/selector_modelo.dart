import 'package:flutter/material.dart';

import '../modelos/modelo_ia.dart';

// Botones para elegir el modelo de IA; los que el servidor no tiene listos salen deshabilitados.
class SelectorModelo extends StatelessWidget {
  final List<ModeloIA> modelos;
  final String seleccionado;
  final ValueChanged<String> alCambiar;
  final String? aviso;

  const SelectorModelo({
    super.key,
    required this.modelos,
    required this.seleccionado,
    required this.alCambiar,
    this.aviso,
  });

  @override
  Widget build(BuildContext context) {
    final tema = Theme.of(context);
    final elegido = modelos.firstWhere((m) => m.id == seleccionado, orElse: () => modelos.first);
    final noListos = modelos.where((m) => !m.listo).map((m) => m.nombre).toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SegmentedButton<String>(
          showSelectedIcon: false,
          segments: [
            for (final m in modelos)
              ButtonSegment(
                value: m.id,
                label: Text(nombresCortosModelo[m.id] ?? m.nombre),
                tooltip: m.descripcion,
                enabled: m.listo,
              ),
          ],
          selected: {elegido.id},
          onSelectionChanged: (valores) => alCambiar(valores.first),
        ),
        const SizedBox(height: 8),
        // Explica el botón elegido.
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: tema.colorScheme.primaryContainer,
            borderRadius: BorderRadius.circular(8),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(elegido.nombre, style: tema.textTheme.titleSmall),
              Text(elegido.descripcion),
            ],
          ),
        ),
        if (noListos.isNotEmpty)
          Text(
            'No disponible en el servidor: ${noListos.join(', ')}',
            style: TextStyle(color: tema.colorScheme.error),
          ),
        if (aviso != null)
          Padding(
            padding: const EdgeInsets.only(top: 4),
            child: Text(aviso!, style: TextStyle(color: tema.colorScheme.error)),
          ),
      ],
    );
  }
}
