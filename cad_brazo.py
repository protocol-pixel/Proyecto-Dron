# -*- coding: utf-8 -*-
"""Brazo del Dron-Agro como solido parametrico de PartDesign.

Origen de la pieza: extremo interior del brazo, sobre la linea de centros,
cara inferior. El eje X apunta hacia el motor.
Cotas tomadas midiendo el STL, no del README.
"""
import FreeCAD as App
import Part, Sketcher, math, os

from pathlib import Path
CARPETA = str(Path(__file__).resolve().parent)
# los .FCStd viven en la subcarpeta planos/: son los que se abren
# para exportar el PDF. Los .step y .stl se quedan fuera.
PLANOS = os.path.join(CARPETA, "planos")

# ---------------- parametros ----------------
# Vienen de parametros.py y no se escriben aqui: el mismo dato estaba
# repetido en este script, en cad_plano.py y en cad_ensamble.py.
import sys
sys.path.insert(0, CARPETA)
from parametros import (LARGO, ANCHO, ESPESOR, PAD_D, PAD_X, D_TORNILLO,
                        D_EJE, MOTOR_PASO, X_STACK, X_SAND_1, X_SAND_2,
                        R_INTERIOR, comprobar)
comprobar()
print("### brazo de %.0f mm, arranca a radio %.0f del centro"
      % (LARGO, R_INTERIOR))

R = PAD_D/2.0
SEMI = ANCHO/2.0
DX_TAN = math.sqrt(R*R - SEMI*SEMI)
X_TAN = PAD_X - DX_TAN
ANG = math.atan2(SEMI, -DX_TAN)

doc = App.newDocument("Brazo_Dron_Agro")
body = doc.addObject("PartDesign::Body", "Brazo")
doc.recompute()

planoXY = None
for o in body.Origin.OriginFeatures:
    if o.Role == "XY_Plane":
        planoXY = o
print("### plano de trabajo:", planoXY.Name if planoXY else "NO ENCONTRADO")

V = App.Vector
C = Sketcher.Constraint

# ---------------- croquis del contorno ----------------
sk = doc.addObject("Sketcher::SketchObject", "Contorno")
body.addObject(sk)
sk.AttachmentSupport = [(planoXY, "")]
sk.MapMode = "FlatFace"

p1 = V(0, -SEMI, 0)
p2 = V(0,  SEMI, 0)
p3 = V(X_TAN,  SEMI, 0)
p4 = V(X_TAN, -SEMI, 0)

sk.addGeometry(Part.LineSegment(p1, p2), False)                        # 0
sk.addGeometry(Part.LineSegment(p2, p3), False)                        # 1
sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(PAD_X, 0, 0),
                                            V(0, 0, 1), R), -ANG, ANG), False)  # 2
sk.addGeometry(Part.LineSegment(p4, p1), False)                        # 3

# cierre del perfil
sk.addConstraint(C("Coincident", 0, 2, 1, 1))
sk.addConstraint(C("Coincident", 1, 2, 2, 2))
sk.addConstraint(C("Coincident", 2, 1, 3, 1))
sk.addConstraint(C("Coincident", 3, 2, 0, 1))
# forma
sk.addConstraint(C("Vertical", 0))
sk.addConstraint(C("Horizontal", 1))
sk.addConstraint(C("Horizontal", 3))
# cotas: solo las necesarias, sin duplicar informacion
sk.addConstraint(C("DistanceX", 0, 1, 0.0))          # extremo interior en X=0
sk.addConstraint(C("DistanceY", 0, 1, -SEMI))        # borde inferior
sk.addConstraint(C("DistanceY", 0, 2,  SEMI))        # borde superior
sk.addConstraint(C("DistanceX", 2, 3, PAD_X))        # centro del pad
sk.addConstraint(C("DistanceY", 2, 3, 0.0))
sk.addConstraint(C("Radius", 2, R))
doc.recompute()
gl = sk.solve()
print("### contorno: solve=%d  grados de libertad restantes=%d  restricciones=%d"
      % (gl, sk.getDatum and 0 or 0, sk.ConstraintCount))
print("### contorno valido:", sk.Shape.isValid(), "| aristas:", len(sk.Shape.Edges))

pad = doc.addObject("PartDesign::Pad", "Extrusion")
body.addObject(pad)          # encadenar al cuerpo: sin esto la operacion
pad.Profile = sk             # siguiente no encuentra solido base
pad.Length = ESPESOR
doc.recompute()
print("### extrusion:", "ok" if pad.Shape.Volume > 0 else "FALLO",
      "| volumen %.3f cm3" % (pad.Shape.Volume/1000.0))

# ---------------- croquis de agujeros ----------------
sk2 = doc.addObject("Sketcher::SketchObject", "Agujeros")
body.addObject(sk2)
sk2.AttachmentSupport = [(planoXY, "")]
sk2.MapMode = "FlatFace"

AGUJEROS = [
    (X_STACK,  0.0, D_TORNILLO),
    (X_SAND_1, 0.0, D_TORNILLO),
    (X_SAND_2, 0.0, D_TORNILLO),
    (PAD_X - MOTOR_PASO/2,  MOTOR_PASO/2, D_TORNILLO),
    (PAD_X - MOTOR_PASO/2, -MOTOR_PASO/2, D_TORNILLO),
    (PAD_X + MOTOR_PASO/2,  MOTOR_PASO/2, D_TORNILLO),
    (PAD_X + MOTOR_PASO/2, -MOTOR_PASO/2, D_TORNILLO),
    (PAD_X, 0.0, D_EJE),
]
for i, (x, y, d) in enumerate(AGUJEROS):
    sk2.addGeometry(Part.Circle(V(x, y, 0), V(0, 0, 1), d/2.0), False)
    sk2.addConstraint(C("Radius", i, d/2.0))
    sk2.addConstraint(C("DistanceX", i, 3, x))
    sk2.addConstraint(C("DistanceY", i, 3, y))
doc.recompute()
print("### agujeros: solve=%d  circulos=%d" % (sk2.solve(), sk2.GeometryCount))

poc = doc.addObject("PartDesign::Pocket", "Agujeros_pasantes")
body.addObject(poc)
poc.Profile = sk2
poc.Type = 1            # a traves de todo
poc.Reversed = True
doc.recompute()
print("### vaciado:", poc.State)

# ---------------- verificacion ----------------
forma = body.Shape
bb = forma.BoundBox
print("### caja: %.2f x %.2f x %.2f mm" % (bb.XLength, bb.YLength, bb.ZLength))
print("### volumen: %.3f cm3   (el STL original era de 130 mm: 7.230)" % (forma.Volume/1000.0))
print("### solido valido:", forma.isValid(), "| solidos:", len(forma.Solids),
      "| caras:", len(forma.Faces))

doc.saveAs(os.path.join(PLANOS, "Brazo_Dron_Agro.FCStd"))
import Import
Import.export([body], os.path.join(CARPETA, "Brazo_Dron_Agro.step"))
print("### guardado .FCStd y .step")
