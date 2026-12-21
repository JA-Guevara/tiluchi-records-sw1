import 'package:flutter/material.dart';

import '../../../compartido/red/errores.dart';
import '../../../compartido/sesion/sesion.dart';
import '../../../compartido/widgets/marca.dart';
import '../datos/acceso_api.dart';
import '../dominio/validaciones.dart';

/// MRF-04: dirección del servidor y prueba de conexión.
class PantallaServidor extends StatefulWidget {
  const PantallaServidor({super.key, required this.sesion, required this.api});

  final Sesion sesion;
  final AccesoApi api;

  @override
  State<PantallaServidor> createState() => _PantallaServidorState();
}

class _PantallaServidorState extends State<PantallaServidor> {
  final _formulario = GlobalKey<FormState>();
  late final TextEditingController _url = TextEditingController(
    text: widget.sesion.servidor ?? 'http://127.0.0.1:8000',
  );
  bool _probando = false;
  String? _resultado;
  bool _exito = false;

  @override
  void dispose() {
    _url.dispose();
    super.dispose();
  }

  Future<void> _guardarYProbar() async {
    if (!_formulario.currentState!.validate()) return;
    setState(() {
      _probando = true;
      _resultado = null;
    });
    await widget.sesion.definirServidor(_url.text);
    try {
      final mensaje = await widget.api.probarServidor();
      setState(() {
        _resultado = mensaje;
        _exito = true;
      });
    } on ErrorApi catch (e) {
      // Se conserva la nueva dirección para que el usuario pueda corregirla.
      setState(() {
        _resultado = e.mensaje;
        _exito = false;
      });
    } finally {
      if (mounted) setState(() => _probando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final tema = Theme.of(context);
    return FondoMarca(
      child: Scaffold(
        backgroundColor: Colors.transparent,
        appBar: AppBar(
          backgroundColor: Colors.transparent,
          title: const Text('Servidor'),
        ),
        body: Form(
          key: _formulario,
          child: ListView(
            padding: const EdgeInsets.all(24),
            children: [
              TextFormField(
                controller: _url,
                keyboardType: TextInputType.url,
                decoration: const InputDecoration(
                  labelText: 'Dirección del backend',
                  hintText: 'http://192.168.1.10:8000',
                  prefixIcon: Icon(Icons.dns_outlined),
                ),
                validator: validarServidor,
              ),
              const SizedBox(height: 16),
              FilledButton.icon(
                onPressed: _probando ? null : _guardarYProbar,
                icon: _probando
                    ? const SizedBox.square(
                        dimension: 18,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.wifi_tethering),
                label: const Text('Guardar y probar'),
              ),
              if (_resultado != null) ...[
                const SizedBox(height: 16),
                ListTile(
                  leading: Icon(
                    _exito ? Icons.check_circle : Icons.error_outline,
                    color: _exito ? Colors.green : tema.colorScheme.error,
                  ),
                  title: Text(_resultado!),
                ),
              ],
              const SizedBox(height: 24),
              Text('¿Qué dirección uso?', style: tema.textTheme.titleMedium),
              const SizedBox(height: 8),
              const Text(
                '• Por USB: conecta el celular, ejecuta en la PC '
                '"adb reverse tcp:8000 tcp:8000" y usa http://127.0.0.1:8000.\n'
                '• Por Wi-Fi: la PC y el celular en la misma red. Inicia el '
                'backend con --host 0.0.0.0 y usa la IP de la PC, por ejemplo '
                'http://192.168.1.10:8000.\n'
                '• Servidor publicado: usa su dirección https.',
              ),
              const SizedBox(height: 12),
              Text(
                'Cambiar de servidor cierra la sesión guardada en este celular.',
                style: tema.textTheme.bodySmall,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
