import 'package:flutter/material.dart';

import 'app/app.dart';
import 'app/dependencias.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(TiluchiApp(dependencias: Dependencias.crear()));
}
