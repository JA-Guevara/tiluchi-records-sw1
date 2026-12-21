import 'package:flutter/material.dart';

import '../../../compartido/rutas.dart';
import '../../../compartido/widgets/marca.dart';
import '../dominio/validaciones.dart';
import 'acceso_controlador.dart';
import 'pantalla_recuperar.dart';
import 'pantalla_registro.dart';

/// MRF-01: iniciar sesión.
class PantallaIngreso extends StatefulWidget {
  const PantallaIngreso({super.key, required this.controlador, this.servidor});

  final AccesoControlador controlador;
  final String? servidor;

  @override
  State<PantallaIngreso> createState() => _PantallaIngresoState();
}

class _PantallaIngresoState extends State<PantallaIngreso> {
  final _formulario = GlobalKey<FormState>();
  final _correo = TextEditingController();
  final _contrasena = TextEditingController();
  bool _ocultar = true;

  @override
  void dispose() {
    _correo.dispose();
    _contrasena.dispose();
    super.dispose();
  }

  Future<void> _ingresar() async {
    if (!_formulario.currentState!.validate()) return;
    FocusScope.of(context).unfocus();
    await widget.controlador.ingresar(_correo.text, _contrasena.text);
  }

  @override
  Widget build(BuildContext context) {
    final c = widget.controlador;
    return Scaffold(
      body: FondoMarca(
        child: SafeArea(
          child: ListenableBuilder(
            listenable: c,
            builder: (context, _) => Center(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(24),
                child: Form(
                  key: _formulario,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const EncabezadoMarca(
                        subtitulo:
                            'Tu estudio musical con IA, también en el celular',
                      ),
                      const SizedBox(height: 32),
                      TextFormField(
                        controller: _correo,
                        keyboardType: TextInputType.emailAddress,
                        autofillHints: const [AutofillHints.email],
                        textInputAction: TextInputAction.next,
                        decoration: const InputDecoration(
                          labelText: 'Correo',
                          prefixIcon: Icon(Icons.mail_outline),
                        ),
                        validator: validarCorreo,
                      ),
                      const SizedBox(height: 16),
                      TextFormField(
                        controller: _contrasena,
                        obscureText: _ocultar,
                        autofillHints: const [AutofillHints.password],
                        onFieldSubmitted: (_) => _ingresar(),
                        decoration: InputDecoration(
                          labelText: 'Contraseña',
                          prefixIcon: const Icon(Icons.lock_outline),
                          suffixIcon: IconButton(
                            tooltip: _ocultar ? 'Mostrar' : 'Ocultar',
                            icon: Icon(
                              _ocultar
                                  ? Icons.visibility
                                  : Icons.visibility_off,
                            ),
                            onPressed: () =>
                                setState(() => _ocultar = !_ocultar),
                          ),
                        ),
                        validator: validarContrasenaIngreso,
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
                        onPressed: c.ocupado ? null : _ingresar,
                        child: c.ocupado
                            ? const SizedBox.square(
                                dimension: 20,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              )
                            : const Text('Iniciar sesión'),
                      ),
                      const SizedBox(height: 8),
                      TextButton(
                        onPressed: c.ocupado
                            ? null
                            : () {
                                c.limpiarError();
                                Navigator.push(
                                  context,
                                  MaterialPageRoute<void>(
                                    builder: (_) =>
                                        PantallaRegistro(controlador: c),
                                  ),
                                );
                              },
                        child: const Text('Crear una cuenta'),
                      ),
                      TextButton(
                        onPressed: c.ocupado
                            ? null
                            : () {
                                c.limpiarError();
                                Navigator.push(
                                  context,
                                  MaterialPageRoute<void>(
                                    builder: (_) =>
                                        PantallaRecuperar(controlador: c),
                                  ),
                                );
                              },
                        child: const Text('Olvidé mi contraseña'),
                      ),
                      const Divider(height: 32),
                      TextButton.icon(
                        onPressed: () =>
                            Navigator.pushNamed(context, Rutas.servidor),
                        icon: const Icon(Icons.dns_outlined),
                        label: Text(
                          widget.servidor == null
                              ? 'Configurar servidor'
                              : 'Servidor: ${widget.servidor}',
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
