# -*- coding: utf-8 -*-
"""Planos acotados de las tres placas del hub.

Se apoya en lo aprendido con el brazo y el standoff:
  - las cotas van con References2D, sobre la geometria proyectada
  - entre dos circulos se mide entre BORDES, asi que las distancias entre
    agujeros se acotan entre vertices de centro
  - los vertices de la vista vienen SIN escalar, las aristas a veces si;
    los buscadores prueban ambas escalas
  - el centro de la placa no es un vertice de la pieza: se crea como
    vertice cosmetico para poder acotar los radios 26 y 36 desde el
"""
import FreeCAD as App
import Part, math, os

from pathlib import Path
CARPETA = str(Path(__file__).resolve().parent)
# los .FCStd viven en la subcarpeta planos/: son los que se abren
# para exportar el PDF. Los .step y .stl se quedan fuera.
PLANOS = os.path.join(CARPETA, "planos")
PLANTILLA = os.path.join(CARPETA, "plantillas", "A3_ISO5457_es.svg")

STACK = 30.5
CAMARA_X = 12.0

import sys
sys.path.insert(0, CARPETA)
from cad_comun import NOTAS_ALUMINIO, notas_de, poner_notas, poner_isometrico, escribir_rotulo

PLACAS = [
    ("Placa_Inferior", 64.0, True,  True,  "DA-03", "PLACA INFERIOR DEL HUB"),
    ("Placa_Superior", 64.0, True,  False, "DA-04", "PLACA SUPERIOR DEL HUB"),
    ("Placa_Techo",    44.0, False, False, "DA-05", "PLACA TECHO"),
]

def circulo(vista, d, x=None, y=None, tol=0.05):
    for sc in (1.0, float(vista.Scale)):
        for i, e in enumerate(vista.getVisibleEdges()):
            c = e.Curve
            if not isinstance(c, Part.Circle) or abs(2*c.Radius/sc - d) > tol:
                continue
            if x is not None and abs(c.Center.x/sc - x) > tol:
                continue
            if y is not None and abs(c.Center.y/sc - y) > tol:
                continue
            return "Edge%d" % i
    print("###   aviso: sin circulo D=%s en (%s,%s)" % (d, x, y))
    return None

def recta(vista, largo, vertical=True, tol=0.05):
    for sc in (1.0, float(vista.Scale)):
        for i, e in enumerate(vista.getVisibleEdges()):
            if isinstance(e.Curve, Part.Line) and len(e.Vertexes) == 2 \
               and abs(e.Length/sc - largo) < tol:
                a, b = e.Vertexes[0].Point, e.Vertexes[1].Point
                if (abs(a.x - b.x) < 1e-6) == vertical:
                    return "Edge%d" % i
    print("###   aviso: sin recta de %s mm" % largo)
    return None

def vertice(vista, x, y, tol=0.04):
    for i, p in enumerate(vista.getVisibleVertexes()):
        q = getattr(p, "Point", p)
        if abs(q.x - x) < tol and abs(q.y - y) < tol:
            return "Vertex%d" % i
    print("###   aviso: sin vertice en (%s,%s)" % (x, y))
    return None

