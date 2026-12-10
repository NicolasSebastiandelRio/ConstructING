"""Genera el Manual de Usuario de ConstructING en DOCX.

Basado en las etiquetas reales de la interfaz (frontend/lib/features).
"""

from datetime import date

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

# --- Paleta corporativa -----------------------------------------------------
ROJO = RGBColor(0x8B, 0x1A, 0x1A)
ORO = RGBColor(0xB0, 0x8A, 0x2E)
GRIS = RGBColor(0x33, 0x33, 0x33)
GRIS_CLARO = RGBColor(0x66, 0x66, 0x66)
CREMA = "F5F0E6"
GRIS_FONDO = "EFEFEF"

FUENTE_TITULO = "Georgia"
FUENTE_CUERPO = "Calibri"


def sombrear_celda(celda, hex_color):
    """Aplica color de fondo a una celda."""
    tc_pr = celda._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def borde_inferior(parrafo, color="B08A2E", tamano=8):
    """Línea decorativa debajo de un párrafo."""
    p_pr = parrafo._p.get_or_add_pPr()
    bordes = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(tamano))
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    bordes.append(bottom)
    p_pr.append(bordes)


def campo_pagina(parrafo):
    """Inserta el campo PAGE (número de página) en el pie."""
    run = parrafo.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)


def configurar_estilos(doc):
    normal = doc.styles["Normal"]
    normal.font.name = FUENTE_CUERPO
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = GRIS
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15

    for nivel, tamano in ((1, 18), (2, 13), (3, 11.5)):
        estilo = doc.styles[f"Heading {nivel}"]
        estilo.font.name = FUENTE_TITULO
        estilo.font.size = Pt(tamano)
        estilo.font.bold = True
        estilo.font.color.rgb = ROJO if nivel == 1 else ORO
        estilo.paragraph_format.space_before = Pt(18 if nivel == 1 else 12)
        estilo.paragraph_format.space_after = Pt(6)
        estilo.paragraph_format.keep_with_next = True


def h1(doc, texto):
    p = doc.add_heading(texto, level=1)
    borde_inferior(p)
    return p


def h2(doc, texto):
    return doc.add_heading(texto, level=2)


def h3(doc, texto):
    return doc.add_heading(texto, level=3)


def parrafo(doc, texto, negrita=False, cursiva=False, tamano=10.5, color=None,
            alineacion=None, espacio_antes=0, espacio_despues=6):
    p = doc.add_paragraph()
    run = p.add_run(texto)
    run.bold = negrita
    run.italic = cursiva
    run.font.size = Pt(tamano)
    run.font.name = FUENTE_CUERPO
    if color is not None:
        run.font.color.rgb = color
    if alineacion is not None:
        p.alignment = alineacion
    p.paragraph_format.space_before = Pt(espacio_antes)
    p.paragraph_format.space_after = Pt(espacio_despues)
    return p


def vineta(doc, texto, nivel=0):
    estilo = "List Bullet" if nivel == 0 else "List Bullet 2"
    p = doc.add_paragraph(texto, style=estilo)
    p.paragraph_format.space_after = Pt(3)
    for run in p.runs:
        run.font.size = Pt(10.5)
        run.font.name = FUENTE_CUERPO
    return p


