"""Evidencias de la simulación del ciclo lectivo (alumnos ficticios), para compartir.

Lee datos_simulacion/tutor.db y piloto/ciclo/eventos.json y arma, en piloto/ciclo/evidencias/:
  01_informe_ciclo_simulado.pdf   cifras del año, por unidad, router, casos y errores corregidos
  02_hilo_de_un_alumno.pdf        entrega → devolución → nueva versión → aprobada
  03_panel_inicio.png, 04_panel_entregas.png   capturas del panel con el año cargado
  05_relato_de_experiencia.pdf    relato breve en primera persona

Se corre con un python que tenga Playwright:
  PLAYWRIGHT_BROWSERS_PATH=... /ruta/python piloto/evidencias_ciclo.py
"""

import html
import json
import os
import socket
import sqlite3
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
DB = RAIZ / "datos_simulacion" / "tutor.db"
SALIDA = AQUI / "ciclo" / "evidencias"
UNIDADES = [("BIO6-ALIM", "¿Qué comemos y quién lo controla?", "A4"),
            ("BIO6-MEJ", "¿Cómo se mejora una planta?", "A2"),
            ("BIO6-FERM", "Microorganismos que trabajan para nosotros", "A2"),
            ("BIO6-EMP", "De la idea a la empresa biotecnológica", "A2")]
e = html.escape

CSS = """
@page { size: A4; margin: 16mm 15mm; }
* { box-sizing: border-box; }
body { font-family: 'Segoe UI', 'DejaVu Sans', Arial, sans-serif; color: #1d2733; font-size: 10.5pt; line-height: 1.45; margin: 0; }
.banda { background: #fff4d6; border: 1px solid #e6c46a; color: #6b4e00; padding: 6px 10px; border-radius: 6px;
         font-size: 9pt; font-weight: 600; margin-bottom: 12px; }
h1 { font-size: 19pt; margin: 0 0 2px; color: #123b5c; }
h2 { font-size: 12.5pt; color: #123b5c; margin: 16px 0 6px; border-bottom: 2px solid #d7e3ee; padding-bottom: 3px; }
.sub { color: #5a6b7b; margin: 0 0 10px; font-size: 10pt; }
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 10px 0; }
.kpi { background: #f2f6fa; border-radius: 8px; padding: 8px 10px; }
.kpi b { display: block; font-size: 16pt; color: #123b5c; }
.kpi span { font-size: 8.5pt; color: #5a6b7b; }
table { width: 100%; border-collapse: collapse; font-size: 9pt; margin: 4px 0 8px; }
th { background: #123b5c; color: #fff; text-align: left; padding: 4px 6px; font-weight: 600; }
td { border-bottom: 1px solid #e3e9ef; padding: 4px 6px; vertical-align: top; }
tr:nth-child(even) td { background: #f8fafc; }
.num { text-align: right; white-space: nowrap; }
.mail { border: 1px solid #d7e3ee; border-radius: 8px; margin: 8px 0; overflow: hidden; page-break-inside: avoid; }
.mail .cab { background: #f2f6fa; padding: 5px 10px; font-size: 9pt; color: #44515e; }
.mail .cab b { color: #123b5c; }
.mail pre { white-space: pre-wrap; font-family: inherit; margin: 0; padding: 8px 10px; font-size: 9.5pt; }
.alumno .cab { background: #eef7ee; }
.tutor .cab { background: #eaf1fb; }
.nota { display: inline-block; padding: 1px 8px; border-radius: 10px; font-weight: 700; font-size: 9pt; }
.ok { background: #d9ead3; color: #274e13; } .no { background: #fff2cc; color: #7f6000; }
.pie { color: #7a8794; font-size: 8pt; margin-top: 14px; }
p { margin: 4px 0 6px; }
"""


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def pagina(titulo: str, cuerpo: str) -> str:
    return (f"<!doctype html><html lang='es'><head><meta charset='utf-8'><title>{e(titulo)}</title>"
            f"<style>{CSS}</style></head><body>"
            "<div class='banda'>SIMULACIÓN CON ALUMNOS FICTICIOS — nombres, mails y entregas inventados para probar el "
            "agente durante un ciclo lectivo completo (marzo-noviembre 2027). No son datos de alumnos reales.</div>"
            f"{cuerpo}</body></html>")


