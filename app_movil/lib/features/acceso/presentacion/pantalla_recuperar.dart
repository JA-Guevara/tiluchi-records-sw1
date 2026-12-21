import 'package:flutter/material.dart';

import '../../../compartido/widgets/marca.dart';
import '../dominio/validaciones.dart';
import 'acceso_controlador.dart';

/// MRF-03: pedir el código por correo y definir una contraseña nueva.
class PantallaRecuperar extends StatefulWidget {
  const PantallaRecuperar({super.key, required this.controlador});

  final AccesoControlador controlador;

  @override
  State<PantallaRecuperar> createState() => _PantallaRecuperarState();
}

class _PantallaRecuperarState extends State<PantallaRecuperar> {
  final _formCorreo = GlobalKey<FormState>();
  final _formCodigo = GlobalKey<FormState>();
  final _correo = TextEditingController();
  final _codigo = TextEditingController();
  final _nueva = TextEditingController();
  bool _enviado = false;

  @override
  void dispose() {
    _correo.dispose();
    _codigo.dispose();
    _nueva.dispose();
    super.dispose();
  }

  Future<void> _enviarCorreo() async {
    if (!_formCorreo.currentState!.validate()) return;
    final ok = await widget.controlador.solicitarRecuperacion(_correo.text);
    if (ok) setState(() => _enviado = true);
  }

  Future<void> _restablecer() async {
    if (!_formCodigo.currentState!.validate()) return;
    final ok = await widget.controlador.restablecer(_codigo.text, _nueva.text);
    if (!ok || !mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Contraseña actualizada. Ya puedes entrar.'),
      ),
    );
    Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    final c = widget.controlador;
    final error = TextStyle(color: Theme.of(context).colorScheme.error);
    return FondoMarca(
      child: Scaffold(
        backgroundColor: Colors.transparent,
        appBar: AppBar(
          backgroundColor: Colors.transparent,
          title: const Text('Recuperar contraseña'),
        ),
        body: ListenableBuilder(
          listenable: c,
          builder: (context, _) => ListView(
            padding: const EdgeInsets.all(24),
            children: [
              Form(
                key: _formCorreo,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const Text(
                      'Te enviaremos un código a tu correo si la cuenta existe.',
                    ),
                    const SizedBox(height: 16),
                    TextFormField(
                      controller: _correo,
                      enabled: !_enviado,
                      keyboardType: TextInputType.emailAddress,
                      decoration: const InputDecoration(labelText: 'Correo'),
                      validator: validarCorreo,
                    ),
                    const SizedBox(height: 16),
                    if (!_enviado)
                      FilledButton(
                        onPressed: c.ocupado ? null : _enviarCorreo,
                        child: const Text('Enviar código'),
                      ),
                  ],
                ),
              ),
              if (_enviado)
                Form(
                  key: _formCodigo,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Text('Revisa tu correo y pega aquí el código.'),
                      const SizedBox(height: 16),
                      TextFormField(
                        controller: _codigo,
                        decoration: const InputDecoration(labelText: 'Código'),
                        validator: (v) => (v == null || v.trim().length < 16)
                            ? 'El código no es válido.'
                            : null,
                      ),
                      const SizedBox(height: 16),
                      TextFormField(
                        controller: _nueva,
                        obscureText: true,
                        decoration: const InputDecoration(
                          labelText: 'Contraseña nueva',
                        ),
                        validator: validarContrasenaNueva,
                      ),
                      const SizedBox(height: 16),
                      FilledButton(
                        onPressed: c.ocupado ? null : _restablecer,
                        child: const Text('Cambiar contraseña'),
                      ),
                    ],
                  ),
                ),
              if (c.error != null) ...[
                const SizedBox(height: 16),
                Text(c.error!, style: error),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
