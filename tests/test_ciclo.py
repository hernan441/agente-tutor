"""Lo que apareció al simular un ciclo lectivo completo (piloto/simular_ciclo.py), sin IA."""

import json
from datetime import datetime
from email.message import EmailMessage

import openpyxl
import pytest

from tutor import aplicar, buzon, cli, config, correo, db, lote, pendientes, planilla, seguridad, sync, unidades


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.setenv("TUTOR_DATOS", str(tmp_path / "datos"))
    c = config.cargar(piloto=True)
    c.audio_python = ""
    return c


@pytest.fixture
def con(cfg):
    return db.conectar(cfg.db)


@pytest.fixture
def us(cfg):
    return unidades.todas(cfg.unidades)


def mail(de, asunto, cuerpo, fecha="Mon, 16 Nov 2026 10:00:00 -0300", mid="<x1@ejemplo.edu>", adjunto=False):
    m = EmailMessage()
    m["From"], m["To"], m["Subject"], m["Date"], m["Message-ID"] = de, "catedra@ejemplo.edu", asunto, fecha, mid
    m.set_content(cuerpo)
    if adjunto:
        m.add_attachment(b"%PDF-1.4", maintype="application", subtype="pdf", filename="t.pdf")
    return bytes(m)


def inscribir(con, cfg, us, quien="ana@ejemplo.edu", fecha="Sun, 01 Nov 2026 10:00:00 -0300"):
    return buzon.procesar(cfg, con, mail(f"Ana Paz <{quien}>", "Inscripción", "Nombre: Ana\nApellido: Paz\nCurso: 6A",
                                         fecha, f"<ins-{quien}>"), us, sync)


def asignar(con, actividad="A1", fecha="2026-11-09 09:00:00"):
    con.execute("INSERT INTO asignaciones (unidad, actividad, curso, asunto, message_id, fecha) VALUES (?,?,?,?,?,?)",
                ("BIO6-ALIM", actividad, "6A", "a", None, fecha))
    con.commit()


# ---------- mails de alumnos que no son entregas ----------

def test_consulta_no_es_una_entrega(cfg, con, us):
    inscribir(con, cfg, us)
    asignar(con)
    r = buzon.procesar(cfg, con, mail("ana@ejemplo.edu", "Pregunta", "Profe, ¿esto se entrega por acá? ¿Para cuándo es?"),
                       us, sync)
    assert r == "revisar" and con.execute("SELECT COUNT(*) FROM entregas").fetchone()[0] == 0
    assert "consulta" in con.execute("SELECT motivo FROM mails_a_revisar").fetchone()[0]


def test_consulta_con_codigo_tampoco(cfg, con, us):
    inscribir(con, cfg, us)
    r = buzon.procesar(cfg, con, mail("ana@ejemplo.edu", "Re: [BIO6-ALIM A1] x", "¿Hay que mandar foto sí o sí?"), us, sync)
    assert r == "revisar"


def test_aviso_de_baja_queda_para_revisar(cfg, con, us):
    inscribir(con, cfg, us)
    asignar(con)
    r = buzon.procesar(cfg, con, mail("ana@ejemplo.edu", "Aviso", "Hola profe, le aviso que me cambio de colegio. Gracias."),
                       us, sync)
    assert r == "revisar"
    assert con.execute("SELECT motivo FROM mails_a_revisar").fetchone()[0].startswith("posible aviso de baja")


def test_entrega_minima_con_codigo_sigue_siendo_entrega(cfg, con, us):
    """La entrega mínima tiene que llegar al router (plantilla), no a revisar."""
    inscribir(con, cfg, us)
    assert buzon.procesar(cfg, con, mail("ana@ejemplo.edu", "Re: [BIO6-ALIM A1] x", "lo hice en la carpeta"), us, sync) == "entrega"


def test_sin_codigo_con_adjunto_es_entrega(cfg, con, us):
    inscribir(con, cfg, us)
    asignar(con)
    assert buzon.procesar(cfg, con, mail("ana@ejemplo.edu", "trabajo", "va adjunto", adjunto=True), us, sync) == "entrega"


# ---------- inscripción, altas y bajas ----------

