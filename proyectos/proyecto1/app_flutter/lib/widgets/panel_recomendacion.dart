import 'package:flutter/material.dart';

import '../modelos/recomendacion.dart';
import 'estilo.dart';

// Se reutiliza en el resultado y en la consulta por folio.
class PanelRecomendacion extends StatelessWidget {
  final Recomendacion recomendacion;

  const PanelRecomendacion({super.key, required this.recomendacion});

  @override
  Widget build(BuildContext context) {
    final r = recomendacion;
    final tema = Theme.of(context);
    final porcentaje = (r.confianza * 100).toStringAsFixed(1);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Etiqueta(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Envío recomendado'),
              Text(nombreEnvio(r.envio), style: tema.textTheme.headlineMedium),
              const SizedBox(height: 4),
              Text('Confianza del modelo: $porcentaje %', style: tema.textTheme.titleMedium),
              const SizedBox(height: 4),
              LinearProgressIndicator(
                value: r.confianza,
                minHeight: 8,
                color: tema.colorScheme.onTertiary,
                backgroundColor: tema.colorScheme.surface,
              ),
              const SizedBox(height: 8),
              Text('Modelo: ${r.modeloNombre}'),
              const SizedBox(height: 8),
              Text(r.motivo),
            ],
          ),
        ),
        const SizedBox(height: 4),
        if (r.corregidoPorReglas)
          Card(
            color: tema.colorScheme.tertiaryContainer,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(12),
              side: BorderSide(color: tema.colorScheme.onTertiaryContainer, width: 2),
            ),
            child: ListTile(
              leading: const Icon(Icons.rule),
              title: Text(
                r.sinOpcionValida
                    ? 'Ningún envío cumple las reglas'
                    : 'Las reglas corrigieron al modelo',
              ),
              subtitle: Text(
                r.sinOpcionValida
                    ? 'Se usa ${nombreEnvio(r.envio)} como respaldo; revisa el pedido con el vivero.'
                    : 'El modelo prefería ${nombreEnvio(r.preferidoPorModelo)}, pero no está permitido.',
              ),
            ),
          ),
        _Bloque('Ranking del modelo', [
          for (final opcion in r.ranking)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Row(
                spacing: 12,
                children: [
                  Icon(
                    opcion.posible ? Icons.check_circle : Icons.block,
                    color: opcion.posible ? tema.colorScheme.primary : tema.colorScheme.error,
                  ),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Wrap(
                          alignment: WrapAlignment.spaceBetween,
                          children: [
                            Text(nombreEnvio(opcion.envio)),
                            Text(
                              '${(opcion.probabilidad * 100).toStringAsFixed(1)} %',
                              style: tema.textTheme.titleSmall,
                            ),
                          ],
                        ),
                        const SizedBox(height: 4),
                        LinearProgressIndicator(value: opcion.probabilidad, minHeight: 8),
                      ],
                    ),
                  ),
                ],
              ),
            ),
        ]),
        if (r.descartados.isNotEmpty)
          _Bloque('Descartados por las reglas', [
            for (final d in r.descartados)
              ListTile(
                contentPadding: EdgeInsets.zero,
                leading: Icon(Icons.close, color: tema.colorScheme.error),
                title: Text(nombreEnvio(d.envio)),
                subtitle: Text(d.motivo),
              ),
          ]),
        _Bloque('Plan de envío', [
          _Dato(Icons.inventory_2_outlined, 'Empaque', r.plan.empaque),
          _Dato(Icons.schedule, 'Días en tránsito', '${r.plan.dias}'),
          _Dato(
            Icons.payments_outlined,
            'Costo estimado',
            '\$${r.plan.costoEstimadoMxn.toStringAsFixed(2)} MXN',
          ),
          _Dato(Icons.info_outline, 'Indicación', r.plan.indicacion),
          _Dato(Icons.water_drop_outlined, 'Riego sugerido', r.plan.riegoSugerido),
        ]),
      ],
    );
  }
}

class _Bloque extends StatelessWidget {
  final String titulo;
  final List<Widget> hijos;

  const _Bloque(this.titulo, this.hijos);

  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.fromLTRB(16, 4, 16, 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [TituloSeccion(titulo), ...hijos],
      ),
    ),
  );
}

class _Dato extends StatelessWidget {
  final IconData icono;
  final String etiqueta;
  final String valor;

  const _Dato(this.icono, this.etiqueta, this.valor);

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      spacing: 12,
      children: [
        Icon(icono, size: 20, color: Theme.of(context).colorScheme.primary),
        Expanded(
          child: Text.rich(
            TextSpan(
              children: [
                TextSpan(text: '$etiqueta: ', style: Theme.of(context).textTheme.titleSmall),
                TextSpan(text: valor),
              ],
            ),
          ),
        ),
      ],
    ),
  );
}
