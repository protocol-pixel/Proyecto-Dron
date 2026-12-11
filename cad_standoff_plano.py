# -*- coding: utf-8 -*-
"""Plano acotado del standoff. Idempotente: borra la pagina y la rehace.

Mismas trampas de TechDraw que en cad_plano.py:
  - las cotas necesitan References2D, no References3D
  - una cota entre dos circulos mide entre bordes: hay que usar vertices
  - getVisibleEdges() a veces devuelve la geometria escalada y a veces no,
    asi que los buscadores prueban ambas escalas
"""
import FreeCAD as App
import Part, os

from pathlib import Path
RUTA = str(Path(__file__).resolve().parent)
# los .FCStd viven en la subcarpeta planos/: son los que se abren
# para exportar el PDF. Los .step y .stl se quedan fuera.
PLANOS = os.path.join(RUTA, "planos")
PLANTILLA = os.path.join(RUTA, "plantillas", "A3_ISO5457_es.svg")
CX = 0.0      # la pieza esta centrada en el eje

import sys
sys.path.insert(0, RUTA)
from cad_comun import NOTAS_ALUMINIO, NOTAS_IMPRESION, notas_de, poner_notas, poner_isometrico, escribir_rotulo


doc = App.openDocument(os.path.join(PLANOS, "Standoff_Dron_Agro.FCStd"))
body = doc.getObject("Standoff")

nombres = [o.Name for o in doc.Objects if o.TypeId.startswith("TechDraw::")]
for n in nombres:
    try:
        doc.removeObject(n)
    except Exception:
        pass
doc.recompute()

pag = doc.addObject("TechDraw::DrawPage", "Plano")
tpl = doc.addObject("TechDraw::DrawSVGTemplate", "Plantilla")
tpl.Template = PLANTILLA
pag.Template = tpl

# vista longitudinal: la que describe la pieza de torno
frontal = doc.addObject("TechDraw::DrawViewPart", "Vista_Frontal")
pag.addView(frontal)
frontal.Source = [body]
frontal.Direction = App.Vector(0, -1, 0)
frontal.XDirection = App.Vector(1, 0, 0)
frontal.Scale = 4.0
frontal.X, frontal.Y = 120, 150

# vista de planta: muestra los dos diametros
planta = doc.addObject("TechDraw::DrawViewPart", "Vista_Planta")
pag.addView(planta)
planta.Source = [body]
planta.Direction = App.Vector(0, 0, 1)
planta.XDirection = App.Vector(1, 0, 0)
planta.Scale = 4.0
planta.X, planta.Y = 230, 150
doc.recompute()
print("### frontal: %d aristas | planta: %d aristas"
      % (len(frontal.getVisibleEdges()), len(planta.getVisibleEdges())))

def circulo(vista, d, tol=0.05):
    for sc in (1.0, float(vista.Scale)):
        for i, e in enumerate(vista.getVisibleEdges()):
            c = e.Curve
            if isinstance(c, Part.Circle) and abs(2*c.Radius/sc - d) < tol:
                return "Edge%d" % i
    print("###   aviso: sin circulo D=%s en %s" % (d, vista.Name))
    return None

def recta(vista, largo, vertical=True, tol=0.05):
    for sc in (1.0, float(vista.Scale)):
        for i, e in enumerate(vista.getVisibleEdges()):
            if isinstance(e.Curve, Part.Line) and len(e.Vertexes) == 2 \
               and abs(e.Length/sc - largo) < tol:
                a, b = e.Vertexes[0].Point, e.Vertexes[1].Point
                if (abs(a.x - b.x) < 1e-6) == vertical:
                    return "Edge%d" % i
    print("###   aviso: sin recta de %s mm en %s" % (largo, vista.Name))
    return None

def vertice(vista, x, y, tol=0.04):
    """Vertice de la vista en (x,y) de la PIEZA, referido a su centroide.
    Los vertices, al contrario que las aristas, vienen siempre sin escalar."""
    for i, p in enumerate(vista.getVisibleVertexes()):
        q = getattr(p, "Point", p)
        if abs(q.x - x) < tol and abs(q.y - y) < tol:
            return "Vertex%d" % i
    print("###   aviso: sin vertice en (%s, %s) de %s" % (x, y, vista.Name))
    return None

# Con el chaflan ya no hay una arista recta de 20 mm: la longitud total se
# acota entre las dos caras, de vertice a vertice. En la vista frontal el
# centroide en altura esta a 10 mm, asi que las caras caen en -10 y +10.
V_ABAJO = vertice(frontal, -2.45, -10.0)
V_ARRIBA = vertice(frontal, -2.45, 10.0)

# Milimetros de PAPEL desde el centro de la vista. A escala 4 el standoff
# ocupa 22 x 80 mm en la vista frontal y 22 x 22 en la de planta.
MF = 20.0*frontal.Scale/2.0     # medio alto de la vista frontal
MP = 5.5*planta.Scale/2.0       # medio diametro en la vista de planta

COTAS = [
    ("Largo",       "DistanceY", frontal, [V_ABAJO, V_ARRIBA],          20.0, -34,   0),
    ("Pared_recta", "Distance",  frontal, [recta(frontal, 19.4, True)], 19.4,  34,   0),
    ("Diam_ext",    "Diameter",  planta,  [circulo(planta, 5.5)],        5.5,  MP+26,  MP+18),
    ("Diam_pasante","Diameter",  planta,  [circulo(planta, 3.2)],        3.2, -(MP+26), -(MP+18)),
]

ok = 0
for nombre, tipo, vista, refs, esperado, dx, dy in COTAS:
    if any(r is None for r in refs):
        print("### %-14s sin referencia, se omite" % nombre)
        continue
    d = doc.addObject("TechDraw::DrawViewDimension", nombre)
    pag.addView(d)
    d.Type = tipo
    d.References2D = [(vista, tuple(refs))] if len(refs) > 1 else [(vista, refs[0])]
    d.X, d.Y = dx, dy
    doc.recompute()
    v = d.getRawValue()
    bien = abs(v - esperado) < 0.02
    ok += bien
    print("### %-14s %-9s medido=%8.3f esperado=%8.3f %s" %
          (nombre, tipo, v, esperado, "ok" if bien else "<-- NO"))
print("### %d de %d cotas correctas" % (ok, len(COTAS)))

escribir_rotulo(tpl, [
    ("title", "STANDOFF M3 x 20"),
    ("part_material", "Aluminio 6061-T6"),
    ("scale", "4:1"),
    ("drawing_number", "DA-02"),
])
poner_notas(doc, pag, notas_de(
    NOTAS_ALUMINIO, 4,
    ["Torneado CNC a partir de barra redonda de 6 mm.",
     "Chaflan 0.3 x 45 en las cuatro aristas circulares.",
     "Sin rosca: pasa un M3 largo con tuerca."]))
doc.recompute()
poner_isometrico(doc, pag, body)


doc.recompute()
doc.save()
print("### guardado")
