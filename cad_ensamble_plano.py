# -*- coding: utf-8 -*-
"""DA-07: plano de conjunto del dron, con vista explosionada.

Un plano de conjunto no acota: para eso estan DA-01 a DA-06. Lo que aporta
es COMO van las piezas unas con otras, y en que orden se montan. Por eso
lleva:

  - la vista explosionada como vista principal, cada pieza corrida por el
    eje del tornillo que la sujeta
  - el conjunto montado en pequeno, como referencia de a que se llega
  - globos numerados y lista de piezas, para poder pedir material
  - las notas de montaje: pares de apriete, orden, tornilleria

Los globos NO se colocan a ojo. Para cada pieza se busca el punto de su
silueta que queda mas al borde en la proyeccion (izquierda o derecha) y se
ancla ahi la flecha: asi la punta nunca cae sobre una pieza tapada por otra.
"""
import FreeCAD as App
import Part
import json, os, sys

from pathlib import Path
CARPETA = str(Path(__file__).resolve().parent)
PLANOS = os.path.join(CARPETA, "planos")
PLANTILLA = os.path.join(CARPETA, "plantillas", "A3_ISO5457_es.svg")

sys.path.insert(0, CARPETA)
from cad_comun import (escribir_rotulo, poner_notas, notas_de,
                       _ejes_vista, _proyecta, _extremos, _val,
                       punto_en_pieza)

ISO_DIR = (0.5773503, 0.5773503, 0.5773503)
ISO_X = (-0.7071068, 0.7071068, 0.0)

ESC_EXP = 0.6      # la explosionada mide 350 mm de envergadura: a 0.6 son 210
ESC_CONJ = 0.35    # el conjunto va de apoyo, no hace falta que sea grande

doc = App.openDocument(os.path.join(PLANOS, "Ensamble_Dron_Agro.FCStd"))
doc.recompute()

for n in [o.Name for o in doc.Objects if o.TypeId.startswith("TechDraw::")]:
    try:
        doc.removeObject(n)
    except Exception:
        pass
doc.recompute()

montado = [o for o in doc.Objects if o.Name.startswith("M_")]
explotado = [o for o in doc.Objects if o.Name.startswith("X_")]
print("### %d piezas montadas, %d explosionadas" % (len(montado), len(explotado)))

pag = doc.addObject("TechDraw::DrawPage", "Plano")
tpl = doc.addObject("TechDraw::DrawSVGTemplate", "Plantilla")
tpl.Template = PLANTILLA
pag.Template = tpl


def vista_iso(nombre, fuentes, escala, x, y):
    v = doc.addObject("TechDraw::DrawViewPart", nombre)
    pag.addView(v)
    v.Source = fuentes
    v.Direction = App.Vector(*ISO_DIR)
    v.XDirection = App.Vector(*ISO_X)
    v.Scale = escala
    v.ScaleType = "Custom"
    v.HardHidden = False
    v.X, v.Y = x, y
    return v


exp = vista_iso("Vista_Explosionada", explotado, ESC_EXP, 148, 168)
ANCHO_EXP = 350.0   # envergadura de la explosionada en mm de pieza
conj = vista_iso("Vista_Conjunto", montado, ESC_CONJ, 338, 232)
doc.recompute()
for v in (exp, conj):
    e = _extremos(v)
    print("### %-20s %6.2f:1  %5.1f x %5.1f mm de papel"
          % (v.Name, _val(v.Scale), (e[1]-e[0])*_val(v.Scale),
             (e[3]-e[2])*_val(v.Scale)))


def tapado(punto, obj, todos, direccion):
    """Hay otra pieza entre este punto y el observador?

    Se lanza un rayo desde el punto hacia la camara y se corta contra las
    demas piezas. Sin esto la flecha del standoff moria sobre la placa que
    lo tapa, y el globo parecia senalar la pieza equivocada.
    """
    p = App.Vector(punto.x, punto.y, punto.z)
    rayo = Part.makeLine(p + direccion*0.05, p + direccion*400.0)
    caja = rayo.BoundBox
    for o in todos:
        if o is obj:
            continue
        if not caja.intersect(o.Shape.BoundBox):
            continue
        try:
            if rayo.common(o.Shape).Length > 0.05:
                return True
        except Exception:
            pass
    return False


def ancla_visible(vista, candidatos, todos, lado):
    """Donde morir la flecha del globo: el punto mas al borde de la
    proyeccion que ademas NO este tapado por otra pieza.

    Se busca sobre la malla y no sobre la caja envolvente, que daria una
    esquina que puede estar en el aire. Se prueban varias instancias de la
    misma pieza (los cuatro brazos, las cuatro patas) porque en un
    explosionado unas quedan tapadas y otras no.
    """
    ejes = _ejes_vista(vista)
    d = App.Vector(*ISO_DIR)
    d.normalize()
    puntos = []
    for obj in candidatos:
        for pt in obj.Shape.tessellate(0.8)[0]:
            u, w = _proyecta(ejes, pt.x, pt.y, pt.z)
            puntos.append((u if lado > 0 else -u, pt, obj))
    puntos.sort(key=lambda t: -t[0])
    for _, pt, obj in puntos[:150]:
        if not tapado(pt, obj, todos, d):
            return pt, obj, True
    return puntos[0][1], puntos[0][2], False