def pasos(doc, items):
    """Lista numerada manual (evita depender de la numeración de Word)."""
    for i, texto in enumerate(items, start=1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.first_line_indent = Cm(-0.75)
        p.paragraph_format.space_after = Pt(7)
        num = p.add_run(f"{i}.  ")
        num.bold = True
        num.font.color.rgb = ORO
        num.font.size = Pt(10.5)
        cuerpo = p.add_run(texto)
        cuerpo.font.size = Pt(10.5)
        cuerpo.font.name = FUENTE_CUERPO


def nota(doc, titulo, texto, color_fondo=CREMA):
    """Recuadro destacado de una celda."""
    tabla = doc.add_table(rows=1, cols=1)
    tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
    celda = tabla.cell(0, 0)
    celda.width = Cm(15.5)
    sombrear_celda(celda, color_fondo)
    p = celda.paragraphs[0]
    r = p.add_run(f"{titulo}  ")
    r.bold = True
    r.font.size = Pt(10)
    r.font.color.rgb = ROJO
    r2 = p.add_run(texto)
    r2.font.size = Pt(10)
    r2.font.name = FUENTE_CUERPO
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return tabla


def tabla(doc, encabezados, filas, anchos=None):
    t = doc.add_table(rows=1, cols=len(encabezados))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    cabecera = t.rows[0].cells
    for i, texto in enumerate(encabezados):
        sombrear_celda(cabecera[i], "8B1A1A")
        p = cabecera[i].paragraphs[0]
        r = p.add_run(texto)
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        r.font.name = FUENTE_CUERPO
    for idx, fila in enumerate(filas):
        celdas = t.add_row().cells
        for i, valor in enumerate(fila):
            if idx % 2 == 1:
                sombrear_celda(celdas[i], GRIS_FONDO)
            p = celdas[i].paragraphs[0]
            r = p.add_run(str(valor))
            r.font.size = Pt(9.5)
            r.font.name = FUENTE_CUERPO
            r.font.color.rgb = GRIS
    if anchos:
        for fila in t.rows:
            for i, ancho in enumerate(anchos):
                fila.cells[i].width = Cm(ancho)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


# ===========================================================================
#  DOCUMENTO
# ===========================================================================
doc = Document()
configurar_estilos(doc)

seccion = doc.sections[0]
seccion.page_height = Cm(29.7)
seccion.page_width = Cm(21.0)
seccion.left_margin = Cm(2.4)
seccion.right_margin = Cm(2.4)
seccion.top_margin = Cm(2.2)
seccion.bottom_margin = Cm(2.0)

# Pie de página
pie = seccion.footer.paragraphs[0]
pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
run_pie = pie.add_run("ConstructING · Manual de Usuario · Página ")
run_pie.font.size = Pt(8.5)
run_pie.font.color.rgb = GRIS_CLARO
campo_pagina(pie)

# ---------------------------------------------------------------- PORTADA --
for _ in range(3):
    doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("CONSTRUCTING")
r.font.name = FUENTE_TITULO
r.font.size = Pt(34)
r.bold = True
r.font.color.rgb = ROJO
p.paragraph_format.space_after = Pt(2)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Registrando Imperios")
r.font.name = FUENTE_TITULO
r.font.size = Pt(13)
r.italic = True
r.font.color.rgb = ORO
p.paragraph_format.space_after = Pt(30)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("MANUAL DE USUARIO")
r.font.name = FUENTE_TITULO
r.font.size = Pt(26)
r.bold = True
r.font.color.rgb = GRIS
p.paragraph_format.space_after = Pt(6)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Sistema de gestión y certificación de avance de obra")
r.font.size = Pt(12)
r.font.color.rgb = GRIS_CLARO
p.paragraph_format.space_after = Pt(60)

tabla(
    doc,
    ["Dato", "Detalle"],
    [
        ["Producto", "ConstructING — Aplicación web de gestión de obra"],
        ["Versión del documento", "1.0 (entrega final)"],
        ["Versión del sistema", "MVP FINAL"],
        ["Fecha", date.today().strftime("%d/%m/%Y")],
        ["Autor", "Nicolás Sebastián del Río"],
        ["Destinatario", "Cátedra SIP 2026 — P02"],
        ["Sitio en producción", "https://constructing-three.vercel.app"],
    ],
    anchos=[5.0, 11.5],
)

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ----------------------------------------------------------------- ÍNDICE --
h1(doc, "Índice")
indice = [
    ("1.", "Introducción", "Propósito, alcance y glosario"),
    ("2.", "Acceso al sistema", "Requisitos, roles y permisos"),
    ("3.", "Primeros pasos", "Registro, inicio de sesión y recuperación de clave"),
    ("4.", "La interfaz en general", "Cabecera, campana, nube de sincronización y perfil"),
    ("5.", "Guía del Profesional Responsable", "Obras, hitos, evidencias y certificación"),
    ("6.", "Guía del Propietario", "Seguimiento, evidencias y firma del acta"),
    ("7.", "Notificaciones", "Bandeja, alertas y preferencias"),
    ("8.", "Dashboard de Obras", "Consolidado, gráfico y alertas"),
    ("9.", "Sincronización y trabajo sin conexión", "Estado, panel y resolución de pendientes"),
    ("10.", "Preguntas frecuentes", "Dudas habituales"),
    ("11.", "Solución de problemas", "Mensajes y qué hacer"),
    ("12.", "Buenas prácticas", "Recomendaciones de uso"),
    ("A.", "Anexo A — Credenciales de prueba", "Cuentas para evaluar el sistema"),
]
for num, titulo, detalle in indice:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.first_line_indent = Cm(-0.6)
    r = p.add_run(f"{num}  ")
    r.bold = True
    r.font.color.rgb = ORO
    r.font.size = Pt(10.5)
    r2 = p.add_run(titulo)
    r2.bold = True
    r2.font.size = Pt(10.5)
    r2.font.color.rgb = GRIS
    r3 = p.add_run(f" — {detalle}")
    r3.font.size = Pt(9.5)
    r3.font.color.rgb = GRIS_CLARO

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ------------------------------------------------------------ 1. INTRODUC --
h1(doc, "1. Introducción")

h2(doc, "1.1 Propósito")
parrafo(
    doc,
    "Este manual describe cómo utilizar ConstructING desde la perspectiva de sus dos "
    "tipos de usuario: el Propietario, que contrata y supervisa una obra, y el "
    "Profesional Responsable, que ejecuta y certifica el avance. El documento recorre "
    "el sistema de principio a fin: desde el registro de la cuenta hasta la firma del "
    "acta de conformidad de una etapa.",
)
parrafo(
    doc,
    "Está pensado para leerse de forma lineal la primera vez y como material de "
    "consulta después: cada sección describe una pantalla concreta y los pasos para "
    "operar con ella.",
)

h2(doc, "1.2 Alcance")
parrafo(doc, "El sistema cubre las siguientes capacidades:")
for item in [
    "Registro e ingreso con roles diferenciados (Propietario y Profesional).",
    "Alta y administración de obras, con ficha técnica y ubicación geográfica.",
    "Hoja de Ruta de la obra: hitos, duración, dependencias y ruta crítica.",
    "Registro de avance y evidencias fotográficas con marca de agua verificable.",
    "Certificación de etapas mediante doble firma y generación del acta en PDF.",
    "Notificaciones al propietario por cada avance del profesional.",
    "Auditoría de las acciones críticas y sincronización con la nube.",
    "Consolidado general en el Dashboard de Obras.",
]:
    vineta(doc, item)

h2(doc, "1.3 Glosario")
tabla(
    doc,
    ["Término", "Significado en el sistema"],
    [
        ["Obra / Proyecto", "Construcción registrada por el profesional y vinculada a un propietario."],
        ["Hito", "Etapa de la obra (por ejemplo, Fundaciones o Estructura), con duración y estado."],
        ["Hoja de Ruta", "Listado ordenado de los hitos de una obra con sus fechas y estados."],
        ["Ruta crítica", "Cadena de hitos cuya demora retrasa la fecha de fin de la obra."],
        ["Evidencia", "Foto o registro que prueba el avance de un hito, con marca de agua."],
        ["Marca de agua", "Sello incorporado a la imagen con fecha, ubicación y huella digital."],
        ["Acta de conformidad", "Documento PDF que certifica el cierre de una etapa con dos firmas."],
        ["Conformidad", "Firma que da una de las partes para aceptar el cierre de una etapa."],
        ["Sincronización", "Envío de los datos guardados en el dispositivo hacia la nube."],
        ["Checksum", "Huella digital que permite verificar que una evidencia no fue alterada."],
    ],
    anchos=[4.6, 11.9],
)

# ------------------------------------------------------------- 2. ACCESO --
h1(doc, "2. Acceso al sistema")

h2(doc, "2.1 Requisitos")
for item in [
    "Navegador actualizado: Google Chrome, Microsoft Edge o Mozilla Firefox (últimas versiones).",
    "Conexión a Internet para iniciar sesión y sincronizar. El trabajo diario puede continuar sin conexión.",
    "Cámara o galería del dispositivo para adjuntar evidencias.",
    "Permiso de ubicación del navegador si se desea registrar la geolocalización de la captura.",
]:
    vineta(doc, item)

h2(doc, "2.2 Dirección de acceso")
parrafo(doc, "El sistema se utiliza desde el navegador, sin instalación:", negrita=False)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("https://constructing-three.vercel.app")
r.bold = True
r.font.size = Pt(13)
r.font.color.rgb = ROJO
p.paragraph_format.space_after = Pt(10)

nota(
    doc,
    "Importante:",
    "siempre debe abrirse la misma dirección y trabajarse en el mismo navegador. Los "
    "datos de la obra (hitos, evidencias y firmas) se guardan en el dispositivo y se "
    "envían a la nube desde allí.",
)

h2(doc, "2.3 Roles y permisos")
tabla(
    doc,
    ["Acción", "Propietario", "Profesional"],
    [
        ["Ver sus obras y la Hoja de Ruta", "Sí", "Sí"],
        ["Crear y editar obras", "No", "Sí"],
        ["Crear, editar y eliminar hitos", "No", "Sí"],
        ["Registrar avance de un hito", "No", "Sí"],
        ["Capturar y consultar evidencias", "Solo consultar", "Sí"],
        ["Iniciar la certificación de una etapa", "No", "Sí"],
        ["Firmar el acta de conformidad", "Sí", "Sí"],
        ["Descargar el acta en PDF", "Sí", "Sí"],
        ["Ver el registro de auditoría", "Sí", "Sí"],
        ["Archivar una obra terminada", "No", "Sí"],
        ["Gestionar usuarios del sistema", "No", "Sí"],
    ],
    anchos=[8.6, 3.9, 4.0],
)

# ------------------------------------------------------- 3. PRIMEROS PASOS --
h1(doc, "3. Primeros pasos")

h2(doc, "3.1 Registro de una cuenta")
parrafo(
    doc,
    "En la pantalla de bienvenida se ofrecen dos accesos: uno para Propietarios y otro "
    "para Profesionales. Ambos llevan a la misma pantalla de registro, donde debe "
    "elegirse el rol.",
)
pasos(
    doc,
    [
        "En la pantalla de bienvenida, pulsar «Regístrate» en la sección que corresponda al rol.",
        "Completar «Nombre y apellido» (es el nombre que verá la otra parte).",
        "Ingresar el «Correo Electrónico» que se usará como usuario.",
        "Definir la «Contraseña» y repetirla en «Confirmar Contraseña».",
        "Si el rol es Profesional, completar la «Matrícula» profesional.",
        "Si se recibió un código para vincularse a una obra, ingresarlo en «Código de Invitación (Opcional)».",
        "Confirmar el registro. El sistema informa que la cuenta fue creada y regresa al inicio de sesión.",
    ],
)
nota(
    doc,
    "Contraseña segura:",
    "debe tener al menos 8 caracteres e incluir mayúsculas, minúsculas y números. El "
    "sistema rechaza las contraseñas que no cumplen esta política.",
)

h2(doc, "3.2 Inicio de sesión")
pasos(
    doc,
    [
        "En la pantalla de bienvenida, pulsar «Iniciar Sesión» en la sección del rol.",
        "Ingresar el «Correo Electrónico» y la «Contraseña».",
        "Pulsar «Ingresar».",
    ],
)
parrafo(
    doc,
    "Si los datos son correctos, el sistema abre el panel principal: «Mis Proyectos» "
    "para el Propietario y «Gestión de Obras» para el Profesional. En la esquina "
    "superior derecha se muestra el nombre de la persona con la leyenda «Hola, » seguida "
    "de su nombre y apellido.",
)

h2(doc, "3.3 Recuperación de contraseña")
parrafo(
    doc,
    "Si no se recuerda la contraseña, el sistema permite restablecerla mediante un "
    "código temporal.",
)
pasos(
    doc,
    [
        "En el inicio de sesión, pulsar el enlace «¿Olvidaste tu contraseña?» / «Recuperar acceso».",
        "Escribir el «Correo Electrónico» asociado a la cuenta y pulsar «Enviar Código de Recuperación».",
        "Revisar la casilla de correo: llegará un mensaje con un «Código Temporal (6 dígitos)».",
        "En la aplicación, ingresar el código recibido y la nueva contraseña.",
        "Confirmar. El sistema informa «Contraseña actualizada con éxito» y vuelve al inicio de sesión.",
    ],
)
nota(
    doc,
    "Si el correo no llega:",
    "verificar la carpeta de correo no deseado. Por seguridad, el sistema responde "
    "siempre de la misma manera, exista o no la cuenta indicada.",
)

h2(doc, "3.4 Cierre de sesión")
parrafo(
    doc,
    "Pulsar el círculo con las iniciales en la esquina superior derecha. Se abre una "
    "tarjeta con el nombre, el correo y el rol de la persona, y la opción «Cerrar "
    "Sesión». Confirmar en el diálogo para salir.",
)

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# --------------------------------------------------------- 4. LA INTERFAZ --
h1(doc, "4. La interfaz en general")

parrafo(
    doc,
    "Todas las pantallas comparten una cabecera superior con el título de la sección y, "
    "a la derecha, un conjunto de indicadores y accesos rápidos.",
)
tabla(
    doc,
    ["Elemento", "Icono", "Función"],
    [
        ["Sincronización", "Nube", "Muestra si hay cambios pendientes de subir. Al pulsarlo se abre el detalle y la opción «Sincronizar Ahora»."],
        ["Dashboard", "Gráfico ascendente", "Abre el «Dashboard de Obras» con el consolidado general."],
        ["Notificaciones", "Campana con número", "Abre la bandeja de alertas. El número indica las no leídas."],
        ["Perfil", "Círculo con iniciales", "Muestra el saludo «Hola, » con el nombre, el correo, el rol y «Cerrar Sesión»."],
    ],
    anchos=[3.6, 3.2, 9.7],
)
nota(
    doc,
    "Convención de color:",
    "los títulos se muestran en dorado, los estados críticos en rojo y los textos "
    "secundarios en gris claro. Los botones principales de acción son rojos con texto "
    "blanco.",
)

# ------------------------------------------------------------ 5. PROFESIONAL --
h1(doc, "5. Guía del Profesional Responsable")

parrafo(
    doc,
    "El Profesional es quien crea y administra las obras, registra el avance mediante "
    "evidencias y promueve la certificación de cada etapa. Su pantalla principal se "
    "denomina «Gestión de Obras».",
)

h2(doc, "5.1 Panel de obras")
parrafo(
    doc,
    "El listado muestra todas las obras con su nombre, dirección, fecha de inicio y una "
    "barra de progreso. En la parte superior hay dos filtros:",
)
vineta(doc, "«Activas»: obras en curso (por defecto).")
vineta(doc, "«Archivadas»: historial de obras terminadas, de solo lectura.")
parrafo(
    doc,
    "Al tocar una tarjeta se abre la ficha de la obra con tres pestañas: «Hoja de Ruta», "
    "«Avance» y «Auditoría».",
)

h2(doc, "5.2 Crear una obra")
pasos(
    doc,
    [
        "En «Gestión de Obras», pulsar el botón «+ Nueva Obra».",
        "Completar el nombre de la obra, la dirección y la fecha de inicio.",
        "Agregar una descripción general del proyecto.",
        "Indicar el «Correo Electrónico del Propietario» para vincular la obra a su cuenta.",
        "Opcionalmente, registrar la ubicación de la obra (coordenadas) que se usará como referencia.",
        "Pulsar «Crear Proyecto». La obra aparece en el listado.",
    ],
)
nota(
    doc,
    "Vinculación con el propietario:",
    "el correo indicado debe corresponder a una cuenta de Propietario ya registrada. "
    "La obra aparecerá automáticamente en «Mis Proyectos» de esa persona.",
)

h2(doc, "5.3 Ficha técnica de la obra")
parrafo(doc, "La ficha muestra, en este orden:")
for item in [
    "Estado actual de la obra (En Planificación, En Ejecución, Completado o Archivado).",
    "Ubicación y fecha de inicio.",
    "Fin estimado según la ruta crítica.",
    "Descripción del proyecto.",
    "Propietario vinculado (correo).",
    "Ubicación GPS registrada como ancla de la obra, si existe.",
]:
    vineta(doc, item)

h2(doc, "5.4 Añadir un hito a la Hoja de Ruta")
parrafo(
    doc,
    "La Hoja de Ruta es la columna vertebral de la obra: cada hito representa una etapa "
    "con duración en días. El sistema calcula automáticamente las fechas y la ruta "
    "crítica.",
)
pasos(
    doc,
    [
        "Dentro de la obra, pulsar «+ AÑADIR HITO».",
        "Escribir el nombre del hito (por ejemplo, «Fundaciones»).",
        "Agregar una descripción o detalle técnico de la etapa.",
        "Indicar la duración estimada en días.",
        "Confirmar. El hito se agrega al final de la Hoja de Ruta.",
    ],
)
parrafo(
    doc,
    "Cada tarjeta de hito muestra su estado, la duración, las fechas de inicio y fin "
    "estimados, los días restantes y, cuando corresponde, la insignia «CRÍTICA» en rojo.",
)

h2(doc, "5.5 Editar o eliminar un hito")
pasos(
    doc,
    [
        "Pulsar el botón de edición (ícono de lápiz) sobre la tarjeta del hito.",
        "Modificar el nombre, la descripción o la duración y confirmar con «Guardar».",
        "Para eliminarlo, pulsar el ícono de papelera y confirmar en el diálogo «Eliminar».",
    ],
)
nota(
    doc,
    "Mientras se edita un hito:",
    "el propietario recibe una notificación informando que uno de los hitos de su obra "
    "fue modificado, incluso si el cambio todavía no se sincronizó.",
)

h2(doc, "5.6 Dependencias y ruta crítica")
parrafo(
    doc,
    "Un hito puede depender de otro anterior: hasta que el primero no se completa, el "
    "segundo mantiene su fecha condicionada. Para configurarlo:",
)
pasos(
    doc,
    [
        "Pulsar el botón de dependencias (ícono de enlace) en la tarjeta del hito.",
        "Seleccionar los hitos que deben completarse antes.",
        "Confirmar. El sistema recalcula las fechas y marca la insignia «CRÍTICA» en los hitos que afectan el fin de la obra.",
    ],
)

h2(doc, "5.7 Registrar el avance de un hito")
pasos(
    doc,
    [
        "Pulsar «Actualizar Estado» en la tarjeta del hito.",
        "Elegir el nuevo estado: «Pendiente», «En Ejecución» o «Certificado».",
        "Confirmar. El cambio se refleja de inmediato en la Hoja de Ruta.",
    ],
)
nota(
    doc,
    "Cierre formal:",
    "para pasar un hito a «Certificado» no alcanza con cambiar el estado: es necesario "
    "atravesar el flujo de «Certificar Etapa» con la doble firma (ver 5.10).",
)

h2(doc, "5.8 Capturar una evidencia")
pasos(
    doc,
    [
        "En la tarjeta del hito, pulsar el botón de evidencia (ícono de cámara).",
        "Elegir el tipo de evidencia y adjuntar la imagen desde la cámara o desde la galería.",
        "Esperar a que el sistema obtenga la ubicación. Si el navegador lo solicita, permitir el acceso.",
        "Agregar una «Nota técnica» si hace falta describir lo que muestra la imagen.",
        "Confirmar. El sistema estampa la marca de agua y guarda la evidencia.",
    ],
)
parrafo(doc, "La marca de agua incorpora, sobre la propia imagen:")
for item in [
    "La obra y el hito al que pertenece.",
    "La fecha y hora de la captura.",
    "Las coordenadas y la precisión del dispositivo.",
    "Una huella digital (checksum) que permite verificar que la imagen no fue alterada.",
]:
    vineta(doc, item)
nota(
    doc,
    "Si no hay señal GPS:",
    "la captura continúa usando la ubicación de referencia de la obra y la marca de agua "
    "lo deja aclarado. Si la obra no tiene coordenadas registradas, el sistema informa "
    "que no es posible ubicar la evidencia.",
)

h2(doc, "5.9 Consultar la galería de evidencias")
parrafo(
    doc,
    "El botón de la galería (ícono de imagen) abre las evidencias del hito. Cada registro "
    "permite ver la imagen ampliada, su marca de agua, la fecha, la ubicación y el estado "
    "de sincronización (local o en la nube).",
)

h2(doc, "5.10 Certificar una etapa (doble firma)")
parrafo(
    doc,
    "La certificación es el acto formal que cierra una etapa. Intervienen las dos partes: "
    "primero firma el profesional, luego el propietario.",
)
pasos(
    doc,
    [
        "En la tarjeta del hito, pulsar «CERTIFICAR ETAPA».",
        "Revisar la pantalla «Certificación de Etapa»: detalle técnico, evidencias y datos del acta.",
        "Firmar con el dedo o el mouse en el recuadro de firma.",
        "Confirmar. El sistema sella la primera firma y el hito queda en estado «Esperando la conformidad del profesional» o «Esperando su firma», según corresponda.",
        "Avisar al propietario para que ingrese y firme (recibirá una notificación automática).",
    ],
)
nota(
    doc,
    "Requisito previo:",
    "un hito debe tener al menos una evidencia registrada para poder certificarse. Sin "
    "evidencias, el sistema lo impide.",
)

h2(doc, "5.11 Obtener el acta de conformidad")
parrafo(
    doc,
    "Cuando ambas firmas están registradas, el sistema genera el «Acta de Conformidad "
    "Técnica» y habilita el botón «Descargar Acta PDF». El documento incluye los datos "
    "de la obra, del hito, las evidencias asociadas, las dos firmas y su huella digital "
    "de integridad.",
)

h2(doc, "5.12 Consultar la auditoría")
parrafo(
    doc,
    "La pestaña «Auditoría» muestra el registro cronológico de las acciones críticas "
    "realizadas sobre la obra: creación y modificación de hitos, carga de evidencias, "
    "certificaciones y firmas. Cada entrada indica qué se hizo y cuándo.",
)

h2(doc, "5.13 Archivar una obra terminada")
pasos(
    doc,
    [
        "Asegurarse de que la obra esté en estado «Completado».",
        "Pulsar «ARCHIVAR PROYECTO» y confirmar.",
        "La obra pasa al filtro «Archivadas» del listado, donde queda como historial de solo lectura.",
    ],
)
nota(
    doc,
    "Solo obras completadas:",
    "el sistema no permite archivar una obra en ejecución. Si se archivó por error, un "
    "administrador puede restaurarla conservando todo su historial.",
)

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ------------------------------------------------------------ 6. PROPIETARIO --
h1(doc, "6. Guía del Propietario")

parrafo(
    doc,
    "El Propietario supervisa la obra sin intervenir en la ejecución. Su pantalla "
    "principal es «Mis Proyectos», donde ve únicamente las obras que tiene vinculadas.",
)

h2(doc, "6.1 Mis Proyectos")
parrafo(
    doc,
    "Cada tarjeta muestra el nombre de la obra, la dirección, la fecha de inicio y una "
    "barra con el progreso de certificación. Los filtros «Activas» y «Archivadas» "
    "permiten alternar entre las obras en curso y el historial.",
)
pasos(
    doc,
    [
        "Ingresar con la cuenta de Propietario.",
        "En «Mis Proyectos», pulsar la tarjeta de la obra que se quiere revisar.",
        "Recorrer la ficha técnica y luego la «Hoja de Ruta».",
    ],
)

h2(doc, "6.2 Seguir la Hoja de Ruta")
parrafo(
    doc,
    "La Hoja de Ruta muestra cada etapa con su estado. Los estados posibles son:")
tabla(
    doc,
    ["Estado", "Significado"],
    [
        ["Pendiente", "La etapa todavía no comenzó."],
        ["En Ejecución", "La etapa está en curso."],
        ["Esperando su firma", "El profesional ya firmó y falta la conformidad del propietario."],
        ["Certificado", "La etapa fue cerrada con las dos firmas y su acta generada."],
    ],
    anchos=[4.6, 11.9],
)

h2(doc, "6.3 Revisar las evidencias")
pasos(
    doc,
    [
        "En la tarjeta del hito, pulsar el botón de evidencias.",
        "Seleccionar una evidencia para ampliarla.",
        "Verificar la marca de agua: fecha, ubicación y huella digital.",
    ],
)

h2(doc, "6.4 Firmar la conformidad de una etapa")
pasos(
    doc,
    [
        "Abrir la obra y ubicar el hito que dice «Esperando su firma».",
        "Pulsar el botón de firma que aparece en la tarjeta.",
        "Revisar el detalle de la etapa y las evidencias asociadas.",
        "Firmar en el recuadro y confirmar.",
        "El sistema sella el acta y el hito pasa a «Certificado».",
    ],
)
nota(
    doc,
    "Qué implica firmar:",
    "la firma deja constancia de que la etapa fue revisada y aceptada. El acta queda "
    "sellada con la huella digital de ambas firmas y no puede modificarse después.",
)

h2(doc, "6.5 Descargar el acta")
parrafo(
    doc,
    "Con el acta sellada, el botón «Descargar Acta PDF» guarda el documento en el "
    "dispositivo. Contiene los datos de la obra y del hito, las evidencias, las firmas y "
    "el código de verificación.",
)

h2(doc, "6.6 Historial de obras archivadas")
parrafo(
    doc,
    "El filtro «Archivadas» muestra las obras terminadas. Su contenido es de solo "
    "lectura: se pueden consultar los hitos, las evidencias y las actas, pero no "
    "modificarlos.",
)

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# -------------------------------------------------------- 7. NOTIFICACIONES --
h1(doc, "7. Notificaciones")

h2(doc, "7.1 Bandeja de notificaciones")
parrafo(
    doc,
    "La campana de la cabecera muestra un número con las alertas sin leer. Al pulsarla "
    "se abre la bandeja, ordenada de la más reciente a la más antigua. Cada alerta "
    "indica la obra y el hito al que se refiere y permite abrir la obra directamente.",
)
parrafo(doc, "El sistema genera alertas automáticamente cuando:")
for item in [
    "El profesional carga una evidencia de avance.",
    "El profesional modifica un hito de la obra.",
    "Una etapa queda lista para la firma del propietario.",
    "El propietario firma el acta.",
    "El profesional cierra una etapa.",
    "Un hito de ruta crítica se acerca a su fecha límite sin certificarse.",
]:
    vineta(doc, item)

h2(doc, "7.2 Preferencias de notificación")
parrafo(
    doc,
    "Dentro de la bandeja se puede activar o desactivar la opción «Recibir por correo». "
    "La preferencia afecta únicamente al envío de correo: las alertas dentro de la "
    "aplicación se siguen registrando siempre.",
)

# -------------------------------------------------------------- 8. DASHBOARD --
h1(doc, "8. Dashboard de Obras")
parrafo(
    doc,
    "El Dashboard, accesible desde el ícono de gráfico de la cabecera, presenta el "
    "consolidado de todas las obras del usuario.",
)
tabla(
    doc,
    ["Sección", "Qué muestra"],
    [
        ["Obras activas", "Cantidad de obras en curso."],
        ["Hitos pendientes", "Cantidad de hitos que todavía no fueron certificados."],
        ["Alertas recientes", "Cantidad de notificaciones nuevas."],
        ["Hitos por obra", "Barra por obra con el total de hitos y los certificados."],
        ["Últimas alertas", "Las notificaciones más recientes con su detalle."],
    ],
    anchos=[4.6, 11.9],
)
nota(
    doc,
    "Actualizar el consolidado:",
    "el Dashboard calcula sus cifras al abrirse. Si se crean o certifican hitos mientras "
    "está abierto, usar el botón de actualizar de la barra superior o deslizar hacia "
    "abajo sobre el contenido.",
)

# --------------------------------------------------------- 9. SINCRONIZACIÓN --
h1(doc, "9. Sincronización y trabajo sin conexión")

parrafo(
    doc,
    "ConstructING funciona primero en el dispositivo: los hitos, las evidencias y las "
    "firmas se guardan localmente y luego se envían a la nube. Así se puede trabajar en "
    "obra, sin señal.",
)

h2(doc, "9.1 Estado de sincronización")
tabla(
    doc,
    ["Estado", "Significado"],
    [
        ["Todo sincronizado", "No hay cambios pendientes de subida."],
        ["N pendientes", "Hay N registros esperando conexión para subirse."],
        ["Sincronizando", "La subida está en curso."],
        ["Error de sincronización", "No se pudo completar; se reintentará."],
    ],
    anchos=[4.6, 11.9],
)

h2(doc, "9.2 Sincronizar manualmente")
pasos(
    doc,
    [
        "Pulsar el ícono de la nube en la cabecera.",
        "Revisar el panel con el detalle de lo pendiente.",
        "Pulsar «Sincronizar Ahora».",
        "Verificar que el estado pase a «Todo sincronizado».",
    ],
)

h2(doc, "9.3 Recomendaciones")
for item in [
    "No cerrar la pestaña mientras haya cambios pendientes de sincronizar.",
    "Capturar las evidencias y sincronizar en el mismo momento, con la pestaña abierta.",
    "Si se trabaja sin conexión, sincronizar en cuanto se recupere la señal.",
]:
    vineta(doc, item)

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ------------------------------------------------------------------ 10. FAQ --
h1(doc, "10. Preguntas frecuentes")

faq = [
    (
        "¿Puedo usar el sistema desde el celular?",
        "Sí. La aplicación funciona en el navegador del teléfono. La cámara permite "
        "capturar evidencias directamente.",
    ),
    (
        "¿Por qué el propietario no ve una obra que acabo de crear?",
        "Verificar que el «Correo Electrónico del Propietario» esté escrito correctamente "
        "y corresponda a una cuenta registrada. La vinculación se realiza por ese correo.",
    ),
    (
        "¿Por qué no puedo pasar un hito a «Certificado»?",
        "El cierre se realiza exclusivamente mediante «Certificar Etapa», que exige al "
        "menos una evidencia y la doble firma.",
    ),
    (
        "¿Puedo modificar un hito ya certificado?",
        "No. Al sellarse el acta, el hito y sus evidencias quedan congelados para "
        "preservar la trazabilidad.",
    ),
    (
        "¿Dónde quedan las evidencias?",
        "Se guardan en el dispositivo y se envían a la nube al sincronizar. En la galería "
        "se indica si la evidencia está local o ya respaldada.",
    ),
    (
        "¿Qué pasa si se corta la conexión durante la captura?",
        "La evidencia se guarda igual. Queda pendiente y se envía cuando se sincroniza.",
    ),
    (
        "¿El acta tiene validez como documento?",
        "El acta PDF incluye las firmas y una huella digital que permite verificar que no "
        "fue alterada después de su generación.",
    ),
]
for pregunta, respuesta in faq:
    h3(doc, pregunta)
    parrafo(doc, respuesta)

# ------------------------------------------------------------ 11. PROBLEMAS --
h1(doc, "11. Solución de problemas")
tabla(
    doc,
    ["Mensaje o situación", "Qué hacer"],
    [
        ["«Las credenciales son incorrectas»", "Verificar el correo y la contraseña. Si persiste, usar la recuperación de clave."],
        ["«El correo no puede estar vacío»", "Completar el campo de correo antes de continuar."],
        ["«Código inválido o expirado»", "Solicitar un código nuevo y usarlo antes de que expire."],
        ["«No se pudo obtener la ubicación»", "Revisar el permiso de ubicación del navegador (ícono junto a la dirección). La captura puede continuar con la ubicación de referencia de la obra."],
        ["«La evidencia requiere su checksum»", "Volver a capturar la evidencia: la imagen no se guardó correctamente."],
        ["«El hito está certificado»", "El hito ya fue cerrado con ambas firmas y no admite cambios."],
        ["«Aún no hay evidencias registradas»", "Capturar al menos una evidencia antes de certificar la etapa."],
        ["«Sin conexión»", "El trabajo continúa localmente. Sincronizar cuando se recupere la señal."],
        ["La pantalla queda desactualizada", "Actualizar el consolidado o recargar la página."],
    ],
    anchos=[5.6, 10.9],
)

# --------------------------------------------------------- 12. BUENAS PRÁCTICAS --
h1(doc, "12. Buenas prácticas")
for item in [
    "Registrar los hitos con nombres claros y duraciones realistas: de ello dependen las fechas y la ruta crítica.",
    "Capturar las evidencias en el momento del avance, con la ubicación habilitada.",
    "Sincronizar al terminar cada jornada de trabajo.",
    "Firmar las actas a medida que se notifican, para no acumular etapas sin cerrar.",
    "Usar el Dashboard antes de una reunión de obra para revisar el estado general.",
    "No compartir la contraseña: cada intervención queda registrada en la auditoría con el usuario que la realizó.",
]:
    vineta(doc, item)

# ------------------------------------------------------------------ ANEXO A --
h1(doc, "Anexo A — Credenciales de prueba")
parrafo(
    doc,
    "Para evaluar el sistema se dispone de una cuenta de cada rol, ya vinculadas a obras "
    "de ejemplo:",
)
tabla(
    doc,
    ["Rol", "Correo", "Contraseña"],
    [
        ["Profesional", "docente.profesional@constructing.app", "Constructing2026"],
        ["Propietario", "docente.propietario@constructing.app", "Constructing2026"],
    ],
    anchos=[3.6, 8.2, 4.7],
)
parrafo(
    doc,
    "Por seguridad, se recomienda cambiar la contraseña en el primer ingreso desde "
    "«Recuperar acceso». Las cuentas comparten las obras de ejemplo «Torre Aurora» y "
    "«Edificio Mitre», de modo que la notificación que genera el profesional puede "
    "verse al ingresar como propietario.",
)

pie_final = doc.add_paragraph()
pie_final.alignment = WD_ALIGN_PARAGRAPH.CENTER
pie_final.paragraph_format.space_before = Pt(24)
r = pie_final.add_run("— Fin del Manual de Usuario —")
r.italic = True
r.font.size = Pt(9)
r.font.color.rgb = GRIS_CLARO

salida = r"C:\Users\nicol\ConstructING\docs\manual_usuario\Manual de Usuario - ConstructING.docx"
doc.save(salida)
print(f"OK: {salida}")
