# -*- coding: utf-8 -*-
"""Saca la malla de cada pieza para poder renderizarla fuera de FreeCAD.

Por que en dos pasos y no de una: "Vista -> Guardar imagen" necesita la
interfaz grafica de FreeCAD, y todo este proyecto se genera con
freecadcmd, que no abre ventana ni vista 3D. Asi que aqui se saca la
geometria teselada y el render lo hace render_blender.py, que arranca
Blender en headless.

La tolerancia de teselado es fina (0.05 mm) para que los agujeros salgan
redondos y no poligonales: a 1800 px de ancho un Ø3.2 ocupa unos 40 px y
las facetas se notarian.
"""
import FreeCAD as App
import json, os

from pathlib import Path
CARPETA = str(Path(__file__).resolve().parent)
PLANOS = os.path.join(CARPETA, "planos")
SALIDA = os.path.join(CARPETA, "isometricos", "mallas")
TOL = 0.05

if not os.path.isdir(SALIDA):
    os.makedirs(SALIDA)

# (fichero, nombre del cuerpo o prefijo, nombre de salida)
PIEZAS = [
    ("Placa_Techo",        "Placa_Techo",  "_calienta"),   # freecadcmd se come
                                                           # la salida del primer
                                                           # documento del bucle
    ("Brazo_Dron_Agro",    "Brazo",        "DA-01_Brazo"),
    ("Standoff_Dron_Agro", "Standoff",     "DA-02_Standoff"),
    ("Placa_Inferior",     "Placa_Inferior", "DA-03_Placa_Inferior"),
    ("Placa_Superior",     "Placa_Superior", "DA-04_Placa_Superior"),
    ("Placa_Techo",        "Placa_Techo",  "DA-05_Placa_Techo"),
    ("Pata_Dron_Agro",     "Pata",         "DA-06_Pata"),
]

# En el conjunto conviene distinguir las piezas por color: son 15 y con
# todas del mismo gris no se entiende donde acaba una y empieza otra.
FAMILIA = {"Placa": 0, "Brazo": 1, "Standoff": 2, "Pata": 3}


def familia_de(nombre):
    for k, v in FAMILIA.items():
        if k in nombre:
            return v
    return 0


def volcar(ruta, piezas):
    """piezas: lista de (shape, familia). Se acumulan en una sola malla
    con una etiqueta por triangulo para poder colorear."""
    verts, tris, etiq = [], [], []
    for sh, fam in piezas:
        base = len(verts)
        pts, facetas = sh.tessellate(TOL)
        for p in pts:
            verts.append([round(p.x, 4), round(p.y, 4), round(p.z, 4)])
        for f in facetas:
            tris.append([f[0]+base, f[1]+base, f[2]+base])
            etiq.append(fam)
    with open(ruta, "w") as fh:
        json.dump({"verts": verts, "tris": tris, "etiq": etiq}, fh)
    print("###   %-26s %6d vertices %6d triangulos"
          % (os.path.basename(ruta), len(verts), len(tris)))


for fichero, cuerpo, salida in PIEZAS:
    doc = App.openDocument(os.path.join(PLANOS, fichero + ".FCStd"))
    doc.recompute()
    if not salida.startswith("_"):
        sh = doc.getObject(cuerpo).Shape
        volcar(os.path.join(SALIDA, salida + ".json"),
               [(sh, familia_de(cuerpo))])
    App.closeDocument(doc.Name)

# el conjunto y la explosionada salen del mismo documento de ensamble
doc = App.openDocument(os.path.join(PLANOS, "Ensamble_Dron_Agro.FCStd"))
doc.recompute()
for prefijo, salida in (("M_", "DA-07_Conjunto"), ("X_", "DA-07_Explosionada")):
    piezas = [(o.Shape, familia_de(o.Name))
              for o in doc.Objects if o.Name.startswith(prefijo)]
    volcar(os.path.join(SALIDA, salida + ".json"), piezas)
App.closeDocument(doc.Name)
print("### mallas en %s" % SALIDA)