def test_inscripcion_incompleta_se_resuelve_sola(cfg, con, us):
    buzon.procesar(cfg, con, mail("Ana Paz <ana@ejemplo.edu>", "Inscripción", "Nombre: Ana\nApellido: Paz", mid="<i1@e>"), us, sync)
    assert con.execute("SELECT resuelto FROM mails_a_revisar").fetchone()[0] == 0
    buzon.procesar(cfg, con, mail("Ana Paz <ana@ejemplo.edu>", "Inscripción", "Nombre: Ana\nApellido: Paz\nCurso: 6A",
                                  mid="<i2@e>"), us, sync)
    assert con.execute("SELECT resuelto FROM mails_a_revisar").fetchone()[0] == 1


def test_no_se_reclama_lo_asignado_antes_de_inscribirse(cfg, con, us):
    asignar(con, fecha="2026-11-02 09:00:00")
    inscribir(con, cfg, us, "ana@ejemplo.edu", "Sun, 01 Nov 2026 10:00:00 -0300")
    inscribir(con, cfg, us, "nueva@ejemplo.edu", "Thu, 05 Nov 2026 10:00:00 -0300")
    falta = [f["mail"] for f in pendientes.faltantes(con, us["BIO6-ALIM"], datetime(2026, 11, 20))]
    assert falta == ["ana@ejemplo.edu"]


def test_baja(cfg, con, us):
    inscribir(con, cfg, us)
    asignar(con)
    pendientes.generar(con, us["BIO6-ALIM"], datetime(2026, 11, 20))
    assert con.execute("SELECT COUNT(*) FROM devoluciones WHERE tipo='recordatorio'").fetchone()[0] == 1
    cli.main(["--piloto", "--hoy", "2026-11-21", "baja", "ana@ejemplo.edu"])
    con = db.conectar(cfg.db)
    assert con.execute("SELECT COUNT(*) FROM devoluciones WHERE tipo='recordatorio'").fetchone()[0] == 0
    assert pendientes.faltantes(con, us["BIO6-ALIM"], datetime(2026, 12, 20)) == []
    _, n = correo.borrador_trabajo(cfg, con, us["BIO6-ALIM"], "A4", "6A")
    assert n == 0


def test_recordatorio_sin_subir_se_borra_al_entregar(cfg, con, us):
    inscribir(con, cfg, us)
    asignar(con)
    pendientes.generar(con, us["BIO6-ALIM"], datetime(2026, 11, 20))
    buzon.procesar(cfg, con, mail("ana@ejemplo.edu", "[BIO6-ALIM A1] x", "mi alimento es la polenta, sé que tiene RNPA",
                                  "Sat, 21 Nov 2026 10:00:00 -0300", "<e1@e>"), us, sync)
    assert con.execute("SELECT COUNT(*) FROM devoluciones WHERE tipo='recordatorio'").fetchone()[0] == 0


# ---------- copia entre compañeros ----------

TEXTO = ("Mi línea de tiempo: primero la selección hace diez mil años, después el cruzamiento de variedades, "
         "la mutagénesis con radiación, la transgénesis que inserta un gen de otra especie y por último la edición "
         "génica con CRISPR que cambia un gen propio sin dejar ADN foráneo.")


def test_copia_casi_textual_va_a_revisar(cfg, con, us):
    inscribir(con, cfg, us, "ana@ejemplo.edu")
    inscribir(con, cfg, us, "beto@ejemplo.edu")
    buzon.procesar(cfg, con, mail("ana@ejemplo.edu", "[BIO6-ALIM A4] x", TEXTO, mid="<a@e>"), us, sync)
    buzon.procesar(cfg, con, mail("beto@ejemplo.edu", "[BIO6-ALIM A4] x", TEXTO.replace("Mi línea", "Esta es mi línea"),
                                  "Tue, 17 Nov 2026 10:00:00 -0300", "<b@e>"), us, sync)
    seguridad.revisar_entregas(cfg, con, "BIO6-ALIM")
    flags = json.loads(con.execute("SELECT flags FROM entregas WHERE mail='beto@ejemplo.edu'").fetchone()[0])
    assert any(f.startswith("texto_parecido_a:ana@ejemplo.edu") for f in flags)
    fila = con.execute("SELECT * FROM entregas WHERE mail='beto@ejemplo.edu'").fetchone()
    from tutor import motor
    p = lote.paquete(con, us["BIO6-ALIM"], fila)
    p["_copias"] = motor._copias(con, fila["id"])
    r = {"entrega_id": fila["id"], "evaluaciones": [{"criterio": c, "nivel": "Logrado"} for c in p["rubrica"]],
         "asunto": "a", "aclarar": "a", "valorar": "b", "preguntar": "c", "sugerir": "d"}
    assert any(a.startswith("posible copia") for a in aplicar.validar(r, p))


