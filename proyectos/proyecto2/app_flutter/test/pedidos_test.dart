import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:vivero_app/pantallas/consulta_folio.dart';
import 'package:vivero_app/servicios/api_vivero.dart';

const detalle = {
  'folio': 'VIV-20261208-0002',
  'creado_en': '2026-12-08T19:00:00+00:00',
  'producto': {'id': 3, 'nombre': 'Aloe vera'},
  'cantidad': 1,
  'resultado': {
    'envio': 'protegido',
    'confianza': 0.9,
    'preferido_por_modelo': 'protegido',
    'corregido_por_reglas': false,
    'motivo': 'confianza 90%',
    'ranking': <Object>[],
    'descartados': <Object>[],
    'plan': {
      'empaque': 'caja reforzada',
      'dias': 1,
      'costo_estimado_mxn': 200.0,
      'indicacion': 'no apilar',
      'riego_sugerido': 'Regar el día anterior.',
    },
  },
};

ApiVivero apiCon(List<Map<String, dynamic>> pedidos, List<String> rutas) =>
    ApiVivero(
      cliente: MockClient((peticion) async {
        rutas.add(peticion.url.path);
        final datos = peticion.url.path == '/api/pedidos/'
            ? {'total': pedidos.length, 'pedidos': pedidos}
            : detalle;
        return http.Response.bytes(utf8.encode(jsonEncode(datos)), 200);
      }),
    );

void main() {
  testWidgets('la pantalla lista los pedidos y al tocar uno lo consulta', (
    tester,
  ) async {
    final rutas = <String>[];
    final api = apiCon([
      {
        'folio': 'VIV-20261208-0002',
        'creado_en': '2026-12-08T19:00:00+00:00',
        'producto': 'Aloe vera',
        'cantidad': 1,
        'envio': 'protegido',
      },
    ], rutas);
    await tester.pumpWidget(MaterialApp(home: PantallaConsultaFolio(api: api)));
    await tester.pumpAndSettle();
    expect(find.textContaining('Aloe vera × 1'), findsOneWidget);

    await tester.tap(find.text('VIV-20261208-0002'));
    await tester.pumpAndSettle();
    expect(rutas.last, '/api/pedidos/VIV-20261208-0002/');
    expect(find.text('Ver todos los pedidos'), findsOneWidget);
    expect(find.text('Producto: Aloe vera × 1'), findsOneWidget);

    await tester.tap(find.text('Ver todos los pedidos'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Aloe vera × 1'), findsOneWidget);
  });

  testWidgets('sin pedidos lo dice', (tester) async {
    await tester.pumpWidget(
      MaterialApp(home: PantallaConsultaFolio(api: apiCon([], []))),
    );
    await tester.pumpAndSettle();
    expect(find.text('Todavía no hay pedidos registrados.'), findsOneWidget);
  });
}