# (numero, prefijo de las instancias, denominacion, cantidad, plano, lado)
LISTA = [
    (1, "X_Placa_Inferior", "PLACA INFERIOR",      1, "DA-03", -1),
    (2, "X_Placa_Superior", "PLACA SUPERIOR",      1, "DA-04", -1),
    (3, "X_Placa_Techo",    "PLACA TECHO",         1, "DA-05", -1),
    (4, "X_Brazo",          "BRAZO",               4, "DA-01", +1),
    (5, "X_Standoff",       "STANDOFF M3 x 20",    4, "DA-02", +1),
    (6, "X_Pata",           "PATA DE ATERRIZAJE",  4, "DA-06", +1),
]

ANCLAS = []
for num, prefijo, denom, cant, plano, lado in LISTA:
    candidatos = [o for o in explotado if o.Name.startswith(prefijo)]
    p, obj, visto = ancla_visible(exp, candidatos, explotado, lado)
    ox, oy = punto_en_pieza(exp, p.x, p.y, p.z)   # mm de PIEZA
    b = doc.addObject("TechDraw::DrawViewBalloon", "Globo_%d" % num)
    pag.addView(b)
    b.SourceView = exp
    b.Text = str(num)
    b.OriginX, b.OriginY = ox, oy
    # Todos los globos a la misma distancia del eje, no a 20 mm de su
    # ancla: asi quedan en dos columnas limpias fuera del dibujo. La
    # distancia va en mm de pieza, igual que el ancla.
    b.X, b.Y = lado*(ANCHO_EXP/2.0 + 12.0/_val(exp.Scale)), oy
    for prop, valor in (("BubbleShape", "Circular"),
                        ("EndType", "Filled Arrow"),
                        ("ShapeScale", 1.6)):
        try:
            setattr(b, prop, valor)
        except Exception:
            pass
    esc = _val(exp.Scale)
    ANCLAS.append({"n": num, "pieza": obj.Name, "denom": denom,
                   "p": [p.x, p.y, p.z]})
    print("###   globo %d %-20s -> %-16s ancla papel (%+6.1f,%+6.1f) %s"
          % (num, denom, obj.Name, ox*esc, oy*esc,
             "visible" if visto else "<-- TAPADA, no encontre punto libre"))
doc.recompute()

# Los puntos 3D donde muere cada flecha se guardan para poder comprobarlos
# fuera de FreeCAD: TechDraw no exporta los globos al DXF, asi que la unica
# forma de verificar que senalan la pieza correcta es dibujarlos sobre el
# render. Lo hace comprobar_globos.py.
with open(os.path.join(CARPETA, "isometricos", "mallas", "anclas.json"), "w") as fh:
    json.dump(ANCLAS, fh)
print("### anclas guardadas para comprobacion")


def columna(nombre, lineas, x, y, ancho, tam=3.0):
    """Una columna de la lista de piezas.

    La tabla se hace con varias anotaciones en vez de una sola alineada con
    espacios porque el SVG colapsa los espacios repetidos: una tabla
    alineada a base de blancos sale toda pegada al margen izquierdo.
    Cada columna es su propio bloque, y como todas tienen el mismo numero
    de lineas y el mismo interlineado, las filas quedan alineadas.

    Ojo con la X: el texto empieza en X - ancho/2, no en X. La primera
    version puso las tres columnas a 34 y 26 mm de distancia contando desde
    X y las cantidades cayeron encima de las denominaciones.
    """
    a = doc.addObject("TechDraw::DrawViewAnnotation", nombre)
    pag.addView(a)
    a.Text = lineas
    a.TextSize = tam
    a.LineSpace = 90
    a.MaxWidth = ancho
    a.X, a.Y = x, y
    return a


Y_LISTA = 122.0
# columna: (nombre, lineas, donde EMPIEZA el texto, ancho de la caja)
COLS = [
    ("Lista_Denominacion",
     ["POS.  DENOMINACION"] + ["%d  %s" % (n, d) for n, _, d, _, _, _ in LISTA],
     262.0, 52.0),
    ("Lista_Cantidad",
     ["CANT."] + [str(c) for _, _, _, c, _, _ in LISTA], 316.0, 20.0),
    ("Lista_Plano",
     ["PLANO"] + [p for _, _, _, _, p, _ in LISTA], 340.0, 22.0),
]
for nom, lineas, inicio, ancho in COLS:
    columna(nom, lineas, inicio + ancho/2.0, Y_LISTA, ancho)
doc.recompute()

escribir_rotulo(tpl, [
    ("title", "CONJUNTO DRON AGRICOLA"),
    ("part_material", "Ver lista de piezas"),
    ("scale", "0.6:1"),
    ("drawing_number", "DA-07"),
    ("document_type", "Plano de conjunto"),
])

# Las notas se arman a mano y no con notas_de(): ese ayudante remata el
# bloque con "CANTIDAD: n piezas por dron", que tiene sentido en el plano de
# UNA pieza pero no en el de conjunto, donde las cantidades ya salen en la
# lista. Una nota por linea, que el SVG colapsa los espacios de sangria.
poner_notas(doc, pag, [
    "NOTAS DE MONTAJE:",
    "1. Cotas y materiales de cada pieza en DA-01 a DA-06.",
    "2. Orden: placa inferior, brazos, placa superior, standoffs, techo.",
    "3. Tornilleria M3 pasante con tuerca autoblocante, no roscada.",
    "4. Los brazos llevan M3x14: el M3x12 no alcanza con la brida.",
    "5. Apriete a mano mas 1/4 de vuelta: la placa de 2 mm cede.",
    "6. Las patas reusan los dos tornillos interiores del motor.",
    "7. Punto mas bajo del dron: el pie de las patas, Z=-47.",
], x=96.0, y=42.0)
doc.recompute()
doc.save()
print("### guardado DA-07")
