import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import '../../../../core/storage/local_database.dart';
import '../../../../core/theme/app_theme.dart';
import '../../../auth/presentation/bloc/auth_bloc.dart';
import '../../../auth/presentation/bloc/auth_event.dart';
import '../../../auth/presentation/bloc/auth_state.dart';
import '../../../auth/presentation/screens/welcome_screen.dart';
import '../../../milestones/data/datasources/milestone_local_data_source.dart';
import '../../../notifications/data/datasources/notification_local_data_source.dart';
import '../../../notifications/data/delay_alert_scheduler.dart';
import '../../../notifications/data/notification_dispatcher.dart';
import '../../../notifications/presentation/bloc/notifications_bloc.dart';
import '../../../notifications/presentation/bloc/notifications_event.dart';
import '../../../notifications/presentation/screens/notifications_inbox_screen.dart';
import '../../../notifications/presentation/widgets/notification_bell.dart';
import '../../../sync/presentation/widgets/sync_indicator.dart';
import '../../domain/entities/work_entity.dart';
import '../blocs/works_bloc.dart';
import '../blocs/works_event.dart';
import '../blocs/works_state.dart';
import '../widgets/new_work_modal.dart';
import 'dashboard_screen.dart';
import 'work_detail_screen.dart'; // <--- EL IMPORT QUE FALTABA

class WorksDashboardScreen extends StatefulWidget {
  final String userRole; // 'Propietario' o 'Profesional'

  const WorksDashboardScreen({super.key, required this.userRole});

  @override
  State<WorksDashboardScreen> createState() => _WorksDashboardScreenState();
}

class _WorksDashboardScreenState extends State<WorksDashboardScreen> {
  /// CU-21 paso 4: vista activa vs historial de archivadas.
  bool _showArchived = false;

  /// CU-70/CU-72: `ID de usuario` de la sesión para la bandeja de
  /// notificaciones y su badge. Null cuando no puede leerse (la campana se
  /// omite en vez de romper la cabecera).
  String? _usuarioId;

  /// Datos de la sesión que se muestran en el menú de perfil (CU-05).
  String? _usuarioNombre;
  String? _usuarioEmail;
  String? _usuarioRol;

  @override
  void initState() {
    super.initState();
    _loadWorks();
    _cargarUsuarioId();
  }

  /// Lee el usuario de la sesión activa (CU-05) para dirigir la bandeja y
  /// mostrar sus datos en el menú de perfil.
  Future<void> _cargarUsuarioId() async {
    try {
      const storage = FlutterSecureStorage();
      final id = await storage.read(key: 'user_id');
      final nombre = await storage.read(key: 'user_name');
      final email = await storage.read(key: 'user_email');
      final rol = await storage.read(key: 'user_role');
      if (!mounted) return;
      setState(() {
        _usuarioId = (id == null || id.trim().isEmpty) ? null : id.trim();
        _usuarioNombre = (nombre == null || nombre.trim().isEmpty)
            ? null
            : nombre.trim();
        _usuarioEmail =
            (email == null || email.trim().isEmpty) ? null : email.trim();
        _usuarioRol =
            (rol == null || rol.trim().isEmpty) ? null : rol.trim();
      });
    } catch (_) {
      // Sin sesión legible (tests o plataforma sin secure storage): la
      // campana no se muestra; el resto de la pantalla sigue igual.
    }
  }

  /// CU-18: consulta las obras vinculadas al rol del usuario actual.
  /// El Propietario ve "Mis Obras" (filtradas por su ID); el Profesional,
  /// el listado general. Con `_showArchived`, el historial (CU-21).
  Future<void> _loadWorks() async {
    String? propietarioId;
    if (!_isProfesional) {
      propietarioId = await const FlutterSecureStorage().read(key: 'user_id');
    }
    if (!mounted) return;
    final worksBloc = context.read<WorksBloc>();

    // CU-69: el cron de retrasos del cliente se dispara UNA vez por sesión, en
    // cuanto llega el listado de obras. Antes nunca se disparaba: el scheduler
    // estaba construido pero nadie emitía RunDelayCheck, así que el
    // profesional jamás recibía alertas de desvío.
    if (!_delayCheckDisparado) {
      _delayCheckDisparado = true;
      unawaited(worksBloc.stream
          .firstWhere((state) => state is WorksLoaded)
          .then((state) {
        if (!mounted) return;
        _programarChequeoDeRetrasos((state as WorksLoaded).works);
      }));
    }

    worksBloc.add(FetchWorksEvent(
      propietarioId: propietarioId,
      archivedOnly: _showArchived,
    ));
  }