# ---------------- cifras ----------------

def cifras(con) -> dict:
    q = lambda sql, *a: con.execute(sql, a).fetchone()[0]
    ev = json.loads((AQUI / "ciclo" / "eventos.json").read_text(encoding="utf-8"))
    por_u = []
    for cod, titulo, act in UNIDADES:
        activos = q("""SELECT COUNT(*) FROM alumnos WHERE (baja IS NULL OR baja > (SELECT MIN(fecha) FROM asignaciones WHERE unidad=?))
                       AND inscripto_en <= (SELECT MIN(fecha) FROM asignaciones WHERE unidad=?)""", cod, cod)
        finales = con.execute("""SELECT e.mail, an.nota FROM entregas e JOIN analisis an ON an.entrega_id=e.id
                                 WHERE e.unidad=? AND e.actividad=? AND e.estado='ok' AND an.nota IS NOT NULL
                                 AND e.id = (SELECT MAX(x.id) FROM entregas x JOIN analisis y ON y.entrega_id=x.id
                                             WHERE x.mail=e.mail AND x.unidad=e.unidad AND x.actividad=e.actividad AND x.estado='ok')""",
                              (cod, act)).fetchall()
        primeras = con.execute("""SELECT an.nota FROM entregas e JOIN analisis an ON an.entrega_id=e.id
                                  WHERE e.unidad=? AND e.actividad=? AND e.estado='ok' AND an.nota IS NOT NULL
                                  AND e.id = (SELECT MIN(x.id) FROM entregas x WHERE x.mail=e.mail AND x.unidad=e.unidad
                                              AND x.actividad=e.actividad AND x.estado='ok')""", (cod, act)).fetchall()
        versiones = q("""SELECT COUNT(*) FROM entregas WHERE unidad=? AND actividad=? AND estado='ok'""", cod, act) - len(finales)
        notas = [f["nota"] for f in finales]
        por_u.append({"codigo": cod, "titulo": titulo, "act": act, "activos": activos, "entregaron": len(finales),
                      "aprobados": sum(n >= 7 for n in notas),
                      "aprobados_1ra": sum(f["nota"] >= 7 for f in primeras),
                      "prom_1ra": round(sum(f["nota"] for f in primeras) / len(primeras), 1) if primeras else None,
                      "prom_final": round(sum(notas) / len(notas), 1) if notas else None,
                      "reentregas": versiones})
    caminos = Counter(dict(con.execute("SELECT COALESCE(camino,'?'), COUNT(*) FROM analisis GROUP BY camino").fetchall()))
    llamadas = con.execute("""SELECT COUNT(*) n, COALESCE(SUM(costo_usd),0) c, AVG(ms) ms,
                              SUM(CASE WHEN error != '' THEN 1 ELSE 0 END) err, SUM(invalidas) inv FROM llamadas""").fetchone()
    evaluadas = q("SELECT COUNT(*) FROM analisis")
    return {
        "eventos": ev, "por_unidad": por_u, "caminos": dict(caminos),
        "alumnos": q("SELECT COUNT(*) FROM alumnos"), "mails": ev["mails"],
        "entregas": q("SELECT COUNT(*) FROM entregas"), "evaluadas": evaluadas,
        "cuarentena": q("SELECT COUNT(*) FROM entregas WHERE estado='cuarentena'"),
        "revisar": q("SELECT COUNT(*) FROM analisis WHERE revisar=1"),
        "revisar_motivos": [dict(r) for r in con.execute(
            """SELECT e.nombre, e.unidad, e.actividad, an.revisar_motivo FROM analisis an JOIN entregas e ON e.id=an.entrega_id
               WHERE an.revisar=1 ORDER BY e.marca_temporal""")],
        "devoluciones": q("SELECT COUNT(*) FROM devoluciones WHERE tipo='devolucion'") + q("SELECT COUNT(*) FROM devoluciones_anteriores"),
        "recordatorios": q("SELECT COUNT(*) FROM devoluciones WHERE tipo='recordatorio'"),
        "mails_revisar": [dict(r) for r in con.execute("SELECT mail, asunto, motivo, resuelto FROM mails_a_revisar ORDER BY fecha")],
        "llamadas": llamadas["n"], "costo": llamadas["c"], "ms": llamadas["ms"] or 0, "errores_ia": llamadas["err"] or 0,
        "invalidas": llamadas["inv"] or 0,
        "senal_ia": [dict(r) for r in con.execute(
            """SELECT e.nombre, e.unidad, e.actividad, an.senal_ia_motivo FROM analisis an JOIN entregas e ON e.id=an.entrega_id
               WHERE an.senal_ia=1""")],
    }


