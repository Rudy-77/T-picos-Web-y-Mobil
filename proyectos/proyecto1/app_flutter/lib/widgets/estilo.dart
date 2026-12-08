import 'package:flutter/material.dart';

class TituloSeccion extends StatelessWidget {
  final String texto;

  const TituloSeccion(this.texto, {super.key});

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: 12, bottom: 8),
    child: Text(texto, style: Theme.of(context).textTheme.titleMedium),
  );
}

// Limita el ancho del contenido en pantallas grandes (Chrome) y lo centra.
class AnchoMaximo extends StatelessWidget {
  final Widget child;
  final double ancho;

  const AnchoMaximo({super.key, required this.child, this.ancho = 760});

  @override
  Widget build(BuildContext context) => Align(
    alignment: Alignment.topCenter,
    child: ConstrainedBox(
      constraints: BoxConstraints(maxWidth: ancho),
      child: child,
    ),
  );
}

// Forma de etiqueta de maceta (esquinas izquierdas cortadas y perforación).
// Solo para lo que hay que leer primero: el envío recomendado y el folio.
class Etiqueta extends StatelessWidget {
  final Widget child;

  const Etiqueta({super.key, required this.child});

  @override
  Widget build(BuildContext context) {
    final colores = Theme.of(context).colorScheme;
    return Material(
      color: colores.tertiary,
      textStyle: Theme.of(context).textTheme.bodyMedium?.copyWith(color: colores.onTertiary),
      shape: const BeveledRectangleBorder(
        borderRadius: BorderRadius.horizontal(left: Radius.circular(24)),
      ),
      child: Row(
        children: [
          const SizedBox(width: 16),
          CircleAvatar(radius: 6, backgroundColor: colores.surface),
          Expanded(
            child: Padding(padding: const EdgeInsets.all(16), child: child),
          ),
        ],
      ),
    );
  }
}

// Ícono sobre un cuadro verde pálido.
class Insignia extends StatelessWidget {
  final IconData icono;

  const Insignia(this.icono, {super.key});

  @override
  Widget build(BuildContext context) {
    final colores = Theme.of(context).colorScheme;
    return Container(
      width: 48,
      height: 48,
      decoration: BoxDecoration(
        color: colores.primaryContainer,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Icon(icono, color: colores.primary),
    );
  }
}

IconData iconoCategoria(String categoria) => switch (categoria) {
  'planta' => Icons.local_florist_outlined,
  'maceta' => Icons.yard_outlined,
  'sustrato' => Icons.grass,
  'fertilizante' => Icons.science_outlined,
  _ => Icons.category_outlined,
};

// Animación de los botones: se encogen un poco al presionarlos y regresan al soltar.
// Usa Listener para no quitarle el toque al botón que envuelve.
class Presionable extends StatefulWidget {
  final Widget child;

  const Presionable({super.key, required this.child});

  @override
  State<Presionable> createState() => _PresionableState();
}

class _PresionableState extends State<Presionable> {
  bool _presionado = false;

  void _cambiar(bool valor) {
    if (_presionado != valor) setState(() => _presionado = valor);
  }

  @override
  Widget build(BuildContext context) => Listener(
    onPointerDown: (_) => _cambiar(true),
    onPointerUp: (_) => _cambiar(false),
    onPointerCancel: (_) => _cambiar(false),
    child: AnimatedScale(
      scale: _presionado ? 0.95 : 1,
      duration: MediaQuery.disableAnimationsOf(context)
          ? Duration.zero
          : const Duration(milliseconds: 120),
      curve: Curves.easeOut,
      child: widget.child,
    ),
  );
}
