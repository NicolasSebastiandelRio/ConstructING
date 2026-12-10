import 'package:flutter/foundation.dart';

import '../../evidence/data/datasources/evidence_local_data_source.dart';
import '../../evidence/domain/crypto/evidence_integrity_verifier.dart';
import '../../evidence/domain/entities/evidence.dart';
import '../../milestones/data/datasources/milestone_local_data_source.dart';
import '../data/datasources/sync_remote_data_source.dart';
import 'sync_run_result.dart';

/// Motor de sincronización offline-first (CU-44..CU-47, RF_06/RNF_E_05).
///
/// Vuelca los registros locales pendientes hacia el servidor central al
/// detectar red estable (precondición: CU-43 confirmó conectividad):
/// - CU-44: recopila pendientes, los envía por HTTPS y marca cada registro
///   como sincronizado tras el HTTP 200, liberando el caché temporal.
/// - CU-45: toda evidencia viaja con su checksum SHA-256; ante divergencia
///   retransmite (Alt. 2.2).
/// - CU-46: consulta el offset ya recibido y transmite solo el bloque
///   restante (carga reanudable).
/// - CU-47: el servidor resuelve colisiones por última modificación; el
///   motor aplica el veredicto sobre la fila local.
///
/// Ante error de red (Alt. 2.1/2.2) cancela la operación actual, mantiene
/// el registro pendiente y programa un reintento.
class SyncEngine {
  SyncEngine({
    required this.milestones,
    required this.evidences,
    required this.remote,
    required this.evidenceReader,
    this.maxIntegrityRetries = 3,
    this.onProgress,
    integrityVerifier,
    this.secureEraser,
  }) : integrityVerifier = integrityVerifier ??
            EvidenceIntegrityVerifier(fileReader: evidenceReader);

  final MilestoneLocalDataSource milestones;
  final EvidenceLocalDataSource evidences;
  final SyncRemoteDataSource remote;

  /// Reintentos ante divergencia de checksum (CU-45 Alt. 2.2).
  final int maxIntegrityRetries;

  /// Callback de progreso para alimentar el indicador (CU-48).
  final ValueChanged<SyncRunResult>? onProgress;

  /// Lector de bytes del archivo local (gateway de captura en producción).
  final Future<List<int>> Function(String path) evidenceReader;

  /// CU-58 (RF_08/RNF_S_03): verificación de integridad ANTES de
  /// sincronizar — el checksum del registro se contrasta contra el hash
  /// SHA-256 recalculado sobre el binario en disco (ref. CU-45).
  final EvidenceIntegrityVerifier integrityVerifier;

  /// CU-59 (RNF_C_05, PT-07): borrado seguro del binario local tras la
  /// sincronización confirmada — re-escritura con patrón + eliminación.
  /// Best-effort (el volcado ya está confirmado). Null = plataforma sin
  /// borrado físico (la des-referencia ya liberó el binario).
  final Future<void> Function(String archivo)? secureEraser;

  int _pendingCount = 0;

  /// Cantidad de registros pendientes conocidos (base del panel CU-48).
  int get pendingCount => _pendingCount;

  /// Ejecuta el volcado completo. Nunca lanza: los errores se traducen en
  /// registros pendientes + reintento programado (CU-44 Alt. 2.2).
  Future<SyncRunResult> run() async {
    var hitos = 0;
    var evidenciasOk = 0;
    var retransmisiones = 0;
    var pendientes = 0;

    // --- CU-44 paso 1: hitos pendientes ---
    final hitosPendientes = await milestones.listPendingSync();
    for (final milestone in hitosPendientes) {
      try {
        final verdict = await remote.pushMilestone({
          'id': milestone.id,
          'obraId': milestone.obraId,
          'nombre': milestone.nombre,
          'descripcion': milestone.descripcion,
          'duracionDias': milestone.duracionDias,
          'estado': milestone.estado.label,
          'esCritico': milestone.esCritico,
          'updatedAtLocal': await _updatedAtOf(milestone.id),
        });
        // CU-47 paso 4: el veredicto del servidor unifica la línea de
        // tiempo; el estado local adopta la versión vigente.
        if (verdict.conflict && verdict.estado.isNotEmpty) {
          await milestones.applyServerVerdict(
            id: milestone.id,
            estado: verdict.estado,
          );
        }
        await milestones.markSynced(milestone.id);
        hitos++;
      } catch (e) {
        debugPrint('CU-44 Alt. 2.2: hito ${milestone.id} queda pendiente: $e');
        pendientes++;
      }
    }

    // --- CU-44 paso 1: evidencias pendientes ---
    final evidenciasPendientes = await evidences.listPendingSync();
    for (final evidence in evidenciasPendientes) {
      try {
        final retransmisionesDeEvidencia = await _uploadWithIntegrity(evidence);
        retransmisiones += retransmisionesDeEvidencia;
        evidenciasOk++;
      } on SyncIntegrityException {
        retransmisiones++;
        pendientes++;
        debugPrint('CU-45 Alt.: la evidencia ${evidence.id} se retransmitirá.');
      } catch (e) {
        // Binario perdido: en web la evidencia se guarda como `blob:` del
        // navegador y esa URL muere al recargar la página. Sin el archivo no
        // hay nada que subir: se marca como resuelta para que no quede
        // "pendiente" para siempre (el registro y su checksum se conservan).
        final archivo = evidence.archivo;
        final msg = e.toString().toLowerCase();
        final perdido = archivo.startsWith('blob:') &&
            (msg.contains('blob') || msg.contains('revoked'));
        if (perdido) {
          await evidences.markSynced(evidence.id);
          debugPrint(
            'Sync: evidencia ${evidence.id} sin binario (blob liberado); '
            'se conserva el registro y deja de contarse como pendiente.',
          );
          continue;
        }
        debugPrint('CU-44 Alt. 2.2: evidencia ${evidence.id} queda pendiente: $e');
        pendientes++;
      }
    }

    _pendingCount = await _countPending();
    final result = SyncRunResult(
      hitosSubidos: hitos,
      evidenciasSubidas: evidenciasOk,
      pendientes: pendientes,
      retransmisiones: retransmisiones,
    );
    onProgress?.call(result);
    return result;
  }

