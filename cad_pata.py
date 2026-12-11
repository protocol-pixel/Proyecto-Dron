# -*- coding: utf-8 -*-
"""Pata de aterrizaje del Dron-Agro, con brida de sujecion.

DECISION DE DISENO (2026-09-08)
La pata original era un Ø8 x 47 macizo que entraba en el agujero Ø8 del
brazo con holgura CERO, tapaba el paso de cables y no tenia sujecion.

Se resuelve colgandola de los dos tornillos interiores del motor: la brida
lleva dos agujeros Ø3.2 a 16 mm, que es el patron del motor 2207, asi que
los mismos M3 que sujetan el motor sujetan la pata. Ventajas:
  - no se taladra ningun agujero nuevo en el brazo: DA-01 sigue valido
  - no hay herrajes nuevos, solo tornillos mas largos
  - el agujero Ø8 queda libre para el eje y los cables, como dice la
    seccion 6 del README

Posicion: la brida se centra en el agujero interior del patron de motor,
o sea a radio 102 del centro del dron en vez de 110. El apoyo pasa de
220 a 204 mm entre patas opuestas, que sigue siendo estable.

Origen de la pieza: centro del pie, cara de apoyo. El eje Z sube hacia el
brazo. La cara superior de la brida (Z=45) apoya contra la cara inferior
del brazo (Z=-2 en el dron), asi que el pie queda en Z=-47: los mismos
10 mm de proteccion bajo la camara que ya tenia.
"""
import FreeCAD as App
import Part, Sketcher, math, os

from pathlib import Path
CARPETA = str(Path(__file__).resolve().parent)
# los .FCStd viven en la subcarpeta planos/: son los que se abren
# para exportar el PDF. Los .step y .stl se quedan fuera.
PLANOS = os.path.join(CARPETA, "planos")

D_PATA    = 8.0      # diametro del cuerpo
ALTO      = 45.0     # del pie a la cara de apoyo
BRIDA_E   = 4.0      # espesor de la brida
BRIDA_X   = 10.0     # ancho de la brida
BRIDA_Y   = 25.0     # largo de la brida (entre los dos tornillos, con orillo)
MOTOR_PASO = 16.0    # patron del motor 2207
D_TORNILLO = 3.2
CHAFLAN_PIE = 0.8    # rompe el canto del pie

R = D_PATA/2.0
Z_BRIDA = ALTO - BRIDA_E

V = App.Vector
C = Sketcher.Constraint

doc = App.newDocument("Pata_Dron_Agro")
body = doc.addObject("PartDesign::Body", "Pata")
doc.recompute()
planoXY = [o for o in body.Origin.OriginFeatures if o.Role == "XY_Plane"][0]

# ---------------- cuerpo cilindrico ----------------
sk = doc.addObject("Sketcher::SketchObject", "Cuerpo")
body.addObject(sk)
sk.AttachmentSupport = [(planoXY, "")]
sk.MapMode = "FlatFace"
sk.addGeometry(Part.Circle(V(0, 0, 0), V(0, 0, 1), R), False)
sk.addConstraint(C("Radius", 0, R))
sk.addConstraint(C("DistanceX", 0, 3, 0.0))
sk.addConstraint(C("DistanceY", 0, 3, 0.0))
doc.recompute()

pad = doc.addObject("PartDesign::Pad", "Cuerpo_extruido")
body.addObject(pad)
pad.Profile = sk
pad.Length = Z_BRIDA
doc.recompute()
print("### cuerpo: %s  vol %.1f mm3" % (pad.State, pad.Shape.Volume))

# ---------------- brida ----------------
skb = doc.addObject("Sketcher::SketchObject", "Brida")
body.addObject(skb)
skb.AttachmentSupport = [(planoXY, "")]
skb.MapMode = "FlatFace"
# el croquis de la brida se sube al final del cuerpo; el desplazamiento va
# en el CROQUIS, no en la extrusion (la extrusion no tiene AttachmentOffset)
skb.AttachmentOffset = App.Placement(V(0, 0, Z_BRIDA), App.Rotation())
hx, hy = BRIDA_X/2.0, BRIDA_Y/2.0
esq = [V(-hx, -hy, 0), V(hx, -hy, 0), V(hx, hy, 0), V(-hx, hy, 0)]
for i in range(4):
    skb.addGeometry(Part.LineSegment(esq[i], esq[(i+1) % 4]), False)
for i in range(4):
    skb.addConstraint(C("Coincident", i, 2, (i+1) % 4, 1))
skb.addConstraint(C("Horizontal", 0))
skb.addConstraint(C("Vertical", 1))
skb.addConstraint(C("Horizontal", 2))
skb.addConstraint(C("Vertical", 3))
skb.addConstraint(C("DistanceX", 0, 1, 0, 2, BRIDA_X))
skb.addConstraint(C("DistanceY", 1, 1, 1, 2, BRIDA_Y))
skb.addConstraint(C("DistanceX", 0, 1, -hx))
skb.addConstraint(C("DistanceY", 0, 1, -hy))
doc.recompute()

