"""Planilla de calificaciones para el docente (sin IA): una fila por alumno, por actividad la
última nota, cuántas versiones mandó y la fecha. Celdas vacías si no entregó (nada de ceros)."""

from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def datos(con, unidad, aprobacion: int) -> list:
    alumnos = con.execute("SELECT * FROM alumnos ORDER BY curso, apellido, nombre").fetchall()
    filas = []
    for a in alumnos:
        fila = {"apellido": a["apellido"], "nombre": a["nombre"], "curso": a["curso"], "mail": a["mail"], "act": {},
                "baja": a["baja"] if "baja" in a.keys() else None, "inscripto_en": a["inscripto_en"]}
        for cod in unidad.actividades:
            ents = con.execute(
                """SELECT e.marca_temporal, an.nota FROM entregas e JOIN analisis an ON an.entrega_id=e.id
                   WHERE e.mail=? AND e.unidad=? AND e.actividad=? AND e.estado='ok' AND e.procesada=1
                   ORDER BY e.marca_temporal""", (a["mail"], unidad.codigo, cod)).fetchall()
            if ents:
                ult = ents[-1]
                nota = ult["nota"]
                fila["act"][cod] = {"nota": nota, "versiones": len(ents),
                                    "fecha": datetime.fromisoformat(ult["marca_temporal"]),
                                    "estado": ("entregada" if nota is None else
                                               "aprobada" if nota >= aprobacion else "en revisión")}
        filas.append(fila)
    return filas


def escribir(cfg, con, unidad) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = unidad.codigo[:31]
    acts = list(unidad.actividades)
    cab = ["Apellido", "Nombre", "Curso"]
    for cod in acts:
        sin = " (sin nota)" if cod in unidad.sin_nota else ""
        cab += [f"{cod} nota{sin}", f"{cod} versiones", f"{cod} fecha", f"{cod} estado"]
    ws.append(cab)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.alignment = Alignment(wrap_text=True, vertical="center")
    verde, amarillo = PatternFill("solid", fgColor="D9EAD3"), PatternFill("solid", fgColor="FFF2CC")
    for f in datos(con, unidad, cfg.nota_aprobacion):
        ws.append([f["apellido"], f["nombre"], f["curso"]])
        r = ws.max_row
        for i, cod in enumerate(acts):
            col = 4 + i * 4
            d = f["act"].get(cod)
            if not d:
                continue  # no entregó: celdas vacías
            if d["nota"] is not None:
                ws.cell(r, col, d["nota"]).fill = verde if d["estado"] == "aprobada" else amarillo
            ws.cell(r, col + 1, d["versiones"])
            c = ws.cell(r, col + 2, d["fecha"].date())
            c.number_format = "DD/MM/YYYY"
            ws.cell(r, col + 3, d["estado"])
    for i in range(1, len(cab) + 1):
        ws.column_dimensions[get_column_letter(i)].width = 14 if i > 3 else 16
    ws.freeze_panes = "D2"
    ruta = cfg.datos / "informes" / f"calificaciones_{unidad.codigo}.xlsx"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ruta)
    ruta.chmod(0o600)
    return ruta


def _situacion(a) -> str:
    if a.get("baja"):
        return f"baja {datetime.fromisoformat(a['baja']):%d/%m/%Y}"
    return ""


def escribir_anual(cfg, con, unidades: dict, ingreso_tardio: str = "") -> Path:
    """Planilla del ciclo: hoja Resumen (una nota por unidad = la última de la actividad con nota,
    promedio, entregas y versiones) + una hoja por unidad. Celdas vacías si no entregó."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Resumen"
    us = sorted(unidades.values(), key=lambda u: con.execute(
        "SELECT COALESCE(MIN(fecha), '9999') FROM asignaciones WHERE unidad=?", (u.codigo,)).fetchone()[0])
    cab = ["Apellido", "Nombre", "Curso"] + [u.codigo for u in us] + ["Promedio", "Entregas", "Versiones extra", "Situación"]
    ws.append(cab)
    verde, amarillo = PatternFill("solid", fgColor="D9EAD3"), PatternFill("solid", fgColor="FFF2CC")
    primera = {u.codigo: con.execute("SELECT MIN(fecha) FROM asignaciones WHERE unidad=?", (u.codigo,)).fetchone()[0]
               for u in us}
    inicio = min((f for f in primera.values() if f), default="")
    hojas = {u.codigo: {f["mail"]: f for f in datos(con, u, cfg.nota_aprobacion)} for u in us}
    for a in con.execute("SELECT * FROM alumnos ORDER BY curso, apellido, nombre").fetchall():
        a = dict(a)
        fila = [a["apellido"], a["nombre"], a["curso"]]
        notas, entregas, versiones = [], 0, 0
        for u in us:
            d = hojas[u.codigo].get(a["mail"], {"act": {}})
            con_nota = [c for c in u.actividades if c not in u.sin_nota]
            nota = next((d["act"][c]["nota"] for c in reversed(con_nota) if c in d["act"]), None)
            fila.append(nota)
            if nota is not None:
                notas.append(nota)
            entregas += len(d["act"])
            versiones += sum(x["versiones"] - 1 for x in d["act"].values())
        sit = _situacion(a)
        if not sit and inicio and a["inscripto_en"] > inicio:
            sit = f"ingresó {datetime.fromisoformat(a['inscripto_en']):%d/%m/%Y}"
        fila += [round(sum(notas) / len(notas), 1) if notas else None, entregas, versiones, sit]
        ws.append(fila)
        r = ws.max_row
        for i in range(len(us)):
            c = ws.cell(r, 4 + i)
            if c.value is not None:
                c.fill = verde if c.value >= cfg.nota_aprobacion else amarillo
    for c in ws[1]:
        c.font = Font(bold=True)
    for i in range(1, len(cab) + 1):
        ws.column_dimensions[get_column_letter(i)].width = 16
    ws.freeze_panes = "D2"
    for u in us:
        h = wb.create_sheet(u.codigo[:31])
        acts = list(u.actividades)
        cab_u = ["Apellido", "Nombre"]
        for cod in acts:
            cab_u += [f"{cod} nota{' (sin nota)' if cod in u.sin_nota else ''}", f"{cod} versiones", f"{cod} fecha"]
        h.append(cab_u)
        for c in h[1]:
            c.font = Font(bold=True)
        for f in hojas[u.codigo].values():
            h.append([f["apellido"], f["nombre"]])
            r = h.max_row
            for i, cod in enumerate(acts):
                d = f["act"].get(cod)
                if not d:
                    continue
                if d["nota"] is not None:
                    h.cell(r, 3 + i * 3, d["nota"])
                h.cell(r, 4 + i * 3, d["versiones"])
                c = h.cell(r, 5 + i * 3, d["fecha"].date())
                c.number_format = "DD/MM/YYYY"
        h.freeze_panes = "C2"
    ruta = cfg.datos / "informes" / "calificaciones_anual.xlsx"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ruta)
    ruta.chmod(0o600)
    return ruta
