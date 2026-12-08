import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:vivero_app/modelos/caracteristicas.dart';
import 'package:vivero_app/modelos/recomendacion.dart';
import 'package:vivero_app/pantallas/confirmacion.dart';
import 'package:vivero_app/pantallas/consulta_folio.dart';
import 'package:vivero_app/pantallas/formulario_envio.dart';
import 'package:vivero_app/servicios/api_vivero.dart';
import 'package:vivero_app/tema.dart';

http.Response json(Object datos, [int status = 200]) => http.Response.bytes(
  utf8.encode(jsonEncode(datos)),
  status,
  headers: {'content-type': 'application/json; charset=utf-8'},
);

final temaSinRed = temaVivero(fuentesWeb: false);

List<Map<String, Object>> modelos({bool redLista = true}) => [
  {'id': 'arbol', 'nombre': 'Árbol de decisión', 'descripcion': 'Un solo árbol.', 'listo': true},
  {'id': 'bosque', 'nombre': 'Random Forest', 'descripcion': '200 árboles.', 'listo': true},
  {'id': 'red', 'nombre': 'Red neuronal (MLP)', 'descripcion': 'Dos capas.', 'listo': redLista},
];

const nombresModelo = {
  'arbol': 'Árbol de decisión',
  'bosque': 'Random Forest',
  'red': 'Red neuronal (MLP)',
};

Map<String, Object> resultado(String modelo) => {
  'envio': 'protegido',
  'confianza': 0.41,
  'preferido_por_modelo': 'protegido',
  'corregido_por_reglas': false,
  'sin_opcion_valida': false,
  'motivo': 'confianza 41%',
  'ranking': [
    {'envio': 'protegido', 'probabilidad': 0.41, 'posible': true},
  ],
  'descartados': [],
  'plan': {
    'envio': 'protegido',
    'empaque': 'caja reforzada',
    'dias': 1,
    'costo_estimado_mxn': 200.0,
    'indicacion': 'no apilar',
    'riego_sugerido': 'Regar el día anterior.',
  },
  'modelo': modelo,
  'modelo_nombre': nombresModelo[modelo]!,
};

Map<String, Object?> pedido(String modelo) => {
  'folio': 'VIV-20261207-0001',
  'creado_en': '2026-12-07T10:00:00-06:00',
  'producto': null,
  'cantidad': 1,
  'entradas': {},
  'resultado': resultado(modelo),
};

// Simula Django: responde la lista de modelos (o falla) y guarda el cuerpo de cada POST.
class ServidorFalso {
  final bool fallaModelos;
  final bool redLista;
  final cuerpos = <String, Map<String, dynamic>>{};

  ServidorFalso({this.fallaModelos = false, this.redLista = true});

  ApiVivero get api => ApiVivero(
    cliente: MockClient((peticion) async {
      final ruta = peticion.url.path;
      if (ruta == '/api/modelos/') {
        if (fallaModelos) throw http.ClientException('sin red');
        return json({'predeterminado': 'arbol', 'modelos': modelos(redLista: redLista)});
      }
      final cuerpo = jsonDecode(peticion.body) as Map<String, dynamic>;
      cuerpos[ruta] = cuerpo;
      final modelo = cuerpo['modelo'] as String;
      if (ruta == '/api/recomendar/') return json({'entradas': {}, 'resultado': resultado(modelo)});
      return json(pedido(modelo), 201);
    }),
  );
}

Future<void> abrirFormulario(WidgetTester tester, ApiVivero api) async {
  // Pantalla alta para que el ListView construya todo el formulario.
  tester.view.physicalSize = const Size(800, 3000);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    MaterialApp(
      theme: temaSinRed,
      home: PantallaFormularioEnvio(api: api, inicial: Caracteristicas()),
    ),
  );
  await tester.pumpAndSettle();
}

Future<void> recomendar(WidgetTester tester) async {
  await tester.tap(find.text('Recomendar envío'));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('el selector muestra los tres modelos con el árbol preseleccionado', (tester) async {
    await abrirFormulario(tester, ServidorFalso().api);

    expect(find.text('Modelo de IA'), findsOneWidget);
    for (final etiqueta in ['Árbol', 'Bosque', 'Red']) {
      expect(find.text(etiqueta), findsOneWidget);
    }
    expect(find.text('Árbol de decisión'), findsOneWidget);
    expect(find.text('Un solo árbol.'), findsOneWidget);
  });

  testWidgets('elegir Bosque manda "modelo":"bosque" y el resultado muestra el modelo', (
    tester,
  ) async {
    final servidor = ServidorFalso();
    await abrirFormulario(tester, servidor.api);

    await tester.tap(find.text('Bosque'));
    await tester.pumpAndSettle();
    expect(find.text('200 árboles.'), findsOneWidget);

    await recomendar(tester);
    expect(servidor.cuerpos['/api/recomendar/']!['modelo'], 'bosque');
    expect(find.text('Modelo: Random Forest'), findsOneWidget);
  });

  testWidgets('un modelo con listo:false queda deshabilitado', (tester) async {
    final servidor = ServidorFalso(redLista: false);
    await abrirFormulario(tester, servidor.api);

    expect(find.text('No disponible en el servidor: Red neuronal (MLP)'), findsOneWidget);
    await tester.tap(find.text('Red'), warnIfMissed: false);
    await tester.pumpAndSettle();
    expect(find.text('Árbol de decisión'), findsOneWidget);

    await recomendar(tester);
    expect(servidor.cuerpos['/api/recomendar/']!['modelo'], 'arbol');
  });

  testWidgets('si falla GET /api/modelos/ la app avisa y sigue con el árbol', (tester) async {
    final servidor = ServidorFalso(fallaModelos: true);
    await abrirFormulario(tester, servidor.api);

    expect(find.textContaining('No se pudo cargar la lista de modelos'), findsOneWidget);
    expect(find.text('Bosque'), findsNothing);

    await recomendar(tester);
    expect(servidor.cuerpos['/api/recomendar/']!['modelo'], 'arbol');
    expect(find.text('Modelo: Árbol de decisión'), findsOneWidget);
  });

  testWidgets('la confirmación registra con el modelo elegido y lo muestra', (tester) async {
    final servidor = ServidorFalso();
    await tester.pumpWidget(
      MaterialApp(
        theme: temaSinRed,
        home: PantallaConfirmacion(
          api: servidor.api,
          caracteristicas: Caracteristicas(),
          modelo: 'red',
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(servidor.cuerpos['/api/pedidos/']!['modelo'], 'red');
    expect(find.text('VIV-20261207-0001'), findsOneWidget);
    expect(find.text('Modelo: Red neuronal (MLP)'), findsOneWidget);
  });

  testWidgets('la consulta por folio muestra el modelo con que se calculó', (tester) async {
    final api = ApiVivero(cliente: MockClient((_) async => json(pedido('bosque'))));
    await tester.pumpWidget(
      MaterialApp(
        theme: temaSinRed,
        home: PantallaConsultaFolio(api: api),
      ),
    );

    await tester.enterText(find.byType(TextField), 'VIV-20261207-0001');
    await tester.tap(find.byIcon(Icons.search));
    await tester.pumpAndSettle();
    expect(find.text('Modelo: Random Forest'), findsOneWidget);
  });

  test('un resultado sin modelo (pedido anterior al selector) se toma como árbol', () {
    final viejo = Map<String, dynamic>.from(resultado('arbol'))
      ..remove('modelo')
      ..remove('modelo_nombre');
    final r = Recomendacion.fromJson(viejo);
    expect(r.modelo, 'arbol');
    expect(r.modeloNombre, 'Árbol de decisión');
  });
}
