# -*- coding: utf-8 -*-
"""Plano acotado de la pata de aterrizaje (DA-06).

Tres vistas porque la pieza lo pide: la planta describe la brida y sus
agujeros, la frontal da las alturas, y hace falta una vista inferior para
poder acotar el Ø8 del cuerpo — desde arriba lo tapa la brida.

Mismas reglas que en los otros planos:
  - cotas con References2D, sobre la geometria proyectada
  - distancias entre agujeros de vertice a vertice, nunca entre circulos
  - dim.X y dim.Y son milimetros de PAPEL desde el centro de la vista
"""
import FreeCAD as App
import Part, os

from pathlib import Path
CARPETA = str(Path(__file__).resolve().parent)
PLANOS = os.path.join(CARPETA, "planos")
PLANTILLA = os.path.join(CARPETA, "plantillas", "A3_ISO5457_es.svg")

BRIDA_X, BRIDA_Y, BRIDA_E = 10.0, 25.0, 4.0
PASO = 16.0
D_TORNILLO, D_CUERPO, D_REBAJE = 3.2, 8.0, 9.0
ALTO = 45.0
X_REBAJE = 8.0
ESC = 3.0

import sys
sys.path.insert(0, CARPETA)
from cad_comun import NOTAS_ALUMINIO, NOTAS_IMPRESION, notas_de, poner_notas, poner_isometrico, escribir_rotulo


doc = App.openDocument(os.path.join(PLANOS, "Pata_Dron_Agro.FCStd"))
body = doc.getObject("Pata")

for n in [o.Name for o in doc.Objects if o.TypeId.startswith("TechDraw::")]:
    try:
        doc.removeObject(n)
    except Exception:
        pass
doc.recompute()

pag = doc.addObject("TechDraw::DrawPage", "Plano")
tpl = doc.addObject("TechDraw::DrawSVGTemplate", "Plantilla")
tpl.Template = PLANTILLA
pag.Template = tpl

def vista(nombre, direccion, x, y):
    v = doc.addObject("TechDraw::DrawViewPart", nombre)
    pag.addView(v)
    v.Source = [body]
    v.Direction = App.Vector(*direccion)
    v.XDirection = App.Vector(1, 0, 0)
    v.Scale = ESC
    v.X, v.Y = x, y
    return v

planta   = vista("Vista_Planta",   (0, 0, 1),  110, 215)
frontal  = vista("Vista_Frontal",  (0, -1, 0), 240, 195)
# Esta vista NO se rota. Hubo una version con Rotation=180 puesta por creer
# que TechDraw la dibujaba con el pie arriba; era al reves y la media vuelta
# volteo la pieza. La pata tiene la brida modelada en Z=41..45 (medido
# cortando el solido en rodajas: donde el ancho pasa de 8 a 25 mm), o sea
# ya esta como se usa, y TechDraw dibuja la Z hacia arriba del papel.
# Comprobado exportando la pagina a DXF, que usa la Y del papel: la franja
# ancha de 30 mm tiene que quedar ARRIBA.
inferior = vista("Vista_Inferior", (0, 0, -1), 110, 122)
doc.recompute()
print("### planta %d aristas / %d vertices | frontal %d / %d | inferior %d / %d"
      % (len(planta.getVisibleEdges()), len(planta.getVisibleVertexes()),
         len(frontal.getVisibleEdges()), len(frontal.getVisibleVertexes()),
         len(inferior.getVisibleEdges()), len(inferior.getVisibleVertexes())))

# marca en el centro de la brida, para acotar la posicion del rebaje
planta.makeCosmeticVertex3d(App.Vector(0, 0, ALTO))
doc.recompute()

def circulo(v, d, tol=0.06):
    for sc in (1.0, float(v.Scale)):
        for i, e in enumerate(v.getVisibleEdges()):
            c = e.Curve
            if isinstance(c, Part.Circle) and abs(2*c.Radius/sc - d) < tol:
                return "Edge%d" % i
    print("###   aviso: sin circulo D=%s en %s" % (d, v.Name))
    return None

def recta(v, largo, vertical=True, tol=0.06):
    for sc in (1.0, float(v.Scale)):
        for i, e in enumerate(v.getVisibleEdges()):
            if isinstance(e.Curve, Part.Line) and len(e.Vertexes) == 2 \
               and abs(e.Length/sc - largo) < tol:
                a, b = e.Vertexes[0].Point, e.Vertexes[1].Point
                if (abs(a.x - b.x) < 1e-6) == vertical:
                    return "Edge%d" % i
    print("###   aviso: sin recta de %s en %s" % (largo, v.Name))
    return None

