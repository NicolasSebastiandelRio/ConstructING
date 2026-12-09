import '../../milestones/domain/entities/milestone.dart';
import '../../milestones/domain/notify/milestone_owner_notifier.dart';
import 'notification_dispatcher.dart';

/// CU-25 + CU-67: aviso REAL al propietario cuando el profesional edita un
/// hito.
///
/// Reemplaza al `ConsoleMilestoneOwnerNotifier` (que solo escribía en consola
/// porque el centro de notificaciones aún no existía). Ahora la alerta se
/// persiste en la bandeja del propietario y aparece en su campana.
///
/// Es best-effort: el guardado local del hito ya ocurrió; si la alerta falla
/// no se revierte nada.
class DispatcherMilestoneOwnerNotifier implements MilestoneOwnerNotifier {
  final NotificationDispatcher dispatcher;

  /// Resuelve el `ID del Propietario` de la obra (null si no hay vinculado).
  final Future<String?> Function(String obraId) propietarioDeObra;

  /// Nombre de la obra para el texto de la alerta.
  final String? obraNombre;

  const DispatcherMilestoneOwnerNotifier({
    required this.dispatcher,
    required this.propietarioDeObra,
    this.obraNombre,
  });

  @override
  Future<void> notifyEdited({
    required Milestone milestone,
    String? propietarioEmail,
    String? propietarioNombre,
  }) async {
    try {
      final propietarioId = await propietarioDeObra(milestone.obraId);
      if (propietarioId == null || propietarioId.trim().isEmpty) return;
      await dispatcher.notifyAvanceDeObra(
        propietarioId: propietarioId.trim(),
        obraId: milestone.obraId,
        obraNombre: obraNombre ?? milestone.obraId,
        hitoNombre: milestone.nombre,
        causa: 'hito modificado por el profesional',
        hitoId: milestone.id,
      );
    } catch (_) {
      // Best-effort: nunca rompe la edición del hito.
    }
  }
}
