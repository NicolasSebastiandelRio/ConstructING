# Guion de demo — ConstructING (para exponer con el docente)

## Enlaces

- **App:** https://constructing-three.vercel.app
- API: https://constructing-api-production.up.railway.app

## Credenciales de prueba

| Rol | Email | Contraseña |
|---|---|---|
| **Profesional** | `docente.profesional@constructing.app` | `Constructing2026` |
| **Propietario** | `docente.propietario@constructing.app` | `Constructing2026` |

Datos ya cargados en la nube:

- **Torre Aurora** — Av. Santa Fe 3253, CABA · *En Ejecución*
- **Edificio Mitre** — Av. Mitre 1450, Vicente López · *En Planificación*

---

## ⚠️ Regla de oro para la demo

**Hacé toda la demo en el mismo navegador.** Los hitos, las evidencias y las
firmas viven en la base local del dispositivo (IndexedDB); al servidor solo
**suben**. Las obras sí vienen del servidor.

Si el docente entra desde **su** computadora, va a ver las obras pero **la Hoja
de Ruta vacía**. Por eso: se muestra desde tu máquina y, cuando toca el turno
del propietario, se **cierra sesión y se entra con la cuenta del propietario en
el mismo navegador**.

Tampoco recargues la página después de capturar evidencias: los archivos se
guardan como `blob:` del navegador y se pierden al refrescar.

---

## Guion paso a paso (~10 minutos)

### 1. Profesional (2 min)

1. Abrir la app → **Profesional** → iniciar sesión con la cuenta demo.
2. Señalar la **campana** y el **menú de cuenta** (nombre, correo, rol).
3. Entrar a **Torre Aurora** → mostrar ficha técnica y el mapa.

### 2. Hoja de Ruta (3 min)

4. Crear 4–5 hitos: *Fundaciones, Estructura, Mampostería, Instalaciones*.
5. Iniciar **Fundaciones** (Pendiente → En Ejecución).
6. Mostrar la **ruta crítica** y cómo se recalculan las fechas.

### 3. Evidencia (2 min)

7. En el hito → **Capturar foto** o **Elegir de la galería**.
8. En el editor: girar, recortar, **Aplicar recorte**.
9. Mostrar la vista previa con la **marca de agua** (fecha, hito, GPS) y guardar.
10. Mencionar el **checksum SHA-256** y que la marca es inalterable.

### 4. Certificación y doble firma (3 min)

11. **Certificar etapa** → firmar como profesional en pantalla → confirmar.
12. Aparece el aviso *"Acta lista para firmar"* (CU-68).
13. **Cerrar sesión** y entrar como **Propietario** (misma computadora).
14. Señalar la **notificación en la campana**.
15. Abrir la obra → hito → **firmar como propietario**.
16. Descargar el **acta PDF**: logo, datos concisos y las **dos firmas**.

### 5. Auditoría y cierre (1 min)

17. **Reporte de auditoría**: quién, qué, cuándo y dónde (acciones legibles).
18. Cerrar con el modo **offline**: la app sigue funcionando sin señal y
    sincroniza al recuperar red.

---

## Plan B si algo falla

| Situación | Qué hacer |
|---|---|
| La app no carga datos | Verificar que el login se hizo (todas las rutas exigen token desde el 03/12) |
| No aparece el hito en el listado del propietario | Estás en otro navegador: volvé a tu máquina |
| Se recargó la página y la evidencia quedó "pendiente" | Es la limitación conocida de `blob:`; seguir con la certificación (los hitos y actas persisten) |
| Un token viejo da 401 | Cerrar sesión y volver a entrar (el `JWT_SECRET` cambió) |

---

## Estado del entorno (03/12/2026)

- `main` desplegada: Vercel (frontend) + Railway (API) + Supabase (BD).
- **API cerrada con JWT**: solo `/auth/login`, `/auth/register`,
  `/auth/forgot-password`, `/auth/reset-password`, `/` y `/health` son públicas.
- Tests: Flutter **408**, backend **141 unit** + **74 e2e** (`--runInBand`).