for nombre, lado, con_sand, con_cam, num, titulo in PLACAS:
    doc = App.openDocument(os.path.join(PLANOS, nombre + ".FCStd"))
    body = doc.getObject(nombre)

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

    # A 2.5:1 una placa de 64 mm ocupa 160 mm de papel y la escalera de
    # cotas se salia por el borde superior de la A3. A 2:1 ocupa 128 y
    # quedan ~40 mm libres arriba.
    esc = 3.0 if lado < 50 else 2.0
    planta = doc.addObject("TechDraw::DrawViewPart", "Vista_Planta")
    pag.addView(planta)
    planta.Source = [body]
    planta.Direction = App.Vector(0, 0, 1)
    planta.XDirection = App.Vector(1, 0, 0)
    planta.Scale = esc
    planta.X, planta.Y = 150, 200

    canto = doc.addObject("TechDraw::DrawViewPart", "Vista_Canto")
    pag.addView(canto)
    canto.Source = [body]
    canto.Direction = App.Vector(0, -1, 0)
    canto.XDirection = App.Vector(1, 0, 0)
    canto.Scale = esc
    canto.X, canto.Y = 150, 88
    doc.recompute()

    # centro de la placa como marca, para acotar los radios desde el
    planta.makeCosmeticVertex3d(App.Vector(0, 0, 0))
    doc.recompute()

    h = STACK/2.0
    d = lado/2.0
    r26 = 26.0*math.sqrt(0.5)
    r36 = 36.0*math.sqrt(0.5)

    V_CENTRO = vertice(planta, 0.0, 0.0)
    V_STK_A = vertice(planta, -h, h)
    V_STK_B = vertice(planta, h, h)
    V_STK_C = vertice(planta, h, -h)

    # dim.X y dim.Y son milimetros de PAPEL desde el centro de la vista, no
    # milimetros de pieza. La placa dibujada ocupa lado*escala, o sea MED de
    # medio lado: cualquier etiqueta con |X| o |Y| menor que MED cae ENCIMA
    # del dibujo. Todas las cotas se colocan fuera de ese cuadrado.
    MED = lado*esc/2.0

    COTAS = [
        ("Lado_X",   "DistanceX", planta, [vertice(planta, -d, -d), vertice(planta, d, -d)],
         lado, 0, MED + 18),
        ("Lado_Y",   "DistanceY", planta, [vertice(planta, d, -d), vertice(planta, d, d)],
         lado, MED + 18, 0),
        ("Stack_X",  "DistanceX", planta, [V_STK_A, V_STK_B],
         STACK, 0, -(MED + 34)),
        ("Stack_Y",  "DistanceY", planta, [V_STK_B, V_STK_C],
         STACK, -(MED + 18), 0),
        # fuera del cuadrado, no en la esquina: en la esquina se salia
        ("Tornillo", "Diameter",  planta, [circulo(planta, 3.2, -h, h)],
         3.2, -(MED + 40), MED*0.45),
        ("Espesor",  "Distance",  canto,  [recta(canto, 2.0, True)],
         2.0, -(MED + 18), 0),
    ]
    if con_sand:
        COTAS.append(("Radio_26", "Distance", planta,
                      [V_CENTRO, vertice(planta, r26, r26)], 26.0,
                      MED + 40, MED*0.25))
        COTAS.append(("Radio_36", "Distance", planta,
                      [V_CENTRO, vertice(planta, r36, r36)], 36.0,
                      MED + 40, MED*0.60))
    if con_cam:
        COTAS.append(("Camara_X", "DistanceX", planta,
                      [V_CENTRO, vertice(planta, CAMARA_X, 0.0)], CAMARA_X,
                      0, -(MED + 18)))

    ok = 0
    for cn, tipo, vista, refs, esperado, dx, dy in COTAS:
        if any(r is None for r in refs):
            print("### %-10s %-10s sin referencia, omitida" % (nombre, cn))
            continue
        dim = doc.addObject("TechDraw::DrawViewDimension", cn)
        pag.addView(dim)
        dim.Type = tipo
        dim.References2D = [(vista, tuple(refs))] if len(refs) > 1 else [(vista, refs[0])]
        dim.X, dim.Y = dx, dy
        doc.recompute()
        v = dim.getRawValue()
        bien = abs(v - esperado) < 0.02
        ok += bien
        if not bien:
            print("###   %-10s medido=%.3f esperado=%.3f <-- NO" % (cn, v, esperado))
    print("### %-15s %s: %d de %d cotas correctas" % (nombre, num, ok, len(COTAS)))

    # Cantidad de agujeros delante del diametro: sin esto el plano dice
    # "O3.2" una vez y hay que contarlos en el dibujo.
    n_agujeros = 4 + (8 if con_sand else 0) + (2 if con_cam else 0)
    o = doc.getObject("Tornillo")
    if o:
        o.FormatSpec = "%d× ⌀%%.2w" % n_agujeros
        print("###   %s: %d agujeros O3.2" % (nombre, n_agujeros))
    doc.recompute()

    escribir_rotulo(tpl, [
        ("title", titulo),
        ("part_material", "Aluminio 6061-T6"),
        ("scale", "%g:1" % esc),
        ("drawing_number", num),
    ])
    poner_notas(doc, pag, notas_de(
        NOTAS_ALUMINIO, 1,
        ["Mecanizado en fresadora CNC a partir de plancha de 2 mm.",
         "Caras paralelas: la placa es la referencia del hub."]))
    doc.recompute()
    poner_isometrico(doc, pag, body)


    doc.recompute()
    doc.save()
    App.closeDocument(doc.Name)

print("### listo")
