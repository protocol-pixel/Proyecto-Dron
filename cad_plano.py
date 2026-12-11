# -*- coding: utf-8 -*-
"""Plano acotado del brazo en TechDraw. Idempotente: rehace pagina y cotas.

Lo que costo averiguar, por si hay que repetirlo con otra pieza:
  1. References3D solas devuelven 0. La cota necesita References2D, sobre
     la geometria proyectada de una vista concreta.
  2. Una cota entre dos aristas CIRCULARES mide entre bordes, no entre
     centros: los 115 salian 111 (restaba el radio 4 del agujero del eje) y
     los 16 del patron de motor salian 12.8 (restaba los dos radios de 1.6).
     Hay que acotar entre VERTICES de centro, que la vista ya expone.
  3. La API mezcla escalas: getVisibleEdges() devuelve la geometria
     ESCALADA por Scale, y getVisibleVertexes() la devuelve SIN escalar.
     Ambas van referidas al centroide de la pieza, no a su origen.
"""
import FreeCAD as App
import Part, os, shutil

from pathlib import Path
RUTA = str(Path(__file__).resolve().parent)
# los .FCStd viven en la subcarpeta planos/: son los que se abren
# para exportar el PDF. Los .step y .stl se quedan fuera.
PLANOS = os.path.join(RUTA, "planos")
PLANTILLA = os.path.join(RUTA, "plantillas", "A3_ISO5457_es.svg")
import sys
sys.path.insert(0, RUTA)
from cad_comun import NOTAS_ALUMINIO, NOTAS_IMPRESION, notas_de, poner_notas, poner_isometrico, escribir_rotulo
# Las medidas del brazo no se escriben aqui: vienen del mismo modulo que usa
# cad_brazo.py, para que el plano no pueda quedarse acotando una pieza que ya
# cambio. Al recortar el brazo de 130 a 115 mm no hubo que tocar un solo
# numero de este fichero.
from parametros import (LARGO, ANCHO, ESPESOR, PAD_D, PAD_X, D_TORNILLO,
                        D_EJE, MOTOR_PASO, X_STACK, X_SAND_1, X_SAND_2)

CX = LARGO/2.0   # centroide de la pieza en X

CZ = 2.0      # centroide en Z (espesor 4)

doc = App.openDocument(os.path.join(PLANOS, "Brazo_Dron_Agro.FCStd"))
body = doc.getObject("Brazo")

# Se capturan los NOMBRES antes de borrar: al eliminar una pagina se
# eliminan en cascada sus vistas, y consultar .TypeId de un objeto ya
# borrado lanza excepcion.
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

planta = doc.addObject("TechDraw::DrawViewPart", "Vista_Planta")
pag.addView(planta)
planta.Source = [body]
planta.Direction = App.Vector(0, 0, 1)
planta.XDirection = App.Vector(1, 0, 0)
planta.Scale = 2.0
planta.X, planta.Y = 200, 190

canto = doc.addObject("TechDraw::DrawViewPart", "Vista_Canto")
pag.addView(canto)
canto.Source = [body]
canto.Direction = App.Vector(0, -1, 0)
canto.XDirection = App.Vector(1, 0, 0)
canto.Scale = 2.0
canto.X, canto.Y = 200, 118
doc.recompute()
print("### planta: %d aristas, %d vertices | canto: %d aristas, %d vertices" %
      (len(planta.getVisibleEdges()), len(planta.getVisibleVertexes()),
       len(canto.getVisibleEdges()), len(canto.getVisibleVertexes())))

def vertice(vista, x, y, cx=CX, tol=0.04):
    """Indice del vertice de la vista en la posicion (x,y) de la PIEZA.
    Los vertices NO vienen escalados, pero si referidos al centroide."""
    for i, p in enumerate(vista.getVisibleVertexes()):
        q = getattr(p, "Point", p)
        if abs(q.x - (x - cx)) < tol and abs(q.y - y) < tol:
            return "Vertex%d" % i
    print("###   aviso: sin vertice en (%s, %s)" % (x, y))
    return None

def circulo(vista, d, x, y=0.0, tol=0.05):
    """Busca una arista circular por diametro y centro, en coordenadas de
    la PIEZA. Se prueban ambas escalas porque TechDraw no devuelve la
    geometria de la vista de forma consistente entre recomputados."""
    for sc in (1.0, float(vista.Scale)):
        for i, e in enumerate(vista.getVisibleEdges()):
            c = e.Curve
            if isinstance(c, Part.Circle) and abs(2*c.Radius/sc - d) < tol \
               and abs(c.Center.x/sc - (x - CX)) < tol \
               and abs(c.Center.y/sc - y) < tol:
                return "Edge%d" % i
    print("###   aviso: sin circulo D=%s en x=%s" % (d, x))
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

V_FIN  = vertice(planta, 0.0, ANCHO/2)
V_STK  = vertice(planta, X_STACK, 0.0)
V_S26  = vertice(planta, X_SAND_1, 0.0)
V_S36  = vertice(planta, X_SAND_2, 0.0)
V_EJE  = vertice(planta, PAD_X, 0.0)
V_MIS  = vertice(planta, PAD_X - MOTOR_PASO/2, MOTOR_PASO/2)
V_MDS  = vertice(planta, PAD_X + MOTOR_PASO/2, MOTOR_PASO/2)
V_MII  = vertice(planta, PAD_X - MOTOR_PASO/2, -MOTOR_PASO/2)

