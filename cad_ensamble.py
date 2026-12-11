# -*- coding: utf-8 -*-
"""Ensamble del dron a partir de las seis piezas parametricas.

Genera planos/Ensamble_Dron_Agro.FCStd con DOS juegos de la misma
tornilleria de piezas:

  M_*  el dron montado, en su posicion real
  X_*  el mismo dron explosionado, cada pieza corrida por su eje de montaje

Los dos juegos conviven en el mismo documento porque TechDraw proyecta lo
que le pongas en Source: la vista de conjunto mira los M_* y la
explosionada mira los X_*. Asi no hay dos ficheros que mantener en paralelo.

De donde salen las posiciones (medido sobre las piezas, no supuesto):

  - El brazo arranca a R_INTERIOR del centro y su croquis empieza en X=0,
    asi que su traslacion es justo ese radio. Todas las medidas salen de
    parametros.py; antes estaban repetidas aqui y habia que deducir el
    desfase a mano.
  - Las tres placas y el standoff tienen el origen en su cara inferior.
  - La pata tiene la BRIDA ARRIBA (Z=41..45) y el pie en Z=0, o sea ya
    esta modelada tal como se usa: no hay que voltearla, solo bajarla 47
    para que la brida quede pegada bajo el brazo (Z=-6..-2) y el pie
    apoye en Z=-47. La primera version la giro 180 grados por suponer lo
    contrario y monto las cuatro patas del reves; se vio en el render de
    la explosionada, donde salian con la brida abajo.

El sandwich queda: placa inferior -4..-2, brazo -2..+2, placa superior
+2..+4, standoff +4..+24, placa techo +24..+26. El pie de la pata baja
hasta Z=-47, que es el punto mas bajo del dron.
"""
import FreeCAD as App
import os, math

from pathlib import Path
CARPETA = str(Path(__file__).resolve().parent)
PLANOS = os.path.join(CARPETA, "planos")
SALIDA = os.path.join(PLANOS, "Ensamble_Dron_Agro.FCStd")

import sys
sys.path.insert(0, CARPETA)
from parametros import R_INTERIOR, R_MOTOR, R_PATA, STACK, comprobar
comprobar()

ANG_BRAZOS = (45.0, 135.0, 225.0, 315.0)
DESFASE_BRAZO = R_INTERIOR   # el croquis del brazo empieza en su extremo interior

# Cuanto se corre cada pieza al explosionar, y en que direccion.
# Las del stack se corren en Z porque su tornillo es vertical; el brazo
# sale radialmente porque es como se saca del sandwich; la pata acompana
# a su brazo y ademas baja, que es como se desmonta.
EXP_TECHO = 58.0
EXP_STANDOFF = 32.0
EXP_SUPERIOR = 15.0
EXP_INFERIOR = -20.0
EXP_BRAZO_R = 50.0
EXP_PATA_R = 50.0
EXP_PATA_Z = -42.0


def shape_de(fichero, cuerpo):
    """Saca el solido de una pieza ya modelada y cierra su documento.

    Se copia la shape en vez de enlazar el fichero: un enlace obligaria a
    tener los seis .FCStd al lado del ensamble para poder abrirlo, y el
    ensamble se regenera con este script cuando una pieza cambia.
    """
    doc = App.openDocument(os.path.join(PLANOS, fichero + ".FCStd"))
    doc.recompute()
    sh = doc.getObject(cuerpo).Shape.copy()
    App.closeDocument(doc.Name)
    return sh


def giro_z(grados):
    return App.Placement(App.Vector(0, 0, 0),
                         App.Rotation(App.Vector(0, 0, 1), grados))


def radial(grados, distancia, dz=0.0):
    r = math.radians(grados)
    return App.Vector(distancia*math.cos(r), distancia*math.sin(r), dz)


SH = {
    "brazo":    shape_de("Brazo_Dron_Agro", "Brazo"),
    "standoff": shape_de("Standoff_Dron_Agro", "Standoff"),
    "p_inf":    shape_de("Placa_Inferior", "Placa_Inferior"),
    "p_sup":    shape_de("Placa_Superior", "Placa_Superior"),
    "p_tec":    shape_de("Placa_Techo", "Placa_Techo"),
    "pata":     shape_de("Pata_Dron_Agro", "Pata"),
}
for k in sorted(SH):
    print("### shape %-9s vol=%9.1f mm3" % (k, SH[k].Volume))

# --------------------------------------------------------------------------
# posiciones: (clave, nombre, placement montado, desplazamiento al explotar)
# --------------------------------------------------------------------------
PIEZAS = []

PIEZAS.append(("p_inf", "Placa_Inferior",
               App.Placement(App.Vector(0, 0, -4.0), App.Rotation()),
               App.Vector(0, 0, EXP_INFERIOR)))
PIEZAS.append(("p_sup", "Placa_Superior",
               App.Placement(App.Vector(0, 0, 2.0), App.Rotation()),
               App.Vector(0, 0, EXP_SUPERIOR)))
PIEZAS.append(("p_tec", "Placa_Techo",
               App.Placement(App.Vector(0, 0, 24.0), App.Rotation()),
               App.Vector(0, 0, EXP_TECHO)))