def vertice(v, x, y, tol=0.05):
    """Los vertices tampoco vienen con escala consistente: en la vista de
    planta salen sin escalar y en la frontal escalados por Scale. Se prueban
    las dos, igual que con las aristas."""
    for sc in (1.0, float(v.Scale)):
        for i, p in enumerate(v.getVisibleVertexes()):
            q = getattr(p, "Point", p)
            if abs(q.x/sc - x) < tol and abs(q.y/sc - y) < tol:
                return "Vertex%d" % i
    print("###   aviso: sin vertice en (%s,%s) de %s" % (x, y, v.Name))
    return None

def vertice_extremo(v, arriba=True):
    """El vertice mas alto o mas bajo de la vista. Sirve para acotar la
    altura total sin depender de si la pieza se dibujo derecha o invertida."""
    mejor, idx = None, None
    for i, p in enumerate(v.getVisibleVertexes()):
        q = getattr(p, "Point", p)
        if mejor is None or (q.y > mejor if arriba else q.y < mejor):
            mejor, idx = q.y, i
    return "Vertex%d" % idx if idx is not None else None

hx, hy = BRIDA_X/2.0, BRIDA_Y/2.0
MX = hx*ESC          # medio ancho dibujado de la brida en planta
MY = hy*ESC          # medio largo dibujado
MZ = ALTO*ESC/2.0    # medio alto dibujado en la vista frontal

COTAS = [
    ("Brida_X",     "DistanceX", planta,
     [vertice(planta, -hx, -hy), vertice(planta, hx, -hy)], BRIDA_X, 0, -(MY+20)),
    ("Brida_Y",     "DistanceY", planta,
     [vertice(planta, hx, -hy), vertice(planta, hx, hy)], BRIDA_Y, MX+30, 0),
    ("Paso_M3",     "DistanceY", planta,
     [vertice(planta, 0.0, -PASO/2), vertice(planta, 0.0, PASO/2)], PASO, -(MX+22), 0),
    ("Tornillo_D",  "Diameter",  planta, [circulo(planta, D_TORNILLO)],
     D_TORNILLO, -(MX+40), MY+22),
    ("Rebaje_D",    "Diameter",  planta, [circulo(planta, D_REBAJE)],
     D_REBAJE, MX+40, -(MY+22)),
    ("Rebaje_X",    "DistanceX", planta,
     [vertice(planta, 0.0, 0.0), vertice(planta, X_REBAJE, 0.0)], X_REBAJE, 0, MY+20),
    ("Altura",      "DistanceY", frontal,
     [vertice_extremo(frontal, False), vertice_extremo(frontal, True)],
     ALTO, -(MX+26), 0),
    ("Brida_e",     "Distance",  frontal, [recta(frontal, BRIDA_E, True)],
     BRIDA_E, MX+26, MZ*0.75),
    ("Cuerpo_D",    "Diameter",  inferior, [circulo(inferior, D_CUERPO)],
     D_CUERPO, MX+34, -(MX+26)),
]

ok = 0
for nombre, tipo, v, refs, esperado, dx, dy in COTAS:
    if any(r is None for r in refs):
        print("### %-12s sin referencia, omitida" % nombre)
        continue
    d = doc.addObject("TechDraw::DrawViewDimension", nombre)
    pag.addView(d)
    d.Type = tipo
    d.References2D = [(v, tuple(refs))] if len(refs) > 1 else [(v, refs[0])]
    d.X, d.Y = dx, dy
    doc.recompute()
    val = d.getRawValue()
    bien = abs(val - esperado) < 0.03
    ok += bien
    print("### %-12s %-10s medido=%8.3f esperado=%8.3f %s"
          % (nombre, tipo, val, esperado, "ok" if bien else "<-- NO"))
print("### %d de %d cotas correctas" % (ok, len(COTAS)))

# los dos agujeros de la brida son iguales: se anota la cantidad
o = doc.getObject("Tornillo_D")
if o:
    o.FormatSpec = "2× ⌀%.2w"
    print("### formato del tornillo: 2x diametro")
doc.recompute()

escribir_rotulo(tpl, [
    ("title", "PATA DE ATERRIZAJE"),
    ("part_material", "PLA o PETG"),
    ("scale", "3:1"),
    ("drawing_number", "DA-06"),
])
poner_notas(doc, pag, notas_de(
    NOTAS_IMPRESION, 4,
    ["El FDM cierra agujeros 0.1-0.2 mm: probar un M3 antes.",
     "Se sujeta con los tornillos del motor: usar M3x14."]))
doc.recompute()
poner_isometrico(doc, pag, body)


doc.recompute()
doc.save()
print("### guardado")