  /// Flag para no repetir el cron en cada recarga del listado.
  bool _delayCheckDisparado = false;

  /// CU-69: emite el chequeo de desvíos con las obras del listado.
  void _programarChequeoDeRetrasos(List<WorkEntity> obras) {
    if (!_hayBlocDeNotificaciones(context)) return;
    final usuarioId = _usuarioId;
    if (usuarioId == null) return;
    final pendientes = obras
        .where((o) => (o.profesionalId).trim().isNotEmpty)
        .map((o) => (
              obraId: o.id,
              obraNombre: o.nombre,
              profesionalId: o.profesionalId,
              fechaInicio: o.fechaInicio,
            ))
        .toList();
    if (pendientes.isEmpty) return;
    context
        .read<NotificationsBloc>()
        .add(RunDelayCheck(usuarioId: usuarioId, obras: pendientes));
  }

  bool get _isProfesional => widget.userRole.toLowerCase().contains('profesional');

  /// CU-70: el bloc de notificaciones se provee globalmente (`main.dart`). Si
  /// no está disponible (pruebas aisladas de la cáscara), la campana se omite
  /// en vez de romper la cabecera con un `ProviderNotFoundException`.
  bool _hayBlocDeNotificaciones(BuildContext context) {
    try {
      context.read<NotificationsBloc>();
      return true;
    } catch (_) {
      return false;
    }
  }

  /// CU-69: cron diario de retrasos del cliente (cacheado). La fecha de inicio
  /// de cada obra viaja en el propio evento del cron, así que no necesita un
  /// resolutor global.
  DelayAlertScheduler? _cronCache;

  DelayAlertScheduler _cronDeRetrasos() {
    final existente = _cronCache;
    if (existente != null) return existente;
    final notificationDao =
        NotificationLocalDataSource(localDatabase: LocalDatabase());
    return _cronCache = DelayAlertScheduler(
      notificationDao: notificationDao,
      dispatcher: NotificationDispatcher(local: notificationDao),
      milestonesDao: MilestoneLocalDataSource(localDatabase: LocalDatabase()),
      obraFechaInicio: (_) async => null,
    );
  }