# El extremo exterior del pad no es un vertice de la pieza (es el punto mas
# lejano de un arco), asi que se crea una marca ahi para poder dar el largo
# total como cota auxiliar.
planta.makeCosmeticVertex3d(App.Vector(LARGO, 0.0, 0.0))
doc.recompute()
V_EXT = vertice(planta, LARGO, 0.0)

# dim.X y dim.Y van en milimetros de PAPEL desde el centro de la vista, no
# de la pieza. El brazo a escala 2 ocupa 260 x 60 mm en el papel: +/-130 en
# X y +/-30 en Y. Una etiqueta dentro de ese rectangulo se dibuja ENCIMA de
# la pieza, que es lo que pasaba con la cota del O3.2.
MX = LARGO * planta.Scale / 2.0      # medio largo dibujado
MY = PAD_D * planta.Scale / 2.0       # medio ancho dibujado (el pad)

COTAS = [
    # Arriba, en escalera y de menor a mayor: la cota corta va pegada a la
    # pieza y la larga afuera, para que las lineas de extension no se crucen.
    ("Pos_stack",     "DistanceX", planta, [V_FIN, V_STK],              X_STACK,    -70,  50),
    ("Largo_a_motor", "DistanceX", planta, [V_FIN, V_EJE],                PAD_X,        0,  68),
    ("Largo_total",   "DistanceX", planta, [V_FIN, V_EXT],                LARGO,        0,  86),
    # Abajo, entre la planta y el canto. El (130) estaba aqui y sus lineas
    # de extension atravesaban la vista de canto.
    ("Pos_sand_26",   "DistanceX", planta, [V_FIN, V_S26],             X_SAND_1,      -50, -32),
    ("Pos_sand_36",   "DistanceX", planta, [V_FIN, V_S36],             X_SAND_2,      -20, -48),
    # A los lados
    ("Ancho",         "Distance",  planta, [recta(planta, ANCHO)],        ANCHO,  -(MX+24),   0),
    ("Tornillo_D32",  "Diameter",  planta, [circulo(planta, D_TORNILLO, X_STACK)], D_TORNILLO,      -95,  28),
    ("Motor_paso_X",  "DistanceX", planta, [V_MIS, V_MDS],           MOTOR_PASO,      110,  50),
    ("Motor_paso_Y",  "DistanceY", planta, [V_MIS, V_MII],           MOTOR_PASO,      112, -46),
    ("Pad_D30",       "Diameter",  planta, [circulo(planta, PAD_D, PAD_X)],    PAD_D,    MX+30,  MY+22),
    ("Eje_D8",        "Diameter",  planta, [circulo(planta, D_EJE, PAD_X)],    D_EJE,    MX+30, -(MY+22)),
    ("Espesor",       "Distance",  canto,  [recta(canto, ESPESOR)],     ESPESOR,  -(MX+24),   0),
]

ok, mal = 0, []
for nombre, tipo, vista, refs, esperado, dx, dy in COTAS:
    if any(r is None for r in refs):
        mal.append((nombre, None, esperado)); continue
    d = doc.addObject("TechDraw::DrawViewDimension", nombre)
    pag.addView(d)
    d.Type = tipo
    d.References2D = [(vista, tuple(refs))] if len(refs) > 1 else [(vista, refs[0])]
    d.X, d.Y = dx, dy
    doc.recompute()
    try:
        v = d.getRawValue()
    except Exception:
        v = float("nan")
    bien = abs(v - esperado) < 0.02
    ok += bien
    if not bien:
        mal.append((nombre, v, esperado))
    print("### %-15s %-10s medido=%9.3f esperado=%9.3f %s" %
          (nombre, tipo, v, esperado, "ok" if bien else "<-- NO"))
print("### %d de %d cotas correctas" % (ok, len(COTAS)))

# El plano decia "O3.2" una sola vez: quien lo lee tiene que contar los
# agujeros en el dibujo. Se antepone la cantidad, que es la convencion.
# Y el largo total va entre parentesis por ser cota auxiliar: la que manda
# para mecanizar es el 115 al centro del motor.
FORMATOS = {
    "Tornillo_D32": "7× ⌀%.2w",
    "Largo_total":  "(%.2w)",
}
for n, f in FORMATOS.items():
    o = doc.getObject(n)
    if o:
        o.FormatSpec = f
        print("### formato de %s: %s" % (n, ascii(f)))
doc.recompute()
for n, v, e in mal:
    print("###   pendiente: %-15s medido=%s esperado=%s" % (n, v, e))

escribir_rotulo(tpl, [
    ("title", "BRAZO"),
    ("part_material", "Aluminio 6061-T6"),
    ("scale", "2:1"),
    ("drawing_number", "DA-01"),
])
poner_notas(doc, pag, notas_de(
    NOTAS_ALUMINIO, 4,
    ["Mecanizado en fresadora CNC a partir de plancha de 4 mm."]))
doc.recompute()
poner_isometrico(doc, pag, body)


doc.recompute()
doc.save()
print("### guardado")
