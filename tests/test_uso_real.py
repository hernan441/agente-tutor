"""Fallas que aparecerían con alumnos reales (revisión del 25/12/2026), sin IA."""

import copy
import os
import shutil
import time
from datetime import datetime
from email.message import EmailMessage
from zoneinfo import ZoneInfo

import pytest

from tutor import buzon, cli, config, db, evals, ia, motor, seguridad, sync, unidades

SALUDO = "Hola profe, le mando el trabajo adjunto. Muchas gracias, saludos."


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.setenv("TUTOR_DATOS", str(tmp_path / "datos"))
    c = config.cargar(piloto=True)
    c.audio_python = ""
    return c


@pytest.fixture
def con(cfg):
    c = db.conectar(cfg.db)
    sync.cargar_inscripciones(c, [{"mail": f"{n}@ejemplo.edu", "nombre": n.title(), "apellido": "Paz", "curso": "6A",
                                   "marca_temporal": "2026-03-01 10:00:00"} for n in ("ana", "beto", "caro")], cfg)
    return c


def entregar(cfg, con, n, cuerpo=SALUDO, act="A1", de="ana", pdf=None):
    m = EmailMessage()
    m["From"], m["Subject"], m["Message-ID"] = f"{de}@ejemplo.edu", f"Re: [BIO6-ALIM {act}] x", f"<{n}@ejemplo.edu>"
    m["Date"] = f"Mon, {n + 1:02d} Mar 2026 10:00:00 -0300"
    m.set_content(cuerpo)
    if pdf:
        m.add_attachment(pdf, maintype="application", subtype="pdf", filename="trabajo.pdf")
    assert buzon.procesar(cfg, con, bytes(m), unidades.todas(cfg.unidades), sync) == "entrega"
    seguridad.revisar_entregas(cfg, con, "BIO6-ALIM")
    return con.execute("SELECT * FROM entregas ORDER BY id DESC LIMIT 1").fetchone()


# ---------- duplicados ----------

def test_mismo_saludo_con_otro_adjunto_no_es_duplicado(cfg, con):
    assert entregar(cfg, con, 1, pdf=b"%PDF uno")["estado"] == "ok"
    assert entregar(cfg, con, 2, pdf=b"%PDF dos")["estado"] == "ok"             # versión 2
    assert entregar(cfg, con, 3, act="A4", pdf=b"%PDF tres")["estado"] == "ok"  # otra actividad
    f = entregar(cfg, con, 4, act="A4", pdf=b"%PDF tres")                       # reenvío real
    assert (f["estado"], f["motivo_cuarentena"]) == ("cuarentena", "entrega duplicada")


def test_completar_la_autoevaluacion_es_version_nueva(cfg, con):
    texto = "Elegí la polenta porque es de maíz y el maíz puede ser transgénico."
    entregar(cfg, con, 1, texto)
    assert entregar(cfg, con, 2, texto + "\n\nAutoevaluación: me falta saber quién controla")["estado"] == "ok"
    assert entregar(cfg, con, 3, texto)["estado"] == "cuarentena"


def test_mismo_saludo_de_dos_alumnos_no_es_copia(cfg, con):
    entregar(cfg, con, 1, pdf=b"%PDF uno")
    assert "texto_identico_a" not in (entregar(cfg, con, 2, de="beto", pdf=b"%PDF dos")["flags"] or "")
    assert "texto_identico_a" in entregar(cfg, con, 3, de="caro", pdf=b"%PDF uno")["flags"]


def test_la_cache_distingue_lo_que_se_evalua():
    p = {"entrega": {"respuesta": "uno dos tres cuatro cinco seis siete ocho", "texto_de_adjuntos": "", "autoevaluacion": "",
                     "imagenes_para_mirar": []},
         "actividad": {"codigo": "A2"}, "rubrica": {"C1": "x"}, "solo_para_vos": {"respuesta_esperada": "y"}}
    base = motor.clave_cache(p, "v1")
    assert base and base == motor.clave_cache(copy.deepcopy(p), "v1")
    for a, b, v in (("entrega", "autoevaluacion", "me falta"), ("rubrica", "C1", "otra")):
        q = copy.deepcopy(p)
        q[a][b] = v
        assert motor.clave_cache(q, "v1") != base


# ---------- hora ----------