h = STACK/2.0
for n, (sx, sy) in enumerate([(-h, -h), (h, -h), (h, h), (-h, h)], 1):
    PIEZAS.append(("standoff", "Standoff_%d" % n,
                   App.Placement(App.Vector(sx, sy, 4.0), App.Rotation()),
                   App.Vector(0, 0, EXP_STANDOFF)))

for n, ang in enumerate(ANG_BRAZOS, 1):
    # el brazo solo se gira y se corre: su origen local ya esta a ras de la
    # cara inferior, hay que bajarlo 2 mm para centrarlo en el sandwich.
    # El extremo interior arranca a R_INTERIOR para que los cuatro no se
    # pisen en el centro: con menos de ANCHO/2 comparten material.
    PIEZAS.append(("brazo", "Brazo_%d" % n,
                   giro_z(ang) * App.Placement(
                       App.Vector(DESFASE_BRAZO, 0, -2.0), App.Rotation()),
                   radial(ang, EXP_BRAZO_R)))
    # la pata cuelga del mismo brazo, centrada en los dos agujeros
    # interiores del motor. Baja 47 = 45 de alto + los 2 que hay del plano
    # medio a la cara inferior del brazo
    PIEZAS.append(("pata", "Pata_%d" % n,
                   giro_z(ang) * App.Placement(
                       App.Vector(R_PATA, 0, -47.0), App.Rotation()),
                   radial(ang, EXP_PATA_R, EXP_PATA_Z)))

# --------------------------------------------------------------------------
doc = App.newDocument("Ensamble_Dron_Agro")
grupo_m = doc.addObject("App::DocumentObjectGroup", "Montado")
grupo_x = doc.addObject("App::DocumentObjectGroup", "Explosionado")

montado, explotado = [], []
for clave, nombre, pl, desp in PIEZAS:
    m = doc.addObject("Part::Feature", "M_" + nombre)
    m.Shape = SH[clave]
    m.Placement = pl
    grupo_m.addObject(m)
    montado.append(m)

    x = doc.addObject("Part::Feature", "X_" + nombre)
    x.Shape = SH[clave]
    x.Placement = App.Placement(desp, App.Rotation()) * pl
    grupo_x.addObject(x)
    explotado.append(x)
doc.recompute()
print("### %d piezas colocadas (%d montadas + %d explosionadas)"
      % (len(PIEZAS), len(montado), len(explotado)))

# --------------------------------------------------------------------------
# comprobaciones: lo mismo que se hizo con los STL, pero antes de fabricar
# --------------------------------------------------------------------------
caja = App.BoundBox()
for m in montado:
    caja.add(m.Shape.BoundBox)
print("### envolvente montado  X %.1f..%.1f  Y %.1f..%.1f  Z %.1f..%.1f"
      % (caja.XMin, caja.XMax, caja.YMin, caja.YMax, caja.ZMin, caja.ZMax))
print("### punto mas bajo Z=%.1f (esperado -47: las patas, no la camara)"
      % caja.ZMin)

# Interferencias: dos piezas no pueden compartir volumen. Se filtra antes
# por caja envolvente porque el booleano de 15 piezas es lento y la mayoria
# de los 105 pares ni se rozan.
choques = 0
for i in range(len(montado)):
    for j in range(i+1, len(montado)):
        a, b = montado[i], montado[j]
        ca, cb = a.Shape.BoundBox, b.Shape.BoundBox
        if not ca.intersect(cb):
            continue
        v = a.Shape.common(b.Shape).Volume
        if v > 0.01:
            print("###   INTERFERENCIA %s / %s : %.2f mm3"
                  % (a.Name, b.Name, v))
            choques += 1
print("### interferencias: %d" % choques)

# Contacto real donde tiene que haberlo: la BRIDA de la pata contra la cara
# inferior del brazo. No basta con comparar alturas: la primera version
# comparaba pata.ZMax con brazo.ZMin y daba "apoyan" con la pata del reves,
# porque lo que tocaba el brazo era el pie. Hay que mirar tambien el ANCHO
# de lo que toca: la brida mide 25 mm en su lado largo, el cuerpo solo 8.
import Part
pata = doc.getObject("M_Pata_1").Shape
brazo = doc.getObject("M_Brazo_1").Shape.BoundBox
rodaja = pata.common(Part.makeBox(400, 400, 1.0,
                                  App.Vector(-200, -200, pata.BoundBox.ZMax - 1.0)))
lado = max(rodaja.BoundBox.XLength, rodaja.BoundBox.YLength)
print("### lo que toca el brazo mide %.1f mm de ancho -> %s"
      % (lado, "es la brida, correcto" if lado > 15 else "<-- ES EL PIE, PATA AL REVES"))
print("### cara alta de la pata Z=%.2f / cara baja del brazo Z=%.2f  %s"
      % (pata.BoundBox.ZMax, brazo.ZMin,
         "apoyan" if abs(pata.BoundBox.ZMax - brazo.ZMin) < 0.01 else "<-- NO APOYAN"))

doc.saveAs(SALIDA)
print("### guardado %s" % SALIDA)
