import 'package:flutter/material.dart';

import '../../../compartido/red/errores.dart';
import '../../../compartido/rutas.dart';
import '../../../compartido/sesion/sesion.dart';
import '../../../compartido/widgets/estados.dart';
import '../datos/perfil_api.dart';
import '../dominio/perfil_reglas.dart';

/// MRF-18: perfil, contraseña, servidor, cierre de sesión y eliminación.
class PantallaPerfil extends StatelessWidget {
  const PantallaPerfil({
    super.key,
    required this.api,
    required this.sesion,
    required this.alCerrarSesion,
  });

  final PerfilApi api;
  final Sesion sesion;
  final Future<void> Function() alCerrarSesion;

  Future<void> _editarPerfil(BuildContext context) async {
    final ctrlNombre = TextEditingController(
      text: sesion.usuario?.nombre ?? '',
    );
    final ctrlTel = TextEditingController(text: sesion.usuario?.telefono ?? '');
    final formKey = GlobalKey<FormState>();
    final guardado = await showDialog<bool>(
      context: context,
      builder: (contexto) => AlertDialog(
        title: const Text('Editar perfil'),
        content: Form(
          key: formKey,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextFormField(
                controller: ctrlNombre,
                autofocus: true,
                decoration: const InputDecoration(labelText: 'Nombre'),
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: ctrlTel,
                keyboardType: TextInputType.phone,
                decoration: const InputDecoration(
                  labelText: 'Teléfono (opcional)',
                ),
                validator: validarTelefonoPerfil,
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(contexto, false),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            onPressed: () {
              if (formKey.currentState!.validate()) {
                Navigator.pop(contexto, true);
              }
            },
            child: const Text('Guardar'),
          ),
        ],
      ),
    );
    final nombre = ctrlNombre.text;
    final telefono = ctrlTel.text;
    ctrlNombre.dispose();
    ctrlTel.dispose();
    if (guardado != true) return;
    try {
      sesion.actualizarUsuario(
        await api.actualizar(nombre: nombre, telefono: telefono),
      );
    } on ErrorApi catch (e) {
      if (context.mounted) mostrarMensaje(context, e.mensaje);
    }
  }

  Future<void> _cerrarSesion(BuildContext context) async {
    final ok = await confirmar(
      context,
      titulo: 'Cerrar sesión',
      mensaje: 'Se cerrará la sesión en este celular.',
      aceptar: 'Cerrar sesión',
    );
    if (ok) await alCerrarSesion();
  }