def test_asignacion_en_hora_del_docente_con_servidor_en_utc(cfg, con, monkeypatch):
    monkeypatch.setenv("TZ", "UTC")
    time.tzset()
    try:
        cli.main(["--piloto", "asignar", "BIO6-ALIM", "A1", "--curso", "6A"])
        guardada = datetime.fromisoformat(con.execute("SELECT fecha FROM asignaciones").fetchone()[0])
        real = datetime.now(ZoneInfo(cfg.zona_horaria)).replace(tzinfo=None)
        assert abs((real - guardada).total_seconds()) < 60
    finally:
        os.environ["TZ"] = "UTC"
        monkeypatch.undo()
        time.tzset()


# ---------- purga ----------

@pytest.mark.parametrize("extra", [[], ["--anonimizar"]])
def test_purgar_no_deja_rastros(cfg, con, extra):
    e = entregar(cfg, con, 1, "Elegí la polenta porque es de maíz y puede ser transgénico.")
    con.execute("UPDATE entregas SET flags='[\"texto_identico_a:beto@ejemplo.edu\"]'")
    con.execute("INSERT INTO analisis (entrega_id, revisar_motivo, json_raw) VALUES (?, 'copia de beto@ejemplo.edu', 'ana@ejemplo.edu')",
                (e["id"],))
    con.execute("""INSERT INTO devoluciones (entrega_id, mail, unidad, actividad, tipo, asunto, cuerpo, ruta_eml, creado_en)
                   VALUES (?, 'ana@ejemplo.edu', 'BIO6-ALIM', 'A1', 'devolucion', 'x', 'Hola', 'ana@ejemplo.edu_A1.eml', '2026-03-02')""", (e["id"],))
    con.execute("""INSERT INTO devoluciones_anteriores (entrega_id, mail, unidad, actividad, cuerpo)
                   VALUES (?, 'ana@ejemplo.edu', 'BIO6-ALIM', 'A1', 'Hola Ana')""", (e["id"],))
    con.execute("INSERT INTO mails_a_revisar (clave, mail, motivo, fecha) VALUES ('k', 'ana@ejemplo.edu', 'm', '2026-03-02')")
    con.execute("INSERT INTO rechazos (mail, motivo, origen, fecha) VALUES ('dani@ejemplo.edu', 'm', 'inscripcion', '2026-03-02')")
    con.commit()
    inf = cfg.datos / "informes"
    inf.mkdir()
    for n in ("BIO6-ALIM_2026-04-01.md", "BIO6-ALIM_2027-04-01.md", "calificaciones_BIO6-ALIM.xlsx"):
        (inf / n).write_text("Ana Paz")
    cli.main(["--piloto", "purgar", "--ciclo", "2026", "--confirmar", *extra])
    volcado = "\n".join(db.conectar(cfg.db).iterdump())
    assert "@ejemplo.edu" not in volcado and "Hola" not in volcado
    assert [p.name for p in inf.iterdir()] == ["BIO6-ALIM_2027-04-01.md"]  # lo de otro año no se toca


# ---------- IA desde el servicio del panel ----------

def test_encuentra_claude_sin_local_bin_en_el_path(cfg, tmp_path, monkeypatch):
    b = tmp_path / ".local" / "bin" / "claude"
    b.parent.mkdir(parents=True)
    b.write_text("#!/bin/sh\n")
    b.chmod(0o755)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("PATH", "/nada")
    cfg.claude_bin = "claude"
    assert ia.binario(cfg) == str(b)
    shutil.rmtree(b.parent)
    with pytest.raises(RuntimeError, match="no encuentro"):
        ia.binario(cfg)


def test_comparacion_con_fallas_es_error_y_no_un_informe_vacio(cfg, tmp_path, monkeypatch):
    casos = tmp_path / "casos.csv"
    casos.write_text("caso_id,unidad,actividad,nombre,respuesta,uso_ia,autoevaluacion,docente_C1\n"
                     "1,BIO6-ALIM,A1,Ana,Elegí la polenta porque es de maíz y puede ser transgénico,,,Logrado\n", encoding="utf-8")
    def rota(*a, **k):
        raise RuntimeError("no encuentro el programa de la IA")
    monkeypatch.setattr(ia, "evaluar", rota)
    antes = set((cfg.raiz / "evals" / "resultados").glob("*.md"))
    with pytest.raises(SystemExit, match="No se pudo comparar"):
        evals.correr(cfg, casos)
    assert set((cfg.raiz / "evals" / "resultados").glob("*.md")) == antes