  @override
  Widget build(BuildContext context) {
    return BlocListener<AuthBloc, AuthState>(
      listener: (context, state) {
        if (state is AuthInitial) {
          Navigator.of(context).pushAndRemoveUntil(
            MaterialPageRoute(builder: (_) => const WelcomeScreen()),
            (route) => false,
          );
        }
      },
      child: PopScope(
        // CU-06: el botón de atrás (físico/web) en la pantalla de obras de
        // ambos roles — Profesional y Propietario — NO cierra la sesión de
        // golpe: primero confirma ("¿Está seguro de que desea cerrar
        // sesión?"). Solo al confirmar se finaliza; al cancelar se queda.
        canPop: false,
        onPopInvoked: (didPop) {
          if (didPop) return;
          _confirmCerrarSesion();
        },
        child: Scaffold(
          appBar: AppBar(
            // Sin flecha de atrás: es la pantalla raíz tras el login y el
            // 'atrás' solo abria un cartel de cerrar sesión sin sentido.
            automaticallyImplyLeading: false,
            title: Text(
            _isProfesional ? 'GESTIÓN DE OBRAS' : 'MIS PROYECTOS',
            style: const TextStyle(fontFamily: 'Cinzel', color: AppTheme.accentGold, fontWeight: FontWeight.bold),
          ),
          backgroundColor: AppTheme.darkSurface,
          actions: [
            // CU-48: indicador global de estado de sincronización (ícono de
            // nube) + panel con el detalle exacto y "Sincronizar Ahora"
            // (CU-49).
            const SyncIndicator(),
            // CU-66: acceso al Dashboard de Obras (panel de control del
            // Profesional Responsable).
            if (_isProfesional)
              IconButton(
                key: const Key('abrir_dashboard_cu66'),
                tooltip: 'Dashboard',
                icon: const Icon(Icons.insights_outlined,
                    color: AppTheme.accentGold),
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => DashboardScreen(
                      userRole: widget.userRole,
                      usuarioId: _usuarioId ?? 'anonimo',
                      // CU-69: cron diario de desvíos temporales del cliente,
                      // construido sobre la BD local real al abrir el panel.
                      delayScheduler: _cronDeRetrasos(),
                    ),
                  ),
                ),
              ),
            // CU-70 paso 1 / CU-72 paso 4: bandeja de notificaciones con el
            // indicador de "mensaje nuevo".
            if (_usuarioId != null && _hayBlocDeNotificaciones(context))
              NotificationBell(
                usuarioId: _usuarioId!,
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) =>
                        NotificationsInboxScreen(usuarioId: _usuarioId!),
                  ),
                ),
              ),
            PopupMenuButton<String>(
              icon: const Icon(Icons.account_circle_outlined, color: AppTheme.accentGold),
              color: AppTheme.darkSurface,
              offset: const Offset(0, 48),
              onSelected: (value) {
                if (value == 'logout') {
                  _confirmLogout(context);
                }
              },
              itemBuilder: (_) => [
                // CU-05: ficha del usuario de la sesión (mismo menú para
                // Propietario y Profesional). Es informativa: no se puede
                // seleccionar, así el menú no se cierra al tocarla.
                PopupMenuItem<String>(
                  enabled: false,
                  padding: EdgeInsets.zero,
                  child: PerfilMenuHeader(
                    nombre: _usuarioNombre,
                    email: _usuarioEmail,
                    rol: _usuarioRol ?? widget.userRole,
                  ),
                ),
                const PopupMenuDivider(height: 1),
                const PopupMenuItem<String>(
                  value: 'logout',
                  child: ListTile(
                    leading: Icon(Icons.logout, color: AppTheme.primaryRed),
                    title: Text('Cerrar Sesión', style: TextStyle(color: Colors.white)),
                  ),
                ),
              ],
            ),
          ],
        ),
        body: SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(16.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
              Text(
                _isProfesional ? 'Propiedades en desarrollo activo' : 'Seguimiento de tus construcciones',
                style: const TextStyle(color: Colors.white70, fontSize: 13, fontFamily: 'Cinzel'),
              ),
              const SizedBox(height: 12),
              // CU-21 paso 4: alterna entre el listado activo y el historial.
              Row(
                children: [
                  ChoiceChip(
                    label: const Text('Activas'),
                    selected: !_showArchived,
                    selectedColor: AppTheme.accentGold,
                    labelStyle: TextStyle(
                      color: !_showArchived ? Colors.black : Colors.white70,
                      fontWeight: FontWeight.bold,
                    ),
                    onSelected: (_) {
                      if (_showArchived) {
                        setState(() => _showArchived = false);
                        _loadWorks();
                      }
                    },
                  ),
                  const SizedBox(width: 8),
                  ChoiceChip(
                    label: const Text('Archivadas'),
                    selected: _showArchived,
                    selectedColor: AppTheme.accentGold,
                    labelStyle: TextStyle(
                      color: _showArchived ? Colors.black : Colors.white70,
                      fontWeight: FontWeight.bold,
                    ),
                    onSelected: (_) {
                      if (!_showArchived) {
                        setState(() => _showArchived = true);
                        _loadWorks();
                      }
                    },
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Expanded(
                child: BlocBuilder<WorksBloc, WorksState>(
                  // CU-19: los estados de la ficha técnica no deben redibujar
                  // (ni vaciar) el listado que queda debajo de la ficha.
                  buildWhen: (previous, current) =>
                      current is WorksLoading ||
                      current is WorksLoaded ||
                      current is WorksError,
                  builder: (context, state) {
                    if (state is WorksLoading) {
                      return const Center(child: CircularProgressIndicator(color: AppTheme.accentGold));
                    } else if (state is WorksError) {
                      return Center(
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(
                              state.message,
                              style: const TextStyle(color: AppTheme.primaryRed),
                              textAlign: TextAlign.center,
                            ),
                            const SizedBox(height: 12),
                            ElevatedButton.icon(
                              onPressed: _loadWorks,
                              icon: const Icon(Icons.refresh),
                              label: const Text('Reintentar'),
                              style: ElevatedButton.styleFrom(backgroundColor: AppTheme.accentGold, foregroundColor: Colors.black),
                            ),
                          ],
                        ),
                      );
                    } else if (state is WorksLoaded) {
                      if (state.works.isEmpty) {
                        // CU-18 Alt. 2.2 / CU-21 Historial vacío.
                        return Center(
                          child: Text(
                            _showArchived
                                ? 'No hay obras archivadas en el historial'
                                : 'Aún no tienes obras asignadas',
                            style: const TextStyle(color: Colors.white54),
                          ),
                        );
                      }
                      return ListView.builder(
                        physics: const ClampingScrollPhysics(),
                        itemCount: state.works.length,
                        itemBuilder: (context, index) {
                          final work = state.works[index];
                          return _buildWorkCard(context, work);
                        },
                      );
                    }
                    return const SizedBox.shrink();
                  },
                ),
              ),
              ],
            ),
          ),
        ),
        // Solo el rol Profesional tiene habilitado el alta de nuevos proyectos (Mockup 11 / CU-13)
        floatingActionButton: _isProfesional
            ? FloatingActionButton(
                backgroundColor: AppTheme.accentGold,
                child: const Icon(Icons.add, color: Colors.black),
                onPressed: () => _showNewWorkModal(context),
              )
             : null,
        ),
      ),
    );
  }

  Future<void> _confirmLogout(BuildContext context) => _confirmCerrarSesion();

  /// CU-06: diálogo de cierre de sesión (menú "Cerrar Sesión" y botón de
  /// atrás). Mensaje literal exigido para ambos tipos de usuario.
  Future<void> _confirmCerrarSesion() async {
    final shouldLogout = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Cerrar Sesión'),
        content: const Text('¿Está seguro de que desea cerrar sesión?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('Cerrar Sesión'),
          ),
        ],
      ),
    );

    if (shouldLogout == true && context.mounted) {
      context.read<AuthBloc>().add(LogoutRequested());
    }
  }

  Widget _buildWorkCard(BuildContext context, WorkEntity work) {
    return InkWell(
        onTap: () {
        // Navegación hacia la Ficha Técnica de la Obra (CU-19 / Mockup 7).
        // Al volver se recarga el listado (CU-30 paso 4 y mutaciones de la
        // ficha: edición, estado, archivado).
        Navigator.push(
          context,
          MaterialPageRoute(
            builder: (context) => WorkDetailScreen(
              work: work,
              userRole: widget.userRole, 
            ),
          ),
        ).then((_) {
          if (context.mounted) _loadWorks();
        });
      },
      borderRadius: BorderRadius.circular(12),
      child: Container(
        margin: const EdgeInsets.only(bottom: 16),
        decoration: BoxDecoration(
          color: AppTheme.darkSurface,
          borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: AppTheme.accentGold.withValues(alpha: 0.3)),
        ),
        child: Padding(
          padding: const EdgeInsets.all(16.0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(
                    child: Text(
                      work.nombre,
                      style: const TextStyle(
                        color: AppTheme.accentGold,
                        fontSize: 16,
                        fontWeight: FontWeight.bold,
                        fontFamily: 'Cinzel',
                      ),
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    decoration: BoxDecoration(
                      color: work.estado == 'Finalizado' ? Colors.green.shade800 : AppTheme.lightBlue.withValues(alpha: 0.2),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      work.estado,
                      style: TextStyle(
                        color: work.estado == 'Finalizado' ? Colors.white : AppTheme.lightBlue,
                        fontSize: 11,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              Row(
                children: [
                  const Icon(Icons.location_on_outlined, size: 14, color: Colors.white70),
                  const SizedBox(width: 4),
                  Text(work.direccion, style: const TextStyle(color: Colors.white70, fontSize: 12)),
                ],
              ),
              const SizedBox(height: 4),
              Text('Inicio: ${work.fechaInicio}', style: const TextStyle(color: Colors.white54, fontSize: 11)),
              const SizedBox(height: 12),
              // Barra de Progreso porcentual (Mockup 5)
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text('Progreso', style: TextStyle(color: Colors.white60, fontSize: 11)),
                      Text('${(work.progreso * 100).toInt()}%', style: const TextStyle(color: AppTheme.accentGold, fontSize: 11, fontWeight: FontWeight.bold)),
                    ],
                  ),
                  const SizedBox(height: 4),
                  LinearProgressIndicator(
                    value: work.progreso,
                    backgroundColor: Colors.white12,
                    valueColor: const AlwaysStoppedAnimation<Color>(AppTheme.accentGold),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _showNewWorkModal(BuildContext context) {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: AppTheme.darkSurface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => BlocProvider.value(
        value: BlocProvider.of<WorksBloc>(context),
        child: const NewWorkModal(),
      ),
    );
  }
}
/// CU-05: ficha del usuario dentro del menú de perfil de la cabecera.
///
/// Se muestra igual para **Propietario** y **Profesional**: avatar con
/// iniciales, nombre, correo y el rol como chip. Debajo, separado por un
/// divisor, queda la acción de "Cerrar Sesión".
class PerfilMenuHeader extends StatelessWidget {
  final String? nombre;
  final String? email;
  final String rol;

  const PerfilMenuHeader({
    super.key,
    this.nombre,
    this.email,
    required this.rol,
  });

  /// Nombre a mostrar en el saludo. Si el usuario no tiene nombre cargado se
  /// usa la parte local del correo (nunca el genérico "Usuario ConstructING",
  /// que era un fallback del backend).
  String get _nombreMostrado {
    final n = (nombre ?? '').trim();
    final legacy = n.toLowerCase() == 'usuario constructing';
    if (n.isNotEmpty && !legacy) return n;
    final correo = (email ?? '').trim();
    if (correo.contains('@')) {
      final local = correo.split('@').first.replaceAll(RegExp(r'[._-]+'), ' ');
      if (local.trim().isNotEmpty) {
        return local
            .split(' ')
            .where((p) => p.isNotEmpty)
            .map((p) => p[0].toUpperCase() + p.substring(1))
            .join(' ');
      }
    }
    return 'Usuario';
  }

  /// Iniciales para el avatar ("Nicolás del Río" -> "NR").
  String get _iniciales {
    final texto = _nombreMostrado.trim();
    if (texto.isEmpty) return '?';
    final partes =
        texto.split(RegExp(r'\s+')).where((p) => p.isNotEmpty).toList();
    if (partes.length == 1) {
      return partes.first.substring(0, 1).toUpperCase();
    }
    return (partes.first.substring(0, 1) + partes.last.substring(0, 1))
        .toUpperCase();
  }

  @override
  Widget build(BuildContext context) {
    final correo = email?.trim();
    return Container(
      width: 280,
      padding: const EdgeInsets.fromLTRB(16, 16, 16, 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            children: [
              Container(
                width: 44,
                height: 44,
                alignment: Alignment.center,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: AppTheme.primaryRed.withValues(alpha: 0.18),
                  border: Border.all(
                    color: AppTheme.accentGold.withValues(alpha: 0.6),
                    width: 1.5,
                  ),
                ),
                child: Text(
                  _iniciales,
                  style: const TextStyle(
                    color: AppTheme.accentGold,
                    fontWeight: FontWeight.bold,
                    fontSize: 16,
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      'Hola, $_nombreMostrado',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        color: Colors.white,
                        fontWeight: FontWeight.bold,
                        fontSize: 14,
                      ),
                    ),
                    if (correo != null && correo.isNotEmpty) ...[
                      const SizedBox(height: 2),
                      Text(
                        correo,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          color: Colors.white54,
                          fontSize: 12,
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
            decoration: BoxDecoration(
              color: AppTheme.accentGold.withValues(alpha: 0.12),
              borderRadius: BorderRadius.circular(20),
              border: Border.all(
                color: AppTheme.accentGold.withValues(alpha: 0.35),
              ),
            ),
            child: Text(
              rol,
              style: const TextStyle(
                color: AppTheme.accentGold,
                fontSize: 11,
                fontWeight: FontWeight.bold,
                letterSpacing: 0.4,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