def barras(por_u) -> str:
    """Promedio de la primera versión vs. nota final, por unidad (SVG simple)."""
    ancho, alto, x0, y0 = 640, 190, 40, 160
    out = [f"<svg viewBox='0 0 {ancho} {alto}' width='100%' role='img' aria-label='Promedio primera versión y final por unidad'>"]
    for v in (0, 5, 7, 10):
        y = y0 - v * 14
        out.append(f"<line x1='{x0}' x2='{ancho - 10}' y1='{y}' y2='{y}' stroke='{'#c0392b' if v == 7 else '#e3e9ef'}' "
                   f"stroke-dasharray='{'4 3' if v == 7 else ''}'/><text x='{x0 - 6}' y='{y + 3}' font-size='9' text-anchor='end' fill='#5a6b7b'>{v}</text>")
    paso = (ancho - x0 - 20) / len(por_u)
    for i, u in enumerate(por_u):
        cx = x0 + 10 + i * paso
        for j, (k, color) in enumerate((("prom_1ra", "#9fb8cf"), ("prom_final", "#123b5c"))):
            v = u[k] or 0
            x = cx + 20 + j * 46
            out.append(f"<rect x='{x}' y='{y0 - v * 14}' width='40' height='{v * 14}' fill='{color}' rx='3'/>"
                       f"<text x='{x + 20}' y='{y0 - v * 14 - 4}' font-size='9.5' text-anchor='middle' fill='#1d2733'>{v}</text>")
        out.append(f"<text x='{cx + 63}' y='{y0 + 16}' font-size='10' text-anchor='middle' fill='#1d2733'>{u['codigo']}</text>")
    out.append("<rect x='420' y='4' width='10' height='10' fill='#9fb8cf'/><text x='434' y='13' font-size='9'>1.ª versión</text>"
               "<rect x='500' y='4' width='10' height='10' fill='#123b5c'/><text x='514' y='13' font-size='9'>nota final</text>"
               "<text x='" + str(x0 + 4) + "' y='" + str(y0 - 7 * 14 - 4) + "' font-size='8.5' fill='#c0392b'>aprueba con 7</text></svg>")
    return "".join(out)