def test_textos_distintos_no_son_copia():
    assert seguridad.similitud(TEXTO, "La levadura es un hongo que transforma la glucosa en alcohol y dióxido de "
                                      "carbono cuando no hay oxígeno, por eso el globo se infla más con azúcar y "
                                      "agua tibia que en la botella control.") < 0.5


# ---------- historial de devoluciones ----------

def test_la_devolucion_anterior_no_se_pierde(cfg, con, us):
    u = us["BIO6-ALIM"]
    inscribir(con, cfg, us)

    def evaluar(eid, nivel):
        fila = con.execute("SELECT * FROM entregas WHERE id=?", (eid,)).fetchone()
        p = lote.paquete(con, u, fila)
        r = {"entrega_id": eid, "evaluaciones": [{"criterio": c, "nivel": nivel} for c in p["rubrica"]],
             "asunto": "a", "aclarar": f"v{eid}", "valorar": "b", "preguntar": "c", "sugerir": "d"}
        aplicar.guardar(con, u, p, r, [])
        d = con.execute("SELECT id FROM devoluciones WHERE tipo='devolucion'").fetchone()
        return correo.escribir_eml(cfg, con, d["id"])

    buzon.procesar(cfg, con, mail("ana@ejemplo.edu", "[BIO6-ALIM A4] x", "primera versión", mid="<v1@e>"), us, sync)
    e1 = evaluar(1, "En desarrollo")
    buzon.procesar(cfg, con, mail("ana@ejemplo.edu", "Re: [BIO6-ALIM A4] x", "segunda versión",
                                  "Wed, 18 Nov 2026 10:00:00 -0300", "<v2@e>"), us, sync)
    e2 = evaluar(2, "Logrado")
    ant = con.execute("SELECT * FROM devoluciones_anteriores").fetchall()
    assert len(ant) == 1 and "Aclarar — v1" in ant[0]["cuerpo"]
    assert e1 != e2 and e1.exists() and e2.exists()


# ---------- simulación en el tiempo y planilla del ciclo ----------

def test_buzon_piloto_respeta_hoy(cfg, tmp_path):
    cfg.buzon_piloto = tmp_path / "buzon"
    cfg.buzon_piloto.mkdir()
    (cfg.buzon_piloto / "1.eml").write_bytes(mail("a@ejemplo.edu", "x", "y", "Mon, 01 Mar 2027 10:00:00 -0300", "<1@e>"))
    (cfg.buzon_piloto / "2.eml").write_bytes(mail("a@ejemplo.edu", "x", "y", "Mon, 15 Mar 2027 10:00:00 -0300", "<2@e>"))
    cfg.hoy = datetime(2027, 3, 10)
    assert len(list(buzon.mensajes_piloto(cfg))) == 1
    cfg.hoy = None
    assert len(list(buzon.mensajes_piloto(cfg))) == 2


def test_planilla_anual(cfg, con, us):
    inscribir(con, cfg, us, "ana@ejemplo.edu")
    inscribir(con, cfg, us, "beto@ejemplo.edu")
    con.execute("UPDATE alumnos SET baja='2026-12-01 08:00:00' WHERE mail='beto@ejemplo.edu'")
    asignar(con, "A4")
    buzon.procesar(cfg, con, mail("ana@ejemplo.edu", "[BIO6-ALIM A4] x", "mi trabajo"), us, sync)
    fila = con.execute("SELECT * FROM entregas").fetchone()
    p = lote.paquete(con, us["BIO6-ALIM"], fila)
    r = {"entrega_id": 1, "evaluaciones": [{"criterio": c, "nivel": "Logrado"} for c in p["rubrica"]],
         "asunto": "a", "aclarar": "a", "valorar": "b", "preguntar": "c", "sugerir": "d"}
    aplicar.guardar(con, us["BIO6-ALIM"], p, r, [])
    wb = openpyxl.load_workbook(planilla.escribir_anual(cfg, con, us))
    ws = wb["Resumen"]
    cab = [c.value for c in ws[1]]
    filas = [[c.value for c in r] for r in ws.iter_rows(min_row=2)]
    ana = next(v for v in filas if v[cab.index("BIO6-ALIM")] is not None)
    assert ana[cab.index("BIO6-ALIM")] == 8 and ana[cab.index("Promedio")] == 8
    assert any(v[cab.index("Situación")] == "baja 01/12/2026" for v in filas)
    assert "BIO6-ALIM" in wb.sheetnames


