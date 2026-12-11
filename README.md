# Dron-Agro — chasis para monitoreo agrícola

Chasis de cuadricóptero clase 5 pulgadas, diseñado para llevar una cámara o
sensor apuntando hacia abajo y hacer mapeo de cultivos. No es un dron de
carreras: la geometría está pensada para vuelo estable y para proteger el
sensor al aterrizar.

**Estado:** el chasis está diseñado, verificado dimensionalmente e impreso en
3D como prototipo completo. **Todavía no vuela** — no tiene electrónica
montada. Eso es el trabajo del próximo ciclo.

Este repositorio contiene el modelo paramétrico y las mallas listas para
imprimir. Es lo que hace falta para seguir trabajando; nada más.

---

## Lo que hay que saber antes de tocar nada

El prototipo que existe físicamente **se imprimió entero en PLA**. El diseño
contempla que cinco de las siete piezas —los cuatro brazos, las tres placas y
los standoffs— se fabriquen en aluminio por CNC, y en el curso anterior se
programaron sus trayectorias. Pero eso quedó en el papel: ninguna pieza se
mecanizó.

Consecuencia práctica: el chasis que vas a tener en las manos **no soporta las
cargas para las que fue calculado**. El PLA sirvió para comprobar que las
piezas encajan, que los tornillos pasan y que el tren de aterrizaje toca antes
que la cámara. Para volar de verdad hay que decidir si se mecanizan en aluminio
o se reimprimen en un material con más rigidez.

---

## Especificación

| Parámetro | Valor |
|---|---|
| Hélice | 5" (127 mm) |
| Motor | talla 2207, patrón de sujeción 16×16 mm (M3), eje 5 mm |
| Wheelbase | 220 mm, configuración en "X" (brazos a 45/135/225/315°) |
| Brazo | 115 × 12 × 4 mm, con pad circular ⌀30 mm bajo el motor |
| Placas hub | inferior y superior 64×64×2 mm; techo 44×44×2 mm |
| Standoffs | M3 × 20 mm, patrón 30.5 × 30.5 mm |
| Tren de aterrizaje | 4 patas ⌀8 × 45 mm con brida, colgadas de los tornillos del motor |
| Tornillería | M3 en 8 / 14 / 20 / 35 mm, con tuercas de seguridad |

### Masa del chasis

| Grupo | Material previsto | Gramos |
|---|---|---|
| 4 brazos | aluminio | 70.2 |
| 3 placas del hub | aluminio | 53.4 |
| 4 standoffs | aluminio | 3.4 |
| Soporte de cámara | PLA | 13.2 |
| 4 patas | PLA | 14.7 |
| **Total** | | **154.9 g** |

Impreso entero en PLA son 68.0 cm³ de material: ~84 g al 100% de relleno,
~42 g al 40%.

### Componentes aún por elegir

Nada de esto está decidido, y es lo primero que toca el próximo ciclo:

- **Motores.** La talla y el patrón de agujeros ya están fijados por el diseño
  (2207, 16×16 M3). Falta el KV: 1750–1950KV con batería 6S, o 2400–2550KV
  con 4S.
- **Hélices.** Recomendación de diseño: 5×4.3 tripala, que da empuje más
  estable que una bipala de carreras.
- **Stack FC/ESC.** El patrón de 30.5 × 30.5 mm está perforado en las tres
  placas, así que entra cualquier stack de ese estándar.
- **Batería.** Hay espacio previsto en Z=+40, sobre la placa techo.

---

## Geometría de agujeros

Todos los agujeros de tornillo son ⌀3.2 mm (M3 con 0.2 mm de holgura).

- **Brazo:** agujero central ⌀8 (eje del motor y paso de cables) en el centro
  del pad, a radio 110 mm del centro del dron. Patrón de motor 16×16 mm
  alrededor de ese centro. Pernos sándwich a radios 26 y 36 mm. Un agujero del
  patrón de stack.
- **Placas inferior y superior:** 8 pernos sándwich (2 por brazo, radios 26 y
  36 mm) más el patrón de stack 30.5 × 30.5 mm.
- **Placa inferior**, además: 2 agujeros a ±12 mm en X para el soporte de
  cámara.
- **Placa techo:** solo el patrón de stack.
- **Standoff:** agujero pasante ⌀3.2 mm, sin rosca. Va perno M3 largo más
  tuerca.
- **Patas:** dos ⌀3.2 a 16 mm en la brida, que reusan los dos agujeros
  interiores del patrón de motor (radio 102). No añaden agujeros al brazo.

## Coordenadas de ensamble

Origen en el centro del hub, milímetros.

```
Placa inferior   Z = -3        Brazos           Z = 0
Placa superior   Z = +3        Placa techo      Z = +25
Motores          Z = +12  (radio 110)
Hélices          Z = +27
Standoffs        Z = +14  en (±15.25, ±15.25)
Stack FC/ESC     Z = +10.5
Batería          Z = +40
Soporte cámara   Z = -5.5 (ocupa de -4 a -37), centrado
Patas            brida bajo el brazo a radio 102, el pie baja a Z = -47
```

Apoyo de 204 mm entre patas opuestas.