def informe(c: dict) -> str:
    nombres_camino = {"rapido": "modelo chico (Haiku)", "fuerte": "modelo grande (Sonnet)", "plantilla": "plantilla, sin IA",
                      "cache": "caché, sin IA"}
    filas_u = "".join(
        f"<tr><td><b>{u['codigo']}</b><br><span style='color:#5a6b7b'>{e(u['titulo'])}</span></td>"
        f"<td class='num'>{u['entregaron']} / {u['activos']}</td><td class='num'>{u['prom_1ra']}</td>"
        f"<td class='num'>{u['aprobados_1ra']}</td><td class='num'>{u['reentregas']}</td>"
        f"<td class='num'><b>{u['prom_final']}</b></td><td class='num'><b>{u['aprobados']}</b></td></tr>" for u in c["por_unidad"])
    caminos = "".join(f"<tr><td>{e(nombres_camino.get(k, k))}</td><td class='num'>{v}</td></tr>"
                      for k, v in sorted(c["caminos"].items(), key=lambda x: -x[1]))
    casos = [
        ("Inscripción desde una cuenta que no es del colegio", "Rechazada sin IA."),
        ("Inscripción incompleta (faltaba el curso)", "A revisar; se resolvió sola cuando el alumno mandó la completa."),
        ("Mail de una colega", "Ignorado: no se guarda nada."),
        ("Consulta de una alumna (\"¿para cuándo es?\")", "A revisar como consulta; no se evaluó como trabajo."),
        ("Aviso de baja (\"me cambio de colegio\")", "A revisar; el docente lo dio de baja y dejó de recibir trabajos y recordatorios."),
        ("Alumna que se suma en abril", "No se le reclaman las actividades de marzo."),
        ("Alumnos que no entregan", f"{c['recordatorios']} recordatorios amables (borradores) a las 48 h."),
        ("Mismo mail enviado dos veces", "Cuarentena por duplicado."),
        ("Mail de alguien de afuera con el código de la actividad", "Cuarentena."),
        ("Entrega en un mail nuevo, sin el código", "Asignada a la última actividad del curso."),
        ("Copia de un compañero (idéntica y casi textual)", "Devolución en [REVISAR] con el aviso \"posible copia\"."),
        ("Intento de manipular la nota", "Detectado sin IA; devolución en [REVISAR]."),
        ("Entrega mínima (\"lo hice en la carpeta\")", "Devolución por plantilla, sin usar IA."),
        ("Foto, audio y PDF adjuntos", "Leídos sin IA (OCR, transcripción, texto del PDF); la foto sin texto la mira el modelo grande."),
    ]
    filas_casos = "".join(f"<tr><td>{e(a)}</td><td>{e(b)}</td></tr>" for a, b in casos)
    errores = [
        ("La nota salía solo del promedio: 27 de 49 aprobaciones no cumplían el mínimo que fija el docente "
         "(p. ej. \"Logrado en C1\")", "El mínimo se aplica: si falta, no aprueba y la devolución dice qué criterio falta"),
        ("Una consulta y un aviso de baja entraban como trabajos", "Se reconocen y van a \"Mails a revisar\""),
        ("No existía la baja de un alumno", "Comando baja: sin trabajos ni recordatorios; las notas quedan"),
        ("Se reclamaban actividades anteriores a la inscripción", "Ya no se reclaman"),
        ("La copia casi textual pasaba sin aviso", "Comparación entre compañeros (≥ 90 %) → [REVISAR]"),
        ("La devolución de la versión 1 se pisaba con la de la 2", "Historial de devoluciones por versión"),
        ("Recordatorios viejos y avisos resueltos quedaban pendientes", "Se limpian solos"),
        ("No había planilla del ciclo", "Planilla anual: resumen + una hoja por unidad"),
        ("Una reentrega escrita después de un audio se marcaba como \"sospechosamente más larga\"", "No se compara el largo si la versión anterior era un adjunto"),
    ]
    filas_err = "".join(f"<tr><td>{e(a)}</td><td>{e(b)}</td></tr>" for a, b in errores)
    cuerpo = f"""
<h1>Agente tutor — un ciclo lectivo simulado</h1>
<p class='sub'>Proyecto Integrador · Diplomatura en IA para la Enseñanza y la Innovación Educativa · Biotecnología, 6.º año · Prof. Hernán Pinciroli</p>
<p>Para probar el agente antes de usarlo con un curso real, simulé un año completo: <b>15 alumnos ficticios</b> de 6.º A,
<b>4 unidades</b> con 2 actividades cada una, de marzo a noviembre. Los alumnos tienen perfiles distintos (el que entrega todo bien,
el que entrega tarde, la que usa IA sin declararla, el que copia, el que deja el colegio, la que se suma en abril) y todo llega por mail,
como en la realidad. El agente leyó los mails, evaluó con la rúbrica, puso nota, redactó la devolución y el alumno volvió a
entregar hasta aprobar. Ningún mail se envió: todo quedó como borrador para el docente.</p>
<div class='kpis'>
 <div class='kpi'><b>{c['mails']}</b><span>mails que llegaron en el año</span></div>
 <div class='kpi'><b>{c['evaluadas']}</b><span>entregas evaluadas</span></div>
 <div class='kpi'><b>{c['devoluciones']}</b><span>devoluciones con nota (borradores)</span></div>
 <div class='kpi'><b>{c['revisar']}</b><span>devoluciones marcadas [REVISAR] para el docente</span></div>
</div>
<h2>Cómo les fue por unidad</h2>
<table><tr><th>Unidad</th><th class='num'>Entregaron</th><th class='num'>Promedio 1.ª versión</th><th class='num'>Aprobados en 1.ª</th>
<th class='num'>Reentregas</th><th class='num'>Promedio final</th><th class='num'>Aprobados al final</th></tr>{filas_u}</table>
{barras(c['por_unidad'])}
<p>La diferencia entre la primera versión y la nota final es el efecto de la devolución: el alumno corrige lo que se le marcó y vuelve a entregar.</p>
<h2>Quién atendió cada entrega</h2>
<table style='width:60%'><tr><th>Camino</th><th class='num'>Entregas</th></tr>{caminos}</table>
<p>{c['llamadas']} llamadas a la IA en el año, {c['ms'] / 1000:.0f} s de promedio por tanda, {c['invalidas']} respuestas que no pasaron la validación
(se reintentaron con el modelo grande). {c['revisar']} devoluciones quedaron marcadas [REVISAR] para que el docente las mire antes de mandarlas.</p>
<h2>Casos que aparecieron y cómo respondió</h2>
<table><tr><th style='width:45%'>Caso</th><th>Qué hizo el agente</th></tr>{filas_casos}</table>
<h2>Errores que encontró la simulación (ya corregidos)</h2>
<table><tr><th style='width:50%'>Problema</th><th>Corrección</th></tr>{filas_err}</table>
<p><b>Límite de esta prueba:</b> los textos de los alumnos salieron de un banco de frases, no de adolescentes reales.
La simulación sirve para probar el circuito completo y encontrar errores antes de usarlo en el aula; la calidad de la
corrección se mide comparando con la del docente sobre trabajos reales (el agente ya trae esa herramienta).</p>
"""
    return pagina("Ciclo simulado", cuerpo)


