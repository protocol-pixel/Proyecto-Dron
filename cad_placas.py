# -*- coding: utf-8 -*-
"""Las tres placas del hub del Dron-Agro, como solidos parametricos.

Motivo de rehacerlas: en el modelo de Blender las tres placas eran macizas
en todas las posiciones de tornillo. Comprobado con 30 pernos de prueba:
ninguno pasaba, y cada posicion tenia 14.0 mm3 de material, o sea un
cilindro completo. El hub no se podia armar.

Origen de cada pieza: centro geometrico, cara inferior. Eje Z hacia arriba.

Patron de agujeros (todos Ø3.2, M3 con holgura):
  - stack de electronica: 30.5 x 30.5 mm  ->  (+/-15.25, +/-15.25)
  - pernos sandwich: 2 por brazo, a radios 26 y 36 sobre las diagonales
    a 45/135/225/315 grados, que es por donde corren los brazos
  - soporte de camara: solo en la placa inferior, a +/-12 mm en X
"""
import FreeCAD as App
import Part, Sketcher, math, os

from pathlib import Path
CARPETA = str(Path(__file__).resolve().parent)
# los .FCStd viven en la subcarpeta planos/: son los que se abren
# para exportar el PDF. Los .step y .stl se quedan fuera.
PLANOS = os.path.join(CARPETA, "planos")

D_TORNILLO = 3.2
ESPESOR    = 2.0
STACK_PASO = 30.5
RADIOS_SAND = (26.0, 36.0)
ANG_BRAZOS = (45.0, 135.0, 225.0, 315.0)
CAMARA_X = 12.0

def stack():
    h = STACK_PASO/2.0
    return [(sx*h, sy*h) for sx in (1, -1) for sy in (1, -1)]

def sandwich():
    p = []
    for a in ANG_BRAZOS:
        for r in RADIOS_SAND:
            p.append((r*math.cos(math.radians(a)), r*math.sin(math.radians(a))))
    return p

PLACAS = [
    ("Placa_Inferior",  64.0, stack() + sandwich() + [(CAMARA_X, 0.0), (-CAMARA_X, 0.0)]),
    ("Placa_Superior",  64.0, stack() + sandwich()),
    ("Placa_Techo",     44.0, stack()),
]

V = App.Vector
C = Sketcher.Constraint

for nombre, lado, agujeros in PLACAS:
    doc = App.newDocument(nombre)
    body = doc.addObject("PartDesign::Body", nombre)
    doc.recompute()
    planoXY = [o for o in body.Origin.OriginFeatures if o.Role == "XY_Plane"][0]

    # --- contorno cuadrado centrado ---
    sk = doc.addObject("Sketcher::SketchObject", "Contorno")
    body.addObject(sk)
    sk.AttachmentSupport = [(planoXY, "")]
    sk.MapMode = "FlatFace"
    h = lado/2.0
    esq = [V(-h, -h, 0), V(h, -h, 0), V(h, h, 0), V(-h, h, 0)]
    for i in range(4):
        sk.addGeometry(Part.LineSegment(esq[i], esq[(i+1) % 4]), False)
    for i in range(4):
        sk.addConstraint(C("Coincident", i, 2, (i+1) % 4, 1))
    sk.addConstraint(C("Horizontal", 0))
    sk.addConstraint(C("Vertical", 1))
    sk.addConstraint(C("Horizontal", 2))
    sk.addConstraint(C("Vertical", 3))
    sk.addConstraint(C("DistanceX", 0, 1, 0, 2, lado))
    sk.addConstraint(C("DistanceY", 1, 1, 1, 2, lado))
    sk.addConstraint(C("DistanceX", 0, 1, -h))     # esquina inferior izquierda
    sk.addConstraint(C("DistanceY", 0, 1, -h))
    doc.recompute()
    print("###   %s contorno: solve=%d aristas=%d valido=%s"
          % (nombre, sk.solve(), len(sk.Shape.Edges), sk.Shape.isValid()))

    pad = doc.addObject("PartDesign::Pad", "Extrusion")
    body.addObject(pad)
    pad.Profile = sk
    pad.Length = ESPESOR
    doc.recompute()
    print("###   %s extrusion: %s vol=%.1f" % (nombre, pad.State, pad.Shape.Volume))

    # --- agujeros ---
    sk2 = doc.addObject("Sketcher::SketchObject", "Agujeros")
    body.addObject(sk2)
    sk2.AttachmentSupport = [(planoXY, "")]
    sk2.MapMode = "FlatFace"
    for i, (x, y) in enumerate(agujeros):
        sk2.addGeometry(Part.Circle(V(x, y, 0), V(0, 0, 1), D_TORNILLO/2.0), False)
        sk2.addConstraint(C("Radius", i, D_TORNILLO/2.0))
        sk2.addConstraint(C("DistanceX", i, 3, x))
        sk2.addConstraint(C("DistanceY", i, 3, y))
    doc.recompute()

    poc = doc.addObject("PartDesign::Pocket", "Agujeros_pasantes")
    body.addObject(poc)
    poc.Profile = sk2
    poc.Type = 1
    poc.Reversed = True
    doc.recompute()

    # --- verificacion ---
    forma = body.Shape
    bb = forma.BoundBox
    teorico = lado*lado*ESPESOR - len(agujeros)*math.pi*(D_TORNILLO/2)**2*ESPESOR
    libres = 0
    for (x, y) in agujeros:
        barra = Part.makeCylinder(1.5, ESPESOR+6, V(x, y, -3))
        if forma.common(barra).Volume < 0.01:
            libres += 1
    print("### %-15s %.1f x %.1f x %.1f | %d agujeros | vol %.1f mm3 (teorico %.1f) | "
          "solido=%s | pernos que pasan: %d/%d"
          % (nombre, bb.XLength, bb.YLength, bb.ZLength, len(agujeros),
             forma.Volume, teorico, forma.isValid(), libres, len(agujeros)))

    doc.saveAs(os.path.join(PLANOS, nombre + ".FCStd"))
    import Import, Mesh
    Import.export([body], os.path.join(CARPETA, nombre + ".step"))
    Mesh.export([body], os.path.join(CARPETA, nombre + ".stl"))
    App.closeDocument(doc.Name)

print("### listo")
