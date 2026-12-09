import 'package:flutter/material.dart';

import '../modelos/pedido.dart';
import '../modelos/recomendacion.dart';
import '../servicios/api_vivero.dart';
import '../widgets/estados.dart';
import '../widgets/estilo.dart';
import '../widgets/panel_recomendacion.dart';

class PantallaConsultaFolio extends StatefulWidget {
  final ApiVivero api;

  const PantallaConsultaFolio({super.key, required this.api});

  @override
  State<PantallaConsultaFolio> createState() => _PantallaConsultaFolioState();
}

class _PantallaConsultaFolioState extends State<PantallaConsultaFolio> {
  final _folio = TextEditingController();
  Future<Pedido>? _pedido;
  late Future<List<PedidoEnLista>> _lista;

  @override
  void initState() {
    super.initState();
    _lista = widget.api.listarPedidos();
  }

  @override
  void dispose() {
    _folio.dispose();
    super.dispose();
  }

  void _buscar() {
    if (_folio.text.trim().isEmpty) return;
    setState(() {
      _pedido = widget.api.buscarPedido(_folio.text);
    });
  }

  void _abrir(String folio) {
    _folio.text = folio;
    _buscar();
  }

  void _verLista() {
    setState(() {
      _folio.clear();
      _pedido = null;
      _lista = widget.api.listarPedidos();
    });
  }

  String _fecha(DateTime f) =>
      '${f.day}/${f.month}/${f.year} '
      '${f.hour.toString().padLeft(2, '0')}:${f.minute.toString().padLeft(2, '0')}';

  Widget _pedidos() => FutureBuilder<List<PedidoEnLista>>(
    future: _lista,
    builder: (context, estado) {
      if (estado.connectionState != ConnectionState.done) {
        return const Cargando(texto: 'Cargando pedidos...');
      }
      if (estado.hasError) {
        return VistaError(error: estado.error!, alReintentar: _verLista);
      }
      final pedidos = estado.data!;
      if (pedidos.isEmpty) {
        return const Text('Todavía no hay pedidos registrados.');
      }
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Pedidos registrados',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          for (final p in pedidos)
            Card(
              clipBehavior: Clip.antiAlias,
              child: ListTile(
                title: Text(p.folio),
                subtitle: Text(
                  '${_fecha(p.creadoEn)} · envío ${nombreEnvio(p.envio)}'
                  '${p.producto == null ? '' : ' · ${p.producto} × ${p.cantidad}'}',
                ),
                onTap: () => _abrir(p.folio),
              ),
            ),
        ],
      );
    },
  );

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Consultar folio')),
      body: AnchoMaximo(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            TextField(
              controller: _folio,
              textCapitalization: TextCapitalization.characters,
              textInputAction: TextInputAction.search,
              onSubmitted: (_) => _buscar(),
              decoration: InputDecoration(
                labelText: 'Folio (VIV-AAAAMMDD-0001)',
                suffixIcon: IconButton(
                  icon: const Icon(Icons.search),
                  onPressed: _buscar,
                ),
              ),
            ),
            const SizedBox(height: 16),
            if (_pedido == null)
              _pedidos()
            else ...[
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton.icon(
                  onPressed: _verLista,
                  icon: const Icon(Icons.arrow_back),
                  label: const Text('Ver todos los pedidos'),
                ),
              ),
              FutureBuilder<Pedido>(
                future: _pedido,
                builder: (context, estado) {
                  if (estado.connectionState != ConnectionState.done) {
                    return const Cargando(texto: 'Buscando...');
                  }
                  if (estado.hasError) {
                    return VistaError(
                      error: estado.error!,
                      alReintentar: _buscar,
                    );
                  }
                  final pedido = estado.data!;
                  return Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Card(
                        child: Padding(
                          padding: const EdgeInsets.all(16),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            spacing: 4,
                            children: [
                              Text(
                                pedido.folio,
                                style: Theme.of(context)
                                    .textTheme
                                    .headlineSmall,
                              ),
                              Text(
                                'Registrado: ${_fecha(pedido.creadoEn)}',
                                style: TextStyle(
                                  color: Theme.of(context)
                                      .colorScheme
                                      .onSurfaceVariant,
                                ),
                              ),
                              if (pedido.producto != null)
                                Text(
                                  'Producto: ${pedido.producto} × ${pedido.cantidad}',
                                ),
                            ],
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                      PanelRecomendacion(recomendacion: pedido.resultado),
                    ],
                  );
                },
              ),
            ],
          ],
        ),
      ),
    );
  }
}