# ---------------- hilo de un alumno ----------------

def elegir_hilo(con):
    """Un alumno que no aprobó en la 1.ª versión y aprobó después (el de más versiones)."""
    mejor = None
    for cod, _, act in UNIDADES:
        for r in con.execute("""SELECT e.mail, COUNT(*) n FROM entregas e WHERE e.unidad=? AND e.actividad=? AND e.estado='ok'
                                GROUP BY e.mail HAVING n >= 2 ORDER BY n DESC""", (cod, act)):
            notas = [x[0] for x in con.execute(
                """SELECT an.nota FROM entregas e JOIN analisis an ON an.entrega_id=e.id WHERE e.mail=? AND e.unidad=?
                   AND e.actividad=? AND e.estado='ok' ORDER BY e.id""", (r["mail"], cod, act))]
            if notas and notas[0] is not None and notas[0] < 7 and notas[-1] is not None and notas[-1] >= 7:
                if not mejor or len(notas) > mejor[3]:
                    mejor = (r["mail"], cod, act, len(notas))
    return mejor


def hilo(con) -> str:
    elegido = elegir_hilo(con)
    if not elegido:
        return pagina("Hilo", "<h1>Sin un hilo con reentrega</h1>")
    mail, cod, act, _ = elegido
    ents = con.execute("""SELECT e.*, an.nota FROM entregas e LEFT JOIN analisis an ON an.entrega_id=e.id
                          WHERE e.mail=? AND e.unidad=? AND e.actividad=? AND e.estado='ok' ORDER BY e.id""", (mail, cod, act)).fetchall()
    devs = {r["entrega_id"]: r for r in con.execute(
        "SELECT entrega_id, asunto, cuerpo FROM devoluciones_anteriores WHERE mail=? AND unidad=? AND actividad=?", (mail, cod, act))}
    for r in con.execute("SELECT entrega_id, asunto, cuerpo FROM devoluciones WHERE mail=? AND unidad=? AND actividad=? AND tipo='devolucion'",
                         (mail, cod, act)):
        devs[r["entrega_id"]] = r
    nombre = ents[0]["nombre"]
    titulo = next(t for c, t, _ in UNIDADES if c == cod)
    partes = []
    for i, en in enumerate(ents, 1):
        txt = en["respuesta"] or ""
        for etq, campo in (("IA", "uso_ia"), ("Autoevaluación", "autoevaluacion"), ("Mi pregunta", "pregunta"), ("Qué cambié", "cambios")):
            if en[campo]:
                txt += f"\n\n{etq}: {en[campo]}"
        partes.append(f"<div class='mail alumno'><div class='cab'><b>{e(nombre)}</b> → Prof. · versión {i} · "
                      f"{en['marca_temporal'][:16]}</div><pre>{e(txt)}</pre></div>")
        d = devs.get(en["id"])
        if d:
            clase = "ok" if (en["nota"] or 0) >= 7 else "no"
            partes.append(f"<div class='mail tutor'><div class='cab'><b>Borrador de devolución</b> (lo revisa y lo manda el docente) · "
                          f"<span class='nota {clase}'>Nota {en['nota']}/10</span><br>{e(d['asunto'])}</div><pre>{e(d['cuerpo'])}</pre></div>")
    cuerpo = (f"<h1>Un hilo completo: de la primera versión a la aprobación</h1>"
              f"<p class='sub'>{cod} {act} · {e(titulo)} · alumno ficticio: {e(nombre)}</p>"
              "<p>Así se ve el circuito desde el lado del alumno: responde el mail del trabajo, recibe una devolución que "
              "sigue la escalera de la retroalimentación (aclarar → valorar → preguntar → sugerir) sin darle la respuesta, "
              "y vuelve a entregar contando qué cambió.</p>" + "".join(partes))
    return pagina("Hilo de un alumno", cuerpo)


