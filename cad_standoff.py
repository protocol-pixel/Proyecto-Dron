# -*- coding: utf-8 -*-
"""Standoff M3 x 20 del Dron-Agro, como solido de revolucion.

Se modela por REVOLUCION y no por extrusion porque es una pieza de torno:
el arbol de operaciones queda describiendo el proceso de fabricacion real.

Origen: centro de la cara inferior. El eje Z es el eje de giro.

Motivo de rehacerla: el standoff del modelo de Blender no tenia un agujero
pasante, sino un vaciado helicoidal-conico. Medido: 61.6 mm3 de material
quedaban obstruyendo el paso de un M3, o sea que la pieza no se podia armar.
"""
import FreeCAD as App
import Part, Sketcher, math, os

from pathlib import Path
CARPETA = str(Path(__file__).resolve().parent)
# los .FCStd viven en la subcarpeta planos/: son los que se abren
# para exportar el PDF. Los .step y .stl se quedan fuera.
PLANOS = os.path.join(CARPETA, "planos")

# ---------------- parametros ----------------
D_EXT   = 5.5      # diametro exterior
D_INT   = 3.2      # agujero pasante, M3 con holgura
LARGO   = 20.0     # longitud entre caras

R_EXT = D_EXT/2.0
R_INT = D_INT/2.0

doc = App.newDocument("Standoff_Dron_Agro")
body = doc.addObject("PartDesign::Body", "Standoff")
doc.recompute()

planoXZ = None
for o in body.Origin.OriginFeatures:
    if o.Role == "XZ_Plane":
        planoXZ = o
print("### plano de trabajo:", planoXZ.Name)

V = App.Vector
C = Sketcher.Constraint

# ---------------- perfil a revolucionar ----------------
# Rectangulo entre el radio interior y el exterior. Al girarlo 360 grados
# alrededor del eje Z sale el tubo. En el croquis, el eje horizontal es el
# radio y el vertical es la longitud de la pieza.
sk = doc.addObject("Sketcher::SketchObject", "Perfil")
body.addObject(sk)
sk.AttachmentSupport = [(planoXZ, "")]
sk.MapMode = "FlatFace"

p1 = V(R_INT, 0, 0)
p2 = V(R_EXT, 0, 0)
p3 = V(R_EXT, LARGO, 0)
p4 = V(R_INT, LARGO, 0)
sk.addGeometry(Part.LineSegment(p1, p2), False)   # 0 cara inferior
sk.addGeometry(Part.LineSegment(p2, p3), False)   # 1 pared exterior
sk.addGeometry(Part.LineSegment(p3, p4), False)   # 2 cara superior
sk.addGeometry(Part.LineSegment(p4, p1), False)   # 3 pared interior

sk.addConstraint(C("Coincident", 0, 2, 1, 1))
sk.addConstraint(C("Coincident", 1, 2, 2, 1))
sk.addConstraint(C("Coincident", 2, 2, 3, 1))
sk.addConstraint(C("Coincident", 3, 2, 0, 1))
sk.addConstraint(C("Horizontal", 0))
sk.addConstraint(C("Vertical", 1))
sk.addConstraint(C("Horizontal", 2))
sk.addConstraint(C("Vertical", 3))
sk.addConstraint(C("DistanceX", 0, 1, R_INT))     # radio interior
sk.addConstraint(C("DistanceX", 0, 2, R_EXT))     # radio exterior
sk.addConstraint(C("DistanceY", 0, 1, 0.0))       # apoyada en el origen
sk.addConstraint(C("DistanceY", 1, 1, 1, 2, LARGO))
doc.recompute()
print("### perfil: solve=%d  restricciones=%d  aristas=%d"
      % (sk.solve(), sk.ConstraintCount, len(sk.Shape.Edges)))

# ---------------- revolucion ----------------
rev = doc.addObject("PartDesign::Revolution", "Revolucion")
body.addObject(rev)          # encadenar al cuerpo, si no se queda sin base
rev.Profile = sk
rev.ReferenceAxis = (sk, ["V_Axis"])
rev.Angle = 360.0
doc.recompute()
print("### revolucion:", rev.State)

# ---------------- chaflanes ----------------
# 0.3 x 45 grados en las cuatro aristas circulares: las dos exteriores
# evitan la rebaba del torno, y las dos bocas del agujero dejan entrar el
# perno sin forzar. Las aristas se localizan por geometria, no por indice,
# para que sigan siendo las correctas si cambian los diametros.
CHAFLAN = 0.3
aristas = []
for i, e in enumerate(body.Shape.Edges):
    c = e.Curve
    if isinstance(c, Part.Circle) and abs(c.Radius - R_EXT) < 1e-6 or \
       isinstance(c, Part.Circle) and abs(c.Radius - R_INT) < 1e-6:
        aristas.append("Edge%d" % (i+1))
print("### aristas a chaflanar: %s" % aristas)

cha = doc.addObject("PartDesign::Chamfer", "Chaflanes")
body.addObject(cha)
cha.Base = (rev, aristas)
cha.Size = CHAFLAN
doc.recompute()
print("### chaflanes:", cha.State)

# ---------------- verificacion ----------------
forma = body.Shape
bb = forma.BoundBox
# el teorico del tubo menos los cuatro chaflanes (cada uno es un anillo de
# seccion triangular: 1/2 * c^2 * 2*pi*R_medio)
def anillo(radio, hacia_fuera):
    rm = radio - CHAFLAN/2 if hacia_fuera else radio + CHAFLAN/2
    return 0.5*CHAFLAN*CHAFLAN*2*math.pi*rm
teorico = (math.pi*(R_EXT**2 - R_INT**2)*LARGO
           - 2*anillo(R_EXT, True) - 2*anillo(R_INT, False))
print("### caja: %.3f x %.3f x %.3f mm" % (bb.XLength, bb.YLength, bb.ZLength))
print("### volumen: %.2f mm3   (teorico %.2f, error %.3f%%)"
      % (forma.Volume, teorico, abs(forma.Volume-teorico)/teorico*100))
print("### solido valido: %s | solidos: %d | caras: %d"
      % (forma.isValid(), len(forma.Solids), len(forma.Faces)))

# comprobar que un M3 pasa de verdad
barra = Part.makeCylinder(1.5, LARGO+10, V(0, 0, -5))
choque = forma.common(barra)
print("### material en el camino de un M3: %.3f mm3  -> %s"
      % (choque.Volume, "pasa limpio" if choque.Volume < 0.01 else "NO PASA"))

doc.saveAs(os.path.join(PLANOS, "Standoff_Dron_Agro.FCStd"))
import Import, Mesh
Import.export([body], os.path.join(CARPETA, "Standoff_Dron_Agro.step"))
Mesh.export([body], os.path.join(CARPETA, "Standoff_imprimir_x4.stl"))
print("### guardado .FCStd, .step y .stl corregido")
