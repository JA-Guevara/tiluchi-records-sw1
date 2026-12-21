import 'package:flutter/material.dart';

import '../../../compartido/widgets/marca.dart';
import '../dominio/validaciones.dart';
import 'acceso_controlador.dart';

/// MRF-01: crear una cuenta.
class PantallaRegistro extends StatefulWidget {
  const PantallaRegistro({super.key, required this.controlador});

  final AccesoControlador controlador;

  @override
  State<PantallaRegistro> createState() => _PantallaRegistroState();
}

class _PantallaRegistroState extends State<PantallaRegistro> {
  final _formulario = GlobalKey<FormState>();
  final _nombre = TextEditingController();
  final _correo = TextEditingController();
  final _contrasena = TextEditingController();
  final _repetir = TextEditingController();

  @override
  void dispose() {
    _nombre.dispose();
    _correo.dispose();
    _contrasena.dispose();
    _repetir.dispose();
    super.dispose();
  }

  Future<void> _registrar() async {
    if (!_formulario.currentState!.validate()) return;
    final ok = await widget.controlador.registrar(
      _correo.text,
      _contrasena.text,
      _nombre.text,
    );
    if (ok && mounted) Navigator.of(context).popUntil((r) => r.isFirst);
  }

  @override
  Widget build(BuildContext context) {
    final c = widget.controlador;
    return FondoMarca(
      child: Scaffold(
        backgroundColor: Colors.transparent,
        appBar: AppBar(
          backgroundColor: Colors.transparent,
          title: const Text('Crear cuenta'),
        ),
        body: ListenableBuilder(
          listenable: c,
          builder: (context, _) => Form(
            key: _formulario,
            child: ListView(
              padding: const EdgeInsets.all(24),
              children: [
                TextFormField(
                  controller: _nombre,
                  textCapitalization: TextCapitalization.words,
                  decoration: const InputDecoration(
                    labelText: 'Nombre (opcional)',
                    prefixIcon: Icon(Icons.person_outline),
                  ),
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _correo,
                  keyboardType: TextInputType.emailAddress,
                  decoration: const InputDecoration(
                    labelText: 'Correo',
                    prefixIcon: Icon(Icons.mail_outline),
                  ),
                  validator: validarCorreo,
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _contrasena,
                  obscureText: true,
                  decoration: const InputDecoration(
                    labelText: 'Contraseña',
                    helperText: 'Al menos $longitudMinimaContrasena caracteres',
                    prefixIcon: Icon(Icons.lock_outline),
                  ),
                  validator: validarContrasenaNueva,
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _repetir,
                  obscureText: true,
                  decoration: const InputDecoration(
                    labelText: 'Repetir contraseña',
                    prefixIcon: Icon(Icons.lock_outline),
                  ),
                  validator: (v) => v != _contrasena.text
                      ? 'Las contraseñas no coinciden.'
                      : null,
                ),
                if (c.error != null) ...[
                  const SizedBox(height: 16),
                  Text(
                    c.error!,
                    style: TextStyle(
                      color: Theme.of(context).colorScheme.error,
                    ),
                  ),
                ],
                const SizedBox(height: 24),
                FilledButton(
                  onPressed: c.ocupado ? null : _registrar,
                  child: const Text('Crear cuenta'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