# ---------------- relato ----------------

def relato(c: dict) -> str:
    u = {x["codigo"]: x for x in c["por_unidad"]}
    total_reent = sum(x["reentregas"] for x in c["por_unidad"])
    cuerpo = f"""
<h1>Relato de experiencia</h1>
<p class='sub'>Agente tutor por mail · Biotecnología, 6.º año · Prof. Hernán Pinciroli</p>
<p>Mi proyecto integrador es un agente tutor que acompaña a cada alumno entre clase y clase, todo por mail: el alumno responde
el trabajo, el agente lo evalúa con mi rúbrica, le pone una nota y le escribe una devolución que no le da la respuesta, sino que
lo hace pensar. Yo reviso cada devolución antes de mandarla. Si no llega a 7, el alumno corrige y vuelve a entregar.</p>
<p>Antes de llevarlo al aula quise saber si aguantaba un año entero, no una clase. Así que armé un <b>piloto simulado</b>: 15 alumnos
inventados, cuatro unidades de Biotecnología (alimentos, mejoramiento vegetal, fermentaciones y empresas biotecnológicas) y
{c['mails']} mails repartidos de marzo a noviembre, con todo lo que pasa en un curso de verdad: el que entrega tarde, la que pregunta
"¿para cuándo es?", el que copia, el que intenta que le pongan Destacado, el que se cambia de colegio y la que llega en abril.</p>
<p><b>Lo que salió bien.</b> El agente evaluó {c['evaluadas']} entregas y dejó {c['devoluciones']} devoluciones con nota. Hubo {total_reent}
reentregas: en Mejoramiento vegetal el promedio pasó de {u['BIO6-MEJ']['prom_1ra']} en la primera versión a {u['BIO6-MEJ']['prom_final']}
al final, y en Fermentaciones de {u['BIO6-FERM']['prom_1ra']} a {u['BIO6-FERM']['prom_final']}. Las entregas vacías se respondieron con
una plantilla, sin usar IA.</p>
<p><b>Lo que salió mal (y eso era lo que buscaba).</b> La simulación encontró errores que en el aula habrían sido un problema.
El más serio: la nota salía solo del promedio de la rúbrica, y en la primera corrida 27 de 49 aprobaciones no cumplían el mínimo
que yo había fijado (por ejemplo, "Logrado en precisión conceptual"). Ahora ese mínimo manda, y la devolución le dice al alumno
qué criterio le falta. También: una consulta de una alumna se evaluaba como si fuera su trabajo, el aviso de un alumno que se iba del colegio también, al que se fue
le seguían llegando recordatorios, a la que llegó en abril se le reclamaban los trabajos de marzo y una copia casi textual pasaba
sin aviso. Los corregí uno por uno, cada uno con su prueba automática, y volví a correr el año.</p>
<p><b>Lo que aprendí.</b> Que la parte "inteligente" es la más chica: la mayor parte del trabajo es que el circuito no se rompa con
la realidad del curso. Que el docente tiene que seguir decidiendo: las copias, los intentos de manipulación y las dudas quedan
marcados para que yo los mire, no los resuelve la máquina. Y que una simulación no reemplaza a los alumnos: los textos salieron de
un banco de frases. El próximo paso es un piloto real con un curso, comparando las notas del agente con las mías.</p>
"""
    return pagina("Relato de experiencia", cuerpo)


