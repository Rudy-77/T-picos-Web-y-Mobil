import 'package:flutter/material.dart';

import '../modelos/caracteristicas.dart';
import '../modelos/producto.dart';
import '../servicios/api_vivero.dart';
import '../widgets/estados.dart';
import '../widgets/estilo.dart';
import 'formulario_envio.dart';

class PantallaDetalleProducto extends StatefulWidget {
  final ApiVivero api;
  final int productoId;

  const PantallaDetalleProducto({super.key, required this.api, required this.productoId});

  @override
  State<PantallaDetalleProducto> createState() => _PantallaDetalleProductoState();
}

class _PantallaDetalleProductoState extends State<PantallaDetalleProducto> {
  late Future<Producto> _producto;

  @override
  void initState() {
    super.initState();
    _producto = widget.api.obtenerProducto(widget.productoId);
  }

  void _reintentar() => setState(() {
    _producto = widget.api.obtenerProducto(widget.productoId);
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Detalle')),
      body: FutureBuilder<Producto>(
        future: _producto,
        builder: (context, estado) {
          if (estado.connectionState != ConnectionState.done) return const Cargando();
          if (estado.hasError) return VistaError(error: estado.error!, alReintentar: _reintentar);
          return _Contenido(api: widget.api, producto: estado.data!);
        },
      ),
    );
  }
}

class _Contenido extends StatelessWidget {
  final ApiVivero api;
  final Producto producto;

  const _Contenido({required this.api, required this.producto});

  @override
  Widget build(BuildContext context) {
    final p = producto;
    final tema = Theme.of(context);
    String medida(double? valor, String unidad) => valor == null ? '—' : '$valor $unidad';

    return AnchoMaximo(
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Row(
            spacing: 12,
            children: [
              Insignia(iconoCategoria(p.categoria)),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(p.nombre, style: tema.textTheme.headlineSmall),
                    Text(
                      [
                        p.categoria,
                        if (p.tipoPlanta != null) tiposPlanta[p.tipoPlanta] ?? p.tipoPlanta!,
                      ].join(' · '),
                      style: TextStyle(color: tema.colorScheme.onSurfaceVariant),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          Text(p.descripcion, style: tema.textTheme.bodyLarge),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Wrap(
                alignment: WrapAlignment.spaceBetween,
                spacing: 24,
                runSpacing: 12,
                children: [
                  _Dato(
                    'Precio',
                    '\$${p.precioMxn.toStringAsFixed(2)} MXN',
                    estilo: tema.textTheme.headlineSmall,
                  ),
                  _Dato('Existencias', '${p.stock}', estilo: tema.textTheme.headlineSmall),
                ],
              ),
            ),
          ),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: LayoutBuilder(
                builder: (context, medidas) => Wrap(
                  runSpacing: 16,
                  children: [
                    for (final dato in [
                      _Dato('Peso', medida(p.pesoKg, 'kg')),
                      _Dato('Altura', medida(p.alturaCm, 'cm')),
                      _Dato('Diámetro de maceta', medida(p.diametroMacetaCm, 'cm')),
                      _Dato('Frágil', p.fragil ? 'Sí' : 'No'),
                      _Dato('Raíz desnuda', p.raizDesnuda ? 'Sí' : 'No'),
                    ])
                      SizedBox(width: medidas.maxWidth / 2, child: dato),
                  ],
                ),
              ),
            ),
          ),
          const SizedBox(height: 20),
          if (p.esPlanta)
            Presionable(
              child: FilledButton.icon(
                icon: const Icon(Icons.local_shipping),
                label: const Text('Calcular envío de esta planta'),
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => PantallaFormularioEnvio(
                      api: api,
                      inicial: Caracteristicas.desdeProducto(p),
                      producto: p,
                    ),
                  ),
                ),
              ),
            )
          else
            const Text(
              'El recomendador de envío es para plantas; este artículo viaja como paquete normal.',
            ),
        ],
      ),
    );
  }
}

class _Dato extends StatelessWidget {
  final String etiqueta;
  final String valor;
  final TextStyle? estilo;

  const _Dato(this.etiqueta, this.valor, {this.estilo});

  @override
  Widget build(BuildContext context) {
    final tema = Theme.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(etiqueta, style: TextStyle(color: tema.colorScheme.onSurfaceVariant)),
        Text(valor, style: estilo ?? tema.textTheme.titleMedium),
      ],
    );
  }
}
