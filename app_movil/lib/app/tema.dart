import 'package:flutter/material.dart';

/// Identidad visual: verde esmeralda sobre negro (modo oscuro por defecto).
abstract final class ColoresMarca {
  static const verde300 = Color(0xFF6EE7B7);
  static const verde400 = Color(0xFF34D399);
  static const verde500 = Color(0xFF10B981);
  static const verde600 = Color(0xFF059669);
  static const verde800 = Color(0xFF065F46);

  static const negro = Color(0xFF07090A);
  static const superficie = Color(0xFF101413);
  static const superficieAlta = Color(0xFF161C1A);
  static const superficieMaxima = Color(0xFF1E2623);
  static const borde = Color(0xFF26302C);
  static const textoSecundario = Color(0xFF9CA8A3);

  /// Degradado de acentos (cabeceras, botón principal de acceso, portadas vacías).
  static const degradado = LinearGradient(
    colors: [verde400, verde600],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  /// Fondo sutil de pantallas de acceso.
  static const fondoAcceso = LinearGradient(
    colors: [Color(0xFF0B1F18), negro, negro],
    stops: [0, 0.45, 1],
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
  );
}

ThemeData temaClaro() => _tema(Brightness.light);

ThemeData temaOscuro() => _tema(Brightness.dark);

ThemeData _tema(Brightness brillo) {
  final oscuro = brillo == Brightness.dark;
  final base = ColorScheme.fromSeed(
    seedColor: ColoresMarca.verde500,
    brightness: brillo,
  );
  final esquema = oscuro
      ? base.copyWith(
          primary: ColoresMarca.verde400,
          onPrimary: ColoresMarca.negro,
          primaryContainer: ColoresMarca.verde800,
          onPrimaryContainer: const Color(0xFFD1FAE5),
          secondary: ColoresMarca.verde300,
          tertiaryContainer: const Color(0xFF0F2E24),
          onTertiaryContainer: const Color(0xFFD1FAE5),
          surface: ColoresMarca.superficie,
          surfaceContainerLowest: ColoresMarca.negro,
          surfaceContainerLow: ColoresMarca.superficie,
          surfaceContainer: ColoresMarca.superficieAlta,
          surfaceContainerHigh: ColoresMarca.superficieAlta,
          surfaceContainerHighest: ColoresMarca.superficieMaxima,
          onSurfaceVariant: ColoresMarca.textoSecundario,
          outline: ColoresMarca.borde,
          outlineVariant: ColoresMarca.borde,
        )
      : base.copyWith(primary: ColoresMarca.verde600, onPrimary: Colors.white);
  final redondeo = BorderRadius.circular(14);
  final bordeSuave = BorderSide(color: esquema.outlineVariant);

  return ThemeData(
    useMaterial3: true,
    brightness: brillo,
    colorScheme: esquema,
    scaffoldBackgroundColor: oscuro
        ? ColoresMarca.negro
        : const Color(0xFFF6F8F7),
    splashFactory: InkSparkle.splashFactory,
    visualDensity: VisualDensity.standard,
    pageTransitionsTheme: const PageTransitionsTheme(
      builders: {TargetPlatform.android: FadeForwardsPageTransitionsBuilder()},
    ),
    appBarTheme: AppBarTheme(
      backgroundColor: oscuro ? ColoresMarca.negro : const Color(0xFFF6F8F7),
      surfaceTintColor: Colors.transparent,
      scrolledUnderElevation: 0,
      centerTitle: false,
      titleTextStyle: TextStyle(
        fontSize: 20,
        fontWeight: FontWeight.w700,
        letterSpacing: -0.2,
        color: esquema.onSurface,
      ),
    ),
    textTheme: Typography.material2021(platform: TargetPlatform.android)
        .englishLike
        .merge(
          oscuro ? Typography.whiteMountainView : Typography.blackMountainView,
        )
        .copyWith(
          headlineSmall: const TextStyle(
            fontWeight: FontWeight.w800,
            letterSpacing: -0.5,
          ),
          titleLarge: const TextStyle(
            fontWeight: FontWeight.w700,
            letterSpacing: -0.2,
          ),
          titleMedium: const TextStyle(fontWeight: FontWeight.w600),
        ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: oscuro ? ColoresMarca.superficieAlta : Colors.white,
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
      border: OutlineInputBorder(
        borderRadius: redondeo,
        borderSide: bordeSuave,
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: redondeo,
        borderSide: bordeSuave,
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: redondeo,
        borderSide: BorderSide(color: esquema.primary, width: 1.6),
      ),
      errorBorder: OutlineInputBorder(
        borderRadius: redondeo,
        borderSide: BorderSide(color: esquema.error),
      ),
      focusedErrorBorder: OutlineInputBorder(
        borderRadius: redondeo,
        borderSide: BorderSide(color: esquema.error, width: 1.6),
      ),
      prefixIconColor: WidgetStateColor.resolveWith(
        (s) => s.contains(WidgetState.focused)
            ? esquema.primary
            : esquema.onSurfaceVariant,
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size(64, 52),
        shape: RoundedRectangleBorder(borderRadius: redondeo),
        textStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(64, 52),
        shape: RoundedRectangleBorder(borderRadius: redondeo),
        side: bordeSuave,
        textStyle: const TextStyle(fontWeight: FontWeight.w600),
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        textStyle: const TextStyle(fontWeight: FontWeight.w600),
      ),
    ),
    floatingActionButtonTheme: FloatingActionButtonThemeData(
      backgroundColor: esquema.primary,
      foregroundColor: esquema.onPrimary,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
    ),
    cardTheme: CardThemeData(
      elevation: 0,
      color: oscuro ? ColoresMarca.superficie : Colors.white,
      surfaceTintColor: Colors.transparent,
      margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
        side: bordeSuave,
      ),
    ),
    listTileTheme: ListTileThemeData(
      shape: RoundedRectangleBorder(borderRadius: redondeo),
      iconColor: esquema.onSurfaceVariant,
    ),
    navigationBarTheme: NavigationBarThemeData(
      height: 68,
      backgroundColor: oscuro ? ColoresMarca.superficie : Colors.white,
      surfaceTintColor: Colors.transparent,
      indicatorColor: esquema.primary.withValues(alpha: 0.18),
      labelBehavior: NavigationDestinationLabelBehavior.alwaysShow,
      iconTheme: WidgetStateProperty.resolveWith(
        (s) => IconThemeData(
          color: s.contains(WidgetState.selected)
              ? esquema.primary
              : esquema.onSurfaceVariant,
        ),
      ),
      labelTextStyle: WidgetStateProperty.resolveWith(
        (s) => TextStyle(
          fontSize: 12,
          fontWeight: s.contains(WidgetState.selected)
              ? FontWeight.w700
              : FontWeight.w500,
          color: s.contains(WidgetState.selected)
              ? esquema.primary
              : esquema.onSurfaceVariant,
        ),
      ),
    ),
    tabBarTheme: TabBarThemeData(
      indicatorColor: esquema.primary,
      labelColor: esquema.primary,
      unselectedLabelColor: esquema.onSurfaceVariant,
      dividerColor: esquema.outlineVariant,
      indicatorSize: TabBarIndicatorSize.label,
    ),
    chipTheme: ChipThemeData(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
      side: bordeSuave,
    ),
    bottomSheetTheme: BottomSheetThemeData(
      backgroundColor: oscuro ? ColoresMarca.superficie : Colors.white,
      surfaceTintColor: Colors.transparent,
      showDragHandle: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
    ),
    dialogTheme: DialogThemeData(
      backgroundColor: oscuro ? ColoresMarca.superficieAlta : Colors.white,
      surfaceTintColor: Colors.transparent,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(22)),
    ),
    snackBarTheme: SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      shape: RoundedRectangleBorder(borderRadius: redondeo),
      backgroundColor: oscuro ? ColoresMarca.superficieMaxima : null,
      contentTextStyle: TextStyle(color: oscuro ? Colors.white : null),
      actionTextColor: esquema.primary,
    ),
    searchBarTheme: SearchBarThemeData(
      elevation: const WidgetStatePropertyAll(0),
      backgroundColor: WidgetStatePropertyAll(
        oscuro ? ColoresMarca.superficieAlta : Colors.white,
      ),
      side: WidgetStatePropertyAll(bordeSuave),
      shape: WidgetStatePropertyAll(
        RoundedRectangleBorder(borderRadius: redondeo),
      ),
    ),
    progressIndicatorTheme: ProgressIndicatorThemeData(
      color: esquema.primary,
      linearTrackColor: esquema.surfaceContainerHighest,
    ),
    sliderTheme: SliderThemeData(
      activeTrackColor: esquema.primary,
      thumbColor: esquema.primary,
    ),
    dividerTheme: DividerThemeData(color: esquema.outlineVariant, space: 1),
  );
}