padb = doc.addObject("PartDesign::Pad", "Brida_extruida")
body.addObject(padb)
padb.Profile = skb
padb.Length = BRIDA_E
doc.recompute()
print("### brida: %s  vol acumulado %.1f mm3" % (padb.State, body.Shape.Volume))

# ---------------- agujeros de la brida ----------------
ska = doc.addObject("Sketcher::SketchObject", "Agujeros")
body.addObject(ska)
ska.AttachmentSupport = [(planoXY, "")]
ska.MapMode = "FlatFace"
ska.AttachmentOffset = App.Placement(V(0, 0, Z_BRIDA), App.Rotation())
for i, y in enumerate((MOTOR_PASO/2.0, -MOTOR_PASO/2.0)):
    ska.addGeometry(Part.Circle(V(0, y, 0), V(0, 0, 1), D_TORNILLO/2.0), False)
    ska.addConstraint(C("Radius", i, D_TORNILLO/2.0))
    ska.addConstraint(C("DistanceX", i, 3, 0.0))
    ska.addConstraint(C("DistanceY", i, 3, y))
doc.recompute()

poc = doc.addObject("PartDesign::Pocket", "Agujeros_brida")
body.addObject(poc)
poc.Profile = ska
poc.Type = 0
poc.Length = BRIDA_E + 2.0
# hacia +Z: la brida esta ENCIMA del croquis. Sin esto el corte va hacia
# abajo, al cuerpo cilindrico, donde los agujeros a +/-8 caen fuera del Ø8
# y no cortan nada.
poc.Reversed = True
doc.recompute()
print("### agujeros:", poc.State)

# ---------------- rebaje para el paso de cables ----------------
# La brida se centra a 8 mm del agujero Ø8 del brazo, e invadia 1 mm de su
# boca: medido, 12.3 mm3 en el camino de los cables. Un rebaje semicircular
# Ø9 centrado en ese agujero lo despeja sin tocar la zona de los tornillos.
D_CABLES = 9.0
X_CABLES = 8.0          # el agujero de cables esta 8 mm hacia fuera
skc = doc.addObject("Sketcher::SketchObject", "Rebaje_cables")
body.addObject(skc)
skc.AttachmentSupport = [(planoXY, "")]
skc.MapMode = "FlatFace"
skc.AttachmentOffset = App.Placement(V(0, 0, Z_BRIDA), App.Rotation())
skc.addGeometry(Part.Circle(V(X_CABLES, 0, 0), V(0, 0, 1), D_CABLES/2.0), False)
skc.addConstraint(C("Radius", 0, D_CABLES/2.0))
skc.addConstraint(C("DistanceX", 0, 3, X_CABLES))
skc.addConstraint(C("DistanceY", 0, 3, 0.0))
doc.recompute()

pocc = doc.addObject("PartDesign::Pocket", "Rebaje")
body.addObject(pocc)
pocc.Profile = skc
pocc.Type = 0
pocc.Length = BRIDA_E + 2.0
pocc.Reversed = True
doc.recompute()
print("### rebaje de cables:", pocc.State)

# ---------------- chaflan del pie ----------------
aristas = []
for i, e in enumerate(body.Shape.Edges):
    c = e.Curve
    if isinstance(c, Part.Circle) and abs(c.Radius - R) < 1e-6 \
       and abs(e.Vertexes[0].Point.z) < 1e-6:
        aristas.append("Edge%d" % (i+1))
if aristas:
    cha = doc.addObject("PartDesign::Chamfer", "Chaflan_pie")
    body.addObject(cha)
    cha.Base = (pocc, aristas)
    cha.Size = CHAFLAN_PIE
    doc.recompute()
    print("### chaflan del pie: %s (%s)" % (cha.State, aristas))

# ---------------- verificacion ----------------
forma = body.Shape
bb = forma.BoundBox
print("### caja: %.2f x %.2f x %.2f mm" % (bb.XLength, bb.YLength, bb.ZLength))
print("### volumen: %.1f mm3 | solido=%s | solidos=%d"
      % (forma.Volume, forma.isValid(), len(forma.Solids)))

# los dos M3 deben pasar
libres = 0
for y in (MOTOR_PASO/2.0, -MOTOR_PASO/2.0):
    barra = Part.makeCylinder(1.5, BRIDA_E + 6, V(0, y, Z_BRIDA - 3))
    if forma.common(barra).Volume < 0.01:
        libres += 1
print("### tornillos M3 que pasan por la brida: %d de 2" % libres)

doc.saveAs(os.path.join(PLANOS, "Pata_Dron_Agro.FCStd"))
import Import, Mesh
Import.export([body], os.path.join(CARPETA, "Pata_Dron_Agro.step"))
Mesh.export([body], os.path.join(CARPETA, "Pata_Aterrizaje_x4.stl"))
print("### guardado .FCStd, .step y .stl")
