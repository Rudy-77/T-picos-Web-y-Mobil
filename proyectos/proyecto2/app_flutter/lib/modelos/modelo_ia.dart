// Modelo de IA que el servidor ofrece en GET /api/modelos/.
class ModeloIA {
  final String id;
  final String nombre;
  final String descripcion;
  final bool listo;

  const ModeloIA({
    required this.id,
    required this.nombre,
    required this.descripcion,
    required this.listo,
  });

  factory ModeloIA.fromJson(Map<String, dynamic> json) => ModeloIA(
    id: json['id'] as String,
    nombre: json['nombre'] as String,
    descripcion: json['descripcion'] as String,
    listo: json['listo'] as bool,
  );
}

const modeloPredeterminado = 'arbol';
const nombreModeloPredeterminado = 'Árbol de decisión';

// Si no se puede leer la lista del servidor, la app sigue con el árbol.
const modeloDeRespaldo = ModeloIA(
  id: modeloPredeterminado,
  nombre: nombreModeloPredeterminado,
  descripcion: 'Modelo predeterminado del servidor.',
  listo: true,
);

// Etiquetas cortas para que los tres botones quepan en un celular.
const nombresCortosModelo = {'arbol': 'Árbol', 'bosque': 'Bosque', 'red': 'Red'};
