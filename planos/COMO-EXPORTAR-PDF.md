# Exportar los planos a PDF

Siete archivos, un PDF cada uno. Con FreeCAD abierto:

1. **Archivo → Abrir** y elegir el `.FCStd`
2. En el arbol de la izquierda, hacer doble clic en **`Plano`** (se abre la
   pestaña con el dibujo)
3. **Archivo → Exportar PDF…**

**No esta en el menu TechDraw.** Ese menu solo ofrece SVG y DXF, que son
formatos de dibujo vectorial editable. El PDF es un formato de impresion y
FreeCAD lo pone junto a Imprimir, en el menu Archivo.

Si no aparece la opcion: **Archivo → Imprimir** (Ctrl+P) y elegir
*Microsoft Print to PDF* como impresora. El resultado es el mismo.

## Los siete

| Archivo | Plano | Pieza | Cotas |
|---|---|---|---|
| `Brazo_Dron_Agro.FCStd` | DA-01 | Brazo | 11 |
| `Standoff_Dron_Agro.FCStd` | DA-02 | Standoff M3x20 | 4 |
| `Placa_Inferior.FCStd` | DA-03 | Placa inferior del hub | 9 |
| `Placa_Superior.FCStd` | DA-04 | Placa superior del hub | 8 |
| `Placa_Techo.FCStd` | DA-05 | Placa techo | 6 |
| `Pata_Dron_Agro.FCStd` | DA-06 | Pata de aterrizaje | 9 |
| `Ensamble_Dron_Agro.FCStd` | DA-07 | Conjunto + explosionada | sin cotas |

DA-01 a DA-06 son las piezas: todas las fabricadas tienen plano. La unica
sin plano es el soporte de camara, que todavia no se paso a CAD.

DA-07 es el plano de conjunto y no acota nada a proposito: lleva la vista
explosionada, el conjunto montado, seis globos y la lista de piezas. Es el
que se mira para montar; los otros seis, para fabricar.

Los seis planos de pieza llevan ademas una **vista isometrica sin cotas**,
colocada automaticamente en el hueco libre que quede en la hoja.

## Si una cota queda mal colocada

Se arrastra con el raton en la vista del plano. Para dejarlo fijo hay que
cambiar el numero en el script correspondiente de la carpeta de arriba
(`cad_plano.py`, `cad_standoff_plano.py`, `cad_placas_plano.py`,
`cad_pata_plano.py`, `cad_ensamble_plano.py`) y volver a
generar. Esos valores son **milimetros de papel medidos desde el centro de
la vista**, no milimetros de pieza: una etiqueta con |X| o |Y| menor que la
mitad del dibujo cae encima de la pieza.

## Ojo al regenerar

Los scripts **borran la pagina y la rehacen**. Cualquier cota que hayas
movido a mano se pierde. Exporta los PDF antes de volver a correrlos, o
mueve las cotas en el script en vez de en la interfaz.

## Comprobar antes de exportar

`verificar_planos.py` abre los siete sin interfaz y comprueba que ninguna
vista se monte sobre otra ni sobre las notas, que nada se salga de la A3,
que nada invada el rotulo y que cada cota siga midiendo lo que debe:

```
& "C:\Users\Asus\AppData\Local\Programs\FreeCAD 1.1\bin\freecadcmd.exe" verificar_planos.py
```

Tiene que decir `TOTAL: 0 problema(s)`.

## Comprobar despues de exportar

`verificar_pdf.py` compara la fecha de cada PDF con la de su `.FCStd` y
mira que sean PDF de una pagina A3 apaisada. No necesita FreeCAD:

```
python verificar_pdf.py
```

Tiene que decir `los 7 PDF estan al dia`.

Sirve porque el fallo tipico no es exportar mal, sino exportar **una version
vieja**: paso el 09/09/2026, cuando los seis planos de pieza se regeneraron
a las 02:05 mientras se estaban exportando entre 01:33 y 02:04, y los PDF
quedaron con los isometricos en la posicion anterior. A ojo no se nota.
