import 'package:flutter/material.dart';

import '../modelos/caracteristicas.dart';
import '../modelos/modelo_ia.dart';
import '../modelos/pedido.dart';
import '../modelos/producto.dart';
import '../modelos/recomendacion.dart';
import '../servicios/api_vivero.dart';
import '../widgets/estados.dart';
import '../widgets/estilo.dart';

// Muestra lo que quedó guardado en el servidor, que recalcula la recomendación.
class PantallaConfirmacion extends StatefulWidget {
  final ApiVivero api;
  final Caracteristicas caracteristicas;
  final Producto? producto;
  final String modelo;

  const PantallaConfirmacion({
    super.key,
    required this.api,
    required this.caracteristicas,
    this.producto,
    this.modelo = modeloPredeterminado,
  });

  @override
  State<PantallaConfirmacion> createState() => _PantallaConfirmacionState();
}

class _PantallaConfirmacionState extends State<PantallaConfirmacion> {
  late Future<Pedido> _pedido;

  @override
  void initState() {
    super.initState();
    _pedido = _registrar();
  }

  Future<Pedido> _registrar() => widget.api.registrarPedido(
    widget.caracteristicas,
    productoId: widget.producto?.id,
    modelo: widget.modelo,
  );

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Confirmación'), automaticallyImplyLeading: false),
      body: FutureBuilder<Pedido>(
        future: _pedido,
        builder: (context, estado) {
          if (estado.connectionState != ConnectionState.done) {
            return const Cargando(texto: 'Registrando pedido...');
          }
          if (estado.hasError) {
            return VistaError(
              error: estado.error!,
              // Con llaves: setState no debe recibir una función que devuelva un Future.
              alReintentar: () => setState(() {
                _pedido = _registrar();
              }),
            );
          }
          final pedido = estado.data!;
          final tema = Theme.of(context);
          // Con scroll para que el botón no quede fuera con texto grande.
          return Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(24),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 520),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Icon(Icons.check_circle, size: 56, color: tema.colorScheme.primary),
                    const SizedBox(height: 12),
                    Text(
                      'Pedido registrado',
                      textAlign: TextAlign.center,
                      style: tema.textTheme.titleLarge,
                    ),
                    const SizedBox(height: 16),
                    Etiqueta(
                      child: SelectableText(
                        pedido.folio,
                        textAlign: TextAlign.center,
                        style: tema.textTheme.headlineSmall,
                      ),
                    ),
                    const SizedBox(height: 12),
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          spacing: 4,
                          children: [
                            Text(
                              'Envío: ${nombreEnvio(pedido.resultado.envio)}'
                              '${pedido.resultado.corregidoPorReglas ? ' (corregido por las reglas)' : ''}',
                              style: tema.textTheme.titleMedium,
                            ),
                            Text('Modelo: ${pedido.resultado.modeloNombre}'),
                            if (pedido.producto != null)
                              Text('Producto: ${pedido.producto} × ${pedido.cantidad}'),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 24),
                    Presionable(
                      child: FilledButton(
                        onPressed: () => Navigator.of(context).popUntil((ruta) => ruta.isFirst),
                        child: const Text('Volver al catálogo'),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}
