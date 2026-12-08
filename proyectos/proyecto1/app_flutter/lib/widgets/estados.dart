import 'package:flutter/material.dart';

import 'estilo.dart';

// Estados comunes de cualquier FutureBuilder: cargando, error con reintento y vacío.

class Cargando extends StatelessWidget {
  final String texto;

  const Cargando({super.key, this.texto = 'Cargando...'});

  @override
  Widget build(BuildContext context) => Center(
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [const CircularProgressIndicator(), const SizedBox(height: 12), Text(texto)],
    ),
  );
}

class VistaError extends StatelessWidget {
  final Object error;
  final VoidCallback alReintentar;

  const VistaError({super.key, required this.error, required this.alReintentar});

  @override
  Widget build(BuildContext context) => Center(
    child: SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Insignia(Icons.error_outline),
          const SizedBox(height: 12),
          Text('$error', textAlign: TextAlign.center),
          const SizedBox(height: 16),
          ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 320),
            child: Presionable(
              child: FilledButton.icon(
                onPressed: alReintentar,
                icon: const Icon(Icons.refresh),
                label: const Text('Reintentar'),
              ),
            ),
          ),
        ],
      ),
    ),
  );
}

class VistaVacia extends StatelessWidget {
  final String texto;

  const VistaVacia(this.texto, {super.key});

  @override
  Widget build(BuildContext context) => Center(
    child: SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Insignia(Icons.eco_outlined),
          const SizedBox(height: 12),
          Text(texto, textAlign: TextAlign.center),
        ],
      ),
    ),
  );
}