**Criterio de diseño que conviene no romper:** el punto más bajo del dron son
las patas (Z=-47), no la cámara (Z=-37). Esos 10 mm son lo que protege el
sensor al aterrizar. Si cambias la altura de las patas, revisa que la
diferencia se mantenga.

---

## Cómo regenerar la geometría

El modelo es paramétrico: las cotas viven en un solo archivo y todo lo demás se
deriva de ahí.

```
parametros.py        <- todas las cotas. Se edita esto.
cad_comun.py         <- utilidades compartidas
cad_brazo.py         <- brazo
cad_pata.py          <- pata de aterrizaje
cad_placas.py        <- placas inferior, superior y techo
cad_standoff.py      <- standoff
cad_ensamble.py      <- ensamble completo
cad_*_plano.py       <- planos acotados en TechDraw
exportar_mallas.py   <- geometría -> STL listos para laminar
```

Se ejecutan con el Python de FreeCAD, no con el del sistema. En Windows:

```powershell
& "C:\Program Files\FreeCAD 1.0\bin\python.exe" cad_brazo.py
```

El flujo es: editas `parametros.py`, corres el `cad_*.py` de la pieza que
cambió, y después `exportar_mallas.py` para rehacer los STL.

### Al reexportar, verificar esto

Una tanda anterior de STL salió con una rotación de 14.1° horneada en las tres
placas y el standoff, y con las piezas en coordenadas de ensamble en vez de
centradas en el origen. El defecto se introdujo al exportar, no en el modelo.
Antes de laminar, comprobar que cada pieza sale centrada, apoyada en Z=0 y con
la cara de apoyo a 0.0° de inclinación.

---

## Imprimir el prototipo

| Archivo | Cómo se imprimió |
|---|---|
| `Brazo_imprimir_x4.stl` | ×4, plano sobre la cama, 4–6 perímetros, 40%+ relleno |
| `Placa_Inferior.stl` | ×1, plana, 100% relleno (pieza delgada) |
| `Placa_Superior.stl` | ×1, plana, 100% relleno |
| `Placa_Techo.stl` | ×1, plana, 100% relleno |
| `Standoff_imprimir_x4.stl` | ×4, vertical. Sin rosca impresa |
| `Soporte_Camara.stl` | ×1, **volteado**: apoya en la placa de 40×30 y la cavidad del sensor queda arriba. Necesita soportes bajo la carcasa |
| `Pata_Aterrizaje_x4.stl` | ×4, vertical, apoyada en el pie. La brida queda arriba, sin soportes |

Dimensiones verificadas (2026-09-06), las siete mallas cerradas sin aristas
sueltas:

| Archivo | Dimensión real (mm) | Volumen |
|---|---|---|
| `Brazo_imprimir_x4.stl` | 115.00 × 30.00 × 4.00 | 6.50 cm³ |
| `Placa_Inferior.stl` | 64.00 × 64.00 × 2.00 | 7.97 cm³ |
| `Placa_Superior.stl` | 64.00 × 64.00 × 2.00 | 8.00 cm³ |
| `Placa_Techo.stl` | 44.00 × 44.00 × 2.00 | 3.81 cm³ |
| `Standoff_imprimir_x4.stl` | 5.50 × 5.50 × 20.00 | 0.31 cm³ |
| `Pata_Aterrizaje_x4.stl` | 10.00 × 25.00 × 45.00 | 2.96 cm³ |
| `Soporte_Camara.stl` | 40.00 × 34.00 × 33.00 | 10.65 cm³ |

**Cuidado con los agujeros.** La impresión FDM cierra los agujeros entre 0.1 y
0.2 mm, y la holgura de diseño de los M3 es justamente 0.2. Comprobar que los
tornillos pasan antes de dar el prototipo por bueno; si quedan ajustados, hay
que regenerar los STL con compensación.

---

## Archivos

```
parametros.py, cad_*.py, exportar_mallas.py   modelo paramétrico
*.stl                                          7 mallas listas para laminar
*.step                                         6 piezas para abrir en otro CAD
planos/*.FCStd                                 fuentes de FreeCAD
INFORME-FINAL.pdf                              memoria técnica del diseño
```

El PDF es donde está el razonamiento: por qué cada cota es la que es, los
cálculos y los errores que se corrigieron por el camino. Cuando una medida del
chasis no cuadre con lo que esperabas, la explicación está ahí antes que en el
código.

---

## Pendientes para el próximo ciclo

1. Decidir material definitivo de brazos, placas y standoffs. El PLA no
   aguanta vuelo.
2. Elegir motores, hélices, stack y batería (ver arriba).
3. Comprobar paso de tornillos M3 en las piezas impresas.
4. Resolver el ruteo de cables: el ⌀8 del brazo está previsto para eso, pero no
   hay canaleta ni sujeción diseñada.
5. No hay nada previsto para fijar la batería. Hace falta diseñarlo.
6. Calcular empuje necesario contra la masa real, una vez elegidos los
   componentes.

---

**Curso:** IIND-152 Manufactura Asistida por Computadora — UPAO
**CAD:** FreeCAD 1.0 (modelo paramétrico por script)
