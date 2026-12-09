import 'recomendacion.dart';

// Lo que trae la lista; el detalle completo se pide por folio.
class PedidoEnLista {
  final String folio;
  final DateTime creadoEn;
  final String? producto;
  final int cantidad;
  final String envio;

  const PedidoEnLista({
    required this.folio,
    required this.creadoEn,
    required this.producto,
    required this.cantidad,
    required this.envio,
  });

  factory PedidoEnLista.fromJson(Map<String, dynamic> json) => PedidoEnLista(
    folio: json['folio'] as String,
    creadoEn: DateTime.parse(json['creado_en'] as String).toLocal(),
    producto: json['producto'] as String?,
    cantidad: json['cantidad'] as int,
    envio: json['envio'] as String,
  );
}

class Pedido {
  final String folio;
  final DateTime creadoEn;
  final String? producto;
  final int cantidad;
  final Recomendacion resultado;

  const Pedido({
    required this.folio,
    required this.creadoEn,
    required this.producto,
    required this.cantidad,
    required this.resultado,
  });

  factory Pedido.fromJson(Map<String, dynamic> json) => Pedido(
    folio: json['folio'] as String,
    creadoEn: DateTime.parse(json['creado_en'] as String).toLocal(),
    producto: (json['producto'] as Map<String, dynamic>?)?['nombre'] as String?,
    cantidad: json['cantidad'] as int,
    resultado: Recomendacion.fromJson(
      json['resultado'] as Map<String, dynamic>,
    ),
  );
}
