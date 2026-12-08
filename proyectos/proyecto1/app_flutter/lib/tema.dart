import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

// "Etiqueta de vivero": verde hoja para actuar y amarillo de etiqueta para lo que se debe leer.
abstract final class Colores {
  static const fondo = Color(0xFFF2F5EF);
  static const superficie = Color(0xFFFFFFFF);
  static const tinta = Color(0xFF17261D);
  static const tintaTenue = Color(0xFF4C5E52);
  static const hoja = Color(0xFF1F5C3A);
  static const hojaPalida = Color(0xFFDCEBDD);
  static const amarillo = Color(0xFFF4C531);
  static const amarilloPalido = Color(0xFFFCEFC0);
  static const borde = Color(0xFF75867A);
  static const bordeSuave = Color(0xFFD3DCD1);
  static const error = Color(0xFFA8321F);
}

ThemeData temaVivero({bool fuentesWeb = true}) {
  TextStyle deTitulo(TextStyle estilo) =>
      fuentesWeb ? GoogleFonts.bricolageGrotesque(textStyle: estilo) : estilo;
  TextStyle deCuerpo(TextStyle estilo) =>
      fuentesWeb ? GoogleFonts.atkinsonHyperlegible(textStyle: estilo) : estilo;

  const esquema = ColorScheme(
    brightness: Brightness.light,
    primary: Colores.hoja,
    onPrimary: Colores.superficie,
    primaryContainer: Colores.hojaPalida,
    onPrimaryContainer: Colores.tinta,
    secondary: Colores.hoja,
    onSecondary: Colores.superficie,
    secondaryContainer: Colores.hoja,
    onSecondaryContainer: Colores.superficie,
    tertiary: Colores.amarillo,
    onTertiary: Colores.tinta,
    tertiaryContainer: Colores.amarilloPalido,
    onTertiaryContainer: Colores.tinta,
    error: Colores.error,
    onError: Colores.superficie,
    surface: Colores.fondo,
    onSurface: Colores.tinta,
    onSurfaceVariant: Colores.tintaTenue,
    surfaceContainerLow: Colores.superficie,
    surfaceContainer: Colores.superficie,
    surfaceContainerHigh: Colores.superficie,
    surfaceContainerHighest: Colores.bordeSuave,
    outline: Colores.borde,
    outlineVariant: Colores.bordeSuave,
  );

  final base = ThemeData(colorScheme: esquema, useMaterial3: true);
  final texto =
      (fuentesWeb ? GoogleFonts.atkinsonHyperlegibleTextTheme(base.textTheme) : base.textTheme)
          .apply(bodyColor: Colores.tinta, displayColor: Colores.tinta);
  // Escala: 32, 24, 20, 16, 14 y 12.
  TextStyle titulo(TextStyle? estilo, double tamano) =>
      deTitulo(estilo!.copyWith(fontSize: tamano, fontWeight: FontWeight.w700, letterSpacing: 0));
  TextStyle cuerpo(TextStyle? estilo, double tamano, [FontWeight peso = FontWeight.w400]) =>
      deCuerpo(estilo!.copyWith(fontSize: tamano, fontWeight: peso));
  final textos = texto.copyWith(
    headlineMedium: titulo(texto.headlineMedium, 32),
    headlineSmall: titulo(texto.headlineSmall, 24),
    titleLarge: titulo(texto.titleLarge, 20),
    titleMedium: cuerpo(texto.titleMedium, 16, FontWeight.w700),
    titleSmall: cuerpo(texto.titleSmall, 14, FontWeight.w700),
    bodyLarge: cuerpo(texto.bodyLarge, 16),
    bodyMedium: cuerpo(texto.bodyMedium, 14),
    bodySmall: cuerpo(texto.bodySmall, 12),
    labelLarge: cuerpo(texto.labelLarge, 14, FontWeight.w700),
  );

  final redondeo = BorderRadius.circular(8);
  final forma = RoundedRectangleBorder(borderRadius: redondeo);
  OutlineInputBorder contorno(Color color, [double grosor = 1]) => OutlineInputBorder(
    borderRadius: redondeo,
    borderSide: BorderSide(color: color, width: grosor),
  );

  return base.copyWith(
    scaffoldBackgroundColor: Colores.fondo,
    textTheme: textos,
    // En web y escritorio Material encoge los controles; aquí se quedan en 48 px.
    materialTapTargetSize: MaterialTapTargetSize.padded,
    visualDensity: VisualDensity.standard,
    appBarTheme: AppBarTheme(
      backgroundColor: Colores.fondo,
      foregroundColor: Colores.tinta,
      surfaceTintColor: Colors.transparent,
      scrolledUnderElevation: 0,
      titleTextStyle: textos.titleLarge,
      shape: const Border(bottom: BorderSide(color: Colores.bordeSuave)),
    ),
    cardTheme: CardThemeData(
      color: Colores.superficie,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      margin: const EdgeInsets.symmetric(vertical: 4),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: const BorderSide(color: Colores.bordeSuave),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colores.superficie,
      border: contorno(Colores.borde),
      enabledBorder: contorno(Colores.borde),
      disabledBorder: contorno(Colores.bordeSuave),
      focusedBorder: contorno(Colores.hoja, 2),
      errorBorder: contorno(Colores.error),
      focusedErrorBorder: contorno(Colores.error, 2),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size.fromHeight(48),
        shape: forma,
        textStyle: textos.titleMedium,
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(0, 48),
        shape: forma,
        side: const BorderSide(color: Colores.borde),
      ),
    ),
    segmentedButtonTheme: SegmentedButtonThemeData(
      style: SegmentedButton.styleFrom(
        minimumSize: const Size(0, 48),
        shape: forma,
        side: const BorderSide(color: Colores.borde),
      ),
    ),
    floatingActionButtonTheme: FloatingActionButtonThemeData(
      backgroundColor: Colores.hoja,
      foregroundColor: Colores.superficie,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
    ),
    chipTheme: ChipThemeData(
      backgroundColor: Colores.superficie,
      selectedColor: Colores.hoja,
      side: const BorderSide(color: Colores.borde),
      showCheckmark: false,
      shape: forma,
    ),
    listTileTheme: ListTileThemeData(
      iconColor: Colores.hoja,
      // leading y trailing no heredan la fuente del textTheme; se indica aquí.
      leadingAndTrailingTextStyle: textos.titleMedium,
    ),
    dividerTheme: const DividerThemeData(color: Colores.bordeSuave, space: 1),
    progressIndicatorTheme: const ProgressIndicatorThemeData(
      color: Colores.hoja,
      linearTrackColor: Colores.bordeSuave,
    ),
  );
}