  Future<void> _cerrarTodas(BuildContext context) async {
    final ok = await confirmar(
      context,
      titulo: 'Cerrar sesión en todos lados',
      mensaje:
          'Se cerrará tu sesión en la web y en todos los celulares, incluido este.',
      aceptar: 'Cerrar todas',
      peligroso: true,
    );
    if (!ok) return;
    try {
      await api.cerrarTodasLasSesiones();
    } on ErrorApi catch (e) {
      if (context.mounted) mostrarMensaje(context, e.mensaje);
      return;
    }
    await alCerrarSesion();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Perfil')),
      body: ListenableBuilder(
        listenable: sesion,
        builder: (context, _) {
          final usuario = sesion.usuario;
          return ListView(
            children: [
              ListTile(
                leading: const CircleAvatar(child: Icon(Icons.person)),
                title: Text(usuario?.nombreVisible ?? ''),
                subtitle: Text(
                  usuario?.telefono != null && usuario!.telefono!.isNotEmpty
                      ? '${usuario.correo} · ${usuario.telefono}'
                      : (usuario?.correo ?? ''),
                ),
                trailing: const Icon(Icons.edit_outlined),
                onTap: () => _editarPerfil(context),
              ),
              const Divider(),
              ListTile(
                leading: const Icon(Icons.password),
                title: const Text('Cambiar contraseña'),
                onTap: () => Navigator.push(
                  context,
                  MaterialPageRoute<void>(
                    builder: (_) => _PantallaContrasena(api: api),
                  ),
                ),
              ),
              ListTile(
                leading: const Icon(Icons.dns_outlined),
                title: const Text('Servidor'),
                subtitle: Text(sesion.servidor ?? 'Sin configurar'),
                onTap: () => Navigator.pushNamed(context, Rutas.servidor),
              ),
              ListTile(
                leading: const Icon(Icons.logout),
                title: const Text('Cerrar sesión'),
                onTap: () => _cerrarSesion(context),
              ),
              ListTile(
                leading: const Icon(Icons.devices_other),
                title: const Text('Cerrar sesión en todos los dispositivos'),
                onTap: () => _cerrarTodas(context),
              ),
              const Divider(),
              ListTile(
                leading: Icon(
                  Icons.delete_forever_outlined,
                  color: Theme.of(context).colorScheme.error,
                ),
                title: Text(
                  'Eliminar mi cuenta',
                  style: TextStyle(color: Theme.of(context).colorScheme.error),
                ),
                onTap: () => Navigator.push(
                  context,
                  MaterialPageRoute<void>(
                    builder: (_) => _PantallaEliminarCuenta(
                      api: api,
                      alEliminar: alCerrarSesion,
                    ),
                  ),
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}

class _PantallaContrasena extends StatefulWidget {
  const _PantallaContrasena({required this.api});

  final PerfilApi api;

  @override
  State<_PantallaContrasena> createState() => _PantallaContrasenaState();
}

class _PantallaContrasenaState extends State<_PantallaContrasena> {
  final _formulario = GlobalKey<FormState>();
  final _actual = TextEditingController();
  final _nueva = TextEditingController();
  bool _ocupado = false;

  @override
  void dispose() {
    _actual.dispose();
    _nueva.dispose();
    super.dispose();
  }

  Future<void> _guardar() async {
    if (!_formulario.currentState!.validate()) return;
    setState(() => _ocupado = true);
    try {
      await widget.api.cambiarContrasena(_actual.text, _nueva.text);
      if (!mounted) return;
      mostrarMensaje(context, 'Contraseña actualizada.');
      Navigator.pop(context);
    } on ErrorApi catch (e) {
      if (mounted) mostrarMensaje(context, e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Cambiar contraseña')),
    body: Form(
      key: _formulario,
      child: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          TextFormField(
            controller: _actual,
            obscureText: true,
            decoration: const InputDecoration(labelText: 'Contraseña actual'),
            validator: (v) => (v == null || v.isEmpty) ? 'Ingrésala.' : null,
          ),
          const SizedBox(height: 16),
          TextFormField(
            controller: _nueva,
            obscureText: true,
            decoration: const InputDecoration(
              labelText: 'Contraseña nueva',
              helperText: 'Al menos 8 caracteres con letras y números',
            ),
            validator: validarNuevaContrasena,
          ),
          const SizedBox(height: 24),
          FilledButton(
            onPressed: _ocupado ? null : _guardar,
            child: const Text('Guardar'),
          ),
        ],
      ),
    ),
  );
}

class _PantallaEliminarCuenta extends StatefulWidget {
  const _PantallaEliminarCuenta({required this.api, required this.alEliminar});

  final PerfilApi api;
  final Future<void> Function() alEliminar;

  @override
  State<_PantallaEliminarCuenta> createState() =>
      _PantallaEliminarCuentaState();
}

class _PantallaEliminarCuentaState extends State<_PantallaEliminarCuenta> {
  final _contrasena = TextEditingController();
  final _confirmacion = TextEditingController();
  bool _verContrasena = false;
  bool _ocupado = false;

  @override
  void dispose() {
    _contrasena.dispose();
    _confirmacion.dispose();
    super.dispose();
  }

  Future<void> _eliminar() async {
    setState(() => _ocupado = true);
    try {
      await widget.api.eliminarCuenta(_contrasena.text);
      if (!mounted) return;
      Navigator.of(context).popUntil((r) => r.isFirst);
      await widget.alEliminar();
    } on ErrorApi catch (e) {
      if (mounted) mostrarMensaje(context, e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final listo =
        !_ocupado &&
        _contrasena.text.isNotEmpty &&
        _confirmacion.text.trim().toUpperCase() == 'ELIMINAR';
    return Scaffold(
      appBar: AppBar(title: const Text('Eliminar cuenta')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          const Text(
            'Se borrarán permanentemente tu cuenta, tus proyectos, archivos, '
            'consentimientos y resultados. Esta acción no se puede deshacer.',
          ),
          const SizedBox(height: 16),
          TextField(
            controller: _contrasena,
            obscureText: !_verContrasena,
            onChanged: (_) => setState(() {}),
            decoration: InputDecoration(
              labelText: 'Tu contraseña',
              suffixIcon: IconButton(
                tooltip: _verContrasena ? 'Ocultar' : 'Mostrar',
                icon: Icon(
                  _verContrasena ? Icons.visibility_off : Icons.visibility,
                ),
                onPressed: () =>
                    setState(() => _verContrasena = !_verContrasena),
              ),
            ),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: _confirmacion,
            onChanged: (_) => setState(() {}),
            decoration: const InputDecoration(
              labelText: 'Escribe ELIMINAR para confirmar',
            ),
          ),
          const SizedBox(height: 20),
          FilledButton(
            style: FilledButton.styleFrom(
              backgroundColor: Theme.of(context).colorScheme.error,
            ),
            onPressed: listo ? _eliminar : null,
            child: const Text('Eliminar mi cuenta'),
          ),
        ],
      ),
    );
  }
}