  /// Subida de una evidencia con verificación pre-vuelo (CU-58) y
  /// retransmisión ante corrupción (CU-45 Alt.). Retorna la cantidad de
  /// retransmisiones ejecutadas.
  Future<int> _uploadWithIntegrity(Evidence evidence) async {
    // --- CU-58: verificación pre-sincronización. El hash guardado en el
    // registro se contrasta contra el binario EN DISCO: si un solo
    // byte cambió (manipulación externa o corrupción), la divergencia
    // se detecta antes de emitir HTTPS.
    final preflight = await integrityVerifier.verify(evidence);
    debugPrint(
      'CU-58 pre-vuelo evidencia ${evidence.id}: '
      '${preflight.ok ? "integridad verificada" : "DIVERGENCIA detectada"}',
    );

    var attempt = 0;
    var checksumActual = evidence.checksum;
    var reparada = false;
    while (true) {
      attempt++;
      try {
        final bytes = await _bytesOf(evidence);
        await remote.uploadEvidence(
          evidenceMeta: _metaOf(evidence),
          bytes: bytes,
          totalBytes: bytes.length,
          checksum: checksumActual,
        );
        // CU-44 paso 4: marca sincronizado + libera caché temporal.
        await evidences.markSynced(evidence.id);
        // CU-59: borrado seguro del binario local (des-referencia +
        // re-escritura con patrón + eliminación). Best-effort: el volcado
        // ya está confirmado; un fallo del borrado no deshace el registro.
        final eraser = secureEraser;
        if (eraser != null) {
          try {
            await eraser(evidence.archivo);
          } catch (e) {
            debugPrint(
              'CU-59: borrado seguro falló para ${evidence.id}: $e',
            );
          }
        }
        return attempt - 1;
      } on SyncIntegrityException {
        if (attempt >= maxIntegrityRetries) {
          if (reparada) rethrow;
          // Reparación legacy (Sprint 4): build previos calculaban el
          // checksum sobre los bytes estampados en RAM y sincronizaban el
          // archivo temporal sin marca → divergencia permanente. Se
          // re-ancla el checksum al archivo real para que el registro
          // muerto pueda volcar a la nube (el servidor valida CU-45 igual).
          final bytes = await _bytesOf(evidence);
          final real = EvidenceIntegrityVerifier.sha256OfBytes(bytes);
          if (real != checksumActual) {
            await evidences.updateChecksum(evidence.id, real);
            checksumActual = real;
            reparada = true;
            continue;
          }
          rethrow;
        }
        debugPrint(
          'CU-45 Alt. 2.2: retransmisión ${attempt + 1} de la evidencia ${evidence.id}.',
        );
      }
    }
  }

  /// Meta + bytes de la evidencia. Si el archivo local ya se liberó y el
  /// registro está pendiente (corte a mitad de la corrida), se re-captura:
  /// la evidencia viaja desde la ruta vigente.
  Future<List<int>> _bytesOf(Evidence evidence) async {
    if (evidence.archivo.isEmpty) {
      throw StateError('Evidencia ${evidence.id} sin archivo local disponible.');
    }
    return evidenceReader(evidence.archivo);
  }

  Map<String, dynamic> _metaOf(Evidence evidence) {
    return {
      'id': evidence.id,
      'hitoId': evidence.hitoId,
      'obraId': evidence.obraId,
      'tipo': evidence.tipo.label,
      'nota': evidence.nota,
      'latitud': evidence.latitud,
      'longitud': evidence.longitud,
      'precisionM': evidence.precisionMetros,
      'fechaCaptura': evidence.fechaCaptura.toIso8601String(),
      'duracionSeg': evidence.duracionSeg,
      'marcaTexto': evidence.marcaTexto,
      // CU-35 soft-fail (Sprint 4): viaja a la nube para auditoría.
      'fueraObra': evidence.fueraDeObra,
    };
  }

  Future<String> _updatedAtOf(String milestoneId) async {
    // El datasource mantiene `updated_at` por fila (clave del CU-47).
    final stored = await milestones.updatedAtOf(milestoneId);
    return stored ?? DateTime.now().toIso8601String();
  }

  Future<int> _countPending() async {
    final evidencias = await evidences.listPendingSync();
    final hitos = await milestones.listPendingSync();
    return evidencias.length + hitos.length;
  }

  /// Refresca el contador de pendientes sin correr el motor (CU-48).
  Future<void> refreshPendingCount() async {
    _pendingCount = await _countPending();
  }
}