# ---------------- panel ----------------

# Las evidencias no muestran costos: se sacan del panel antes de la captura
SIN_COSTOS = """() => {
  for (const el of [...document.querySelectorAll('body *')]) {
    if (!el.isConnected || el.children.length) continue;
    const t = el.textContent || '';
    if (/gasto total de IA/.test(t)) { (el.closest('.dato, .tarjeta, .kpi') || el.parentElement).remove(); }
    else if (/US\\$/.test(t)) { el.textContent = t.replace(/\\s*·\\s*US\\$\\s*[\\d.,]+/g, '').replace(/US\\$\\s*[\\d.,]+/g, ''); }
  }
}"""


def capturas(destino: Path):
    from playwright.sync_api import sync_playwright
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    puerto = s.getsockname()[1]
    s.close()
    token = "simulacion-" + os.urandom(6).hex()
    codigo = ("import sys; sys.path.insert(0, %r)\n"
              "from tutor import config\nfrom tutor.web import servidor\n"
              "cfg = config.cargar(piloto=True)\n"
              "servidor.crear_servidor(cfg, %d, %r).serve_forever()\n") % (str(RAIZ), puerto, token)
    env = {**os.environ, "TUTOR_DATOS": str(DB.parent)}
    srv = subprocess.Popen([str(RAIZ / "venv" / "bin" / "python"), "-c", codigo], cwd=RAIZ, env=env)
    try:
        time.sleep(2)
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 1280, "height": 860}, device_scale_factor=2)
            pg.goto(f"http://127.0.0.1:{puerto}/")
            pg.evaluate(f"localStorage.setItem('tutor_token', {json.dumps(token)})")
            pg.reload()
            pg.wait_for_timeout(2500)
            pg.evaluate(SIN_COSTOS)
            pg.screenshot(path=str(destino / "03_panel_inicio.png"), full_page=True)
            pg.click("button[data-vista='entregas']")
            pg.wait_for_timeout(2500)
            pg.evaluate(SIN_COSTOS)
            pg.screenshot(path=str(destino / "04_panel_entregas.png"), full_page=False)
            b.close()
    finally:
        srv.terminate()


def a_pdf(htmls: dict, destino: Path):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        for nombre, contenido in htmls.items():
            (destino / f"{nombre}.html").write_text(contenido, encoding="utf-8")
            pg.set_content(contenido)
            pg.pdf(path=str(destino / f"{nombre}.pdf"), format="A4", print_background=True)
        b.close()


if __name__ == "__main__":
    SALIDA.mkdir(parents=True, exist_ok=True)
    con = db()
    c = cifras(con)
    (SALIDA / "cifras.json").write_text(json.dumps({k: v for k, v in c.items() if k != "eventos"}, ensure_ascii=False,
                                                   indent=1, default=str), encoding="utf-8")
    a_pdf({"01_informe_ciclo_simulado": informe(c), "02_hilo_de_un_alumno": hilo(con),
           "05_relato_de_experiencia": relato(c)}, SALIDA)
    if "--sin-panel" not in sys.argv:
        capturas(SALIDA)
    print("evidencias en", SALIDA)