def test_version_anterior_en_audio_no_es_salto_de_largo(cfg, con, us):
    from tutor import proceso
    inscribir(con, cfg, us)
    m = EmailMessage()
    m["From"], m["To"], m["Subject"], m["Date"], m["Message-ID"] = ("ana@ejemplo.edu", "catedra@ejemplo.edu",
                                                                    "[BIO6-ALIM A4] x", "Mon, 16 Nov 2026 10:00:00 -0300", "<v1@e>")
    m.set_content("Se lo mando en audio porque no llegué.")
    m.add_attachment(b"OggS", maintype="audio", subtype="ogg", filename="a.ogg")
    buzon.procesar(cfg, con, bytes(m), us, sync)
    buzon.procesar(cfg, con, mail("ana@ejemplo.edu", "Re: [BIO6-ALIM A4] x", TEXTO * 2 + "\nQué cambié: lo escribí.",
                                  "Wed, 18 Nov 2026 10:00:00 -0300", "<v2@e>"), us, sync)
    fila = con.execute("SELECT * FROM entregas WHERE id=2").fetchone()
    assert proceso.revisar_version(con, fila) == []


# ---------- el mínimo para aprobar que fija el docente ----------

def test_lee_minimos_de_la_unidad(us):
    assert us["BIO6-ALIM"].minimos["A4"] == {"C3": "Logrado", "C1": "En desarrollo", "C2": "En desarrollo"}
    assert unidades.leer_minimos("- **Mínimo para aprobar la A2:** Logrado en C1 y C2.") == {"A2": {"C1": "Logrado", "C2": "Logrado"}}


def test_promedio_alcanza_pero_falta_el_minimo(cfg, con, us):
    """Promedio 7 con C3 En desarrollo: la unidad pide Logrado en C3 → no aprueba (6) y se le dice qué falta."""
    u = us["BIO6-ALIM"]
    inscribir(con, cfg, us)
    buzon.procesar(cfg, con, mail("ana@ejemplo.edu", "[BIO6-ALIM A4] x", "mi auditoría de la respuesta de la IA"), us, sync)
    fila = con.execute("SELECT * FROM entregas").fetchone()
    p = lote.paquete(con, u, fila)
    assert p["actividad"]["minimo_para_aprobar"]["C3"] == "Logrado"
    niveles = {"C1": "Logrado", "C2": "Logrado", "C3": "En desarrollo", "C4": "Logrado", "C5": "En desarrollo"}
    r = {"entrega_id": fila["id"], "evaluaciones": [{"criterio": c, "nivel": niveles[c]} for c in p["rubrica"]],
         "asunto": "a", "aclarar": "a", "valorar": "b", "preguntar": "c", "sugerir": "d"}
    aplicar.guardar(con, u, p, r, [])
    assert con.execute("SELECT nota FROM analisis").fetchone()[0] == 6
    cuerpo = con.execute("SELECT cuerpo FROM devoluciones").fetchone()[0]
    assert "hace falta Logrado en C3" in cuerpo and "Aprobada" not in cuerpo


def test_con_el_minimo_aprueba(cfg, con, us):
    u = us["BIO6-ALIM"]
    inscribir(con, cfg, us)
    buzon.procesar(cfg, con, mail("ana@ejemplo.edu", "[BIO6-ALIM A4] x", "mi auditoría de la respuesta de la IA"), us, sync)
    fila = con.execute("SELECT * FROM entregas").fetchone()
    p = lote.paquete(con, u, fila)
    r = {"entrega_id": fila["id"], "evaluaciones": [{"criterio": c, "nivel": "Logrado"} for c in p["rubrica"]],
         "asunto": "a", "aclarar": "a", "valorar": "b", "preguntar": "c", "sugerir": "d"}
    aplicar.guardar(con, u, p, r, [])
    assert con.execute("SELECT nota FROM analisis").fetchone()[0] == 8
