# -*- coding: utf-8 -*-
"""Geometria del frame en UN solo sitio.

Antes cada script llevaba sus propios numeros: cad_brazo.py decia
X_STACK=26.567, cad_plano.py repetia 26.567 al buscar el vertice, y
cad_ensamble.py cargaba un DESFASE_BRAZO=-5 deducido a mano. Tres copias
del mismo dato es la receta para que se desincronicen, y al recortar el
brazo habria que acertar en los tres.

Aqui todo se deriva de lo que de verdad es fisico: **el radio desde el
centro del hub**. Las coordenadas locales del brazo salen restando el
radio donde arranca la pieza.
"""
import math

# ---------------- radios, medidos desde el centro del hub ----------------
R_INTERIOR = 10.0        # donde arranca el brazo hacia dentro
R_MOTOR = 110.0          # eje del motor
R_SAND_1 = 26.0          # perno sandwich interior
R_SAND_2 = 36.0          # perno sandwich exterior
STACK = 30.5             # patron de tornillos del hub, cuadrado

# El agujero del stack que toca a cada brazo es la esquina del cuadrado, y
# los brazos van a 45 grados: cae en la diagonal.
R_STACK = STACK*math.sqrt(0.5)          # 21.567

# ---------------- seccion del brazo ----------------
ANCHO = 12.0
ESPESOR = 4.0
PAD_D = 30.0
D_TORNILLO = 3.2         # M3 con holgura
D_EJE = 8.0              # paso del eje del motor y de los cables
MOTOR_PASO = 16.0        # patron del motor, cuadrado

# La pata reusa los dos tornillos INTERIORES del patron del motor.
R_PATA = R_MOTOR - MOTOR_PASO/2.0       # 102

# ---------------- coordenadas locales del brazo ----------------
# El origen del croquis esta en el extremo interior, o sea a R_INTERIOR del
# centro. Restando ese radio se pasa de radio a coordenada de la pieza.
def local(radio):
    return radio - R_INTERIOR


PAD_X = local(R_MOTOR)                  # 100
LARGO = PAD_X + PAD_D/2.0               # 115: el pad cierra la punta
X_STACK = local(R_STACK)                # 11.567
X_SAND_1 = local(R_SAND_1)              # 16
X_SAND_2 = local(R_SAND_2)              # 26

# ---------------- por que R_INTERIOR no puede ser mas pequeno ------------
# Cuatro brazos de ANCHO mm cruzandose a 90 grados comparten material
# mientras su extremo interior este a menos de ANCHO/2 del centro. Medido
# con booleanos: a radio -5 se pisan 484 mm3, a 0 son 144, a 4 son 16 y a
# 6 ya es cero. Se deja en 10 por margen, y porque deja los numeros
# redondos: motor en 100, sandwich en 16 y 26.
R_INTERIOR_MINIMO = ANCHO/2.0


def comprobar():
    assert R_INTERIOR > R_INTERIOR_MINIMO, "los brazos se pisan en el centro"
    # el agujero mas interior tiene que caber con material alrededor
    borde = X_STACK - D_TORNILLO/2.0
    assert borde > 3.0, "el agujero del stack queda al borde del brazo"
    return {"LARGO": LARGO, "PAD_X": PAD_X, "X_STACK": X_STACK,
            "X_SAND_1": X_SAND_1, "X_SAND_2": X_SAND_2,
            "material tras el agujero del stack": borde}


if __name__ == "__main__":
    for k, v in sorted(comprobar().items()):
        print("%-36s %8.3f" % (k, v))
