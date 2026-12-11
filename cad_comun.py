# -*- coding: utf-8 -*-
"""Piezas compartidas por los scripts de plano: bloque de notas y rotulo.

Vive aparte para que las notas se editen en UN solo sitio. Si estuvieran
repetidas en los cuatro scripts, cambiar el acabado obligaria a tocar cuatro
archivos y a acordarse de los cuatro.
"""

# Notas comunes a todas las piezas mecanizadas en aluminio.
# UNA nota por linea: el SVG colapsa los espacios iniciales, asi que una
# linea de continuacion sangrada queda pegada al margen y parece otra nota.
NOTAS_ALUMINIO = [
    "1. Cotas en milimetros.",
    "2. Tolerancias generales ISO 2768-m.",
    "3. Romper aristas vivas 0.3 x 45 grados.",
    "4. Acabado: SIN ANODIZAR, aluminio desnudo desengrasado.",
]

# La pata se imprime, no se mecaniza: sus notas son de impresion.
NOTAS_IMPRESION = [
    "1. Cotas en milimetros.",
    "2. Tolerancias generales ISO 2768-m.",
    "3. Fabricacion aditiva FDM, altura de capa 0.2 mm.",
    "4. Minimo 4 perimetros y 40% de relleno.",
    "5. Imprimir apoyada en el pie, sin soportes.",
]


def notas_de(base, cantidad, extra=None):
    """Arma el bloque y renumera de corrido.

    Se renumera aqui en vez de escribir los numeros a mano porque las notas
    propias de cada pieza se intercalan: si estuvieran fijos, agregar una
    nota comun obligaria a renumerar todas las de las seis piezas.
    """
    textos = [l.split(". ", 1)[-1] for l in list(base) + list(extra or [])]
    textos.append("CANTIDAD: %d pieza%s por dron."
                  % (cantidad, "s" if cantidad > 1 else ""))
    lineas = ["NOTAS:"]
    for n, t in enumerate(textos, 1):
        lineas.append("%d. %s" % (n, t))
    return lineas


def poner_notas(doc, pag, lineas, x=100.0, y=42.0, tam=3.0):
    """Coloca el bloque al pie, a la izquierda del rotulo.

    X e Y son coordenadas absolutas de la HOJA y apuntan al CENTRO del
    bloque, no a su esquina: al alargar una nota el bloque crece hacia los
    dos lados. Estaba en Y=92 y la vista de canto de las placas le caia
    encima."""
    ann = doc.addObject("TechDraw::DrawViewAnnotation", "Notas")
    pag.addView(ann)
    ann.Text = lineas
    ann.TextSize = tam
    ann.LineSpace = 90
    ann.MaxWidth = 150
    ann.X, ann.Y = x, y
    return ann


# Medido en la plantilla, no estimado: drawing_space_frame es x=20..410,
# y=10..287 en coordenadas SVG, que con la Y del papel (hacia arriba) sale
# igual por simetria. El margen izquierdo es 20 y no 10 por el borde de
# archivado de la ISO 5457. title_block_frame ocupa x=230..410, y=10..46;
# antes se suponia hasta y=74 y sobraba sitio.
ANCHO, ALTO = 420.0, 297.0
UTIL = (20.0, 410.0, 10.0, 287.0)          # dentro del marco
ROTULO = (230.0, 410.0, 10.0, 46.0)


def _val(q):
    return float(getattr(q, "Value", q))


def _ejes_vista(v):
    """Los dos ejes del papel para una vista: ex es la horizontal
    (XDirection) y ey la vertical, que TechDraw toma como Direction x
    XDirection. El signo importa: con la XDirection cambiada de signo la
    pieza se dibuja vista desde abajo."""
    import FreeCAD as App
    import math
    d = App.Vector(v.Direction); d.normalize()
    ex = App.Vector(v.XDirection)
    ex = ex - d*ex.dot(d)            # ortogonalizar por si vienen torcidos
    ex.normalize()
    ey = d.cross(ex)
    ang = math.radians(_val(getattr(v, "Rotation", 0.0)))
    return ex, ey, math.cos(ang), math.sin(ang)


def _proyecta(ejes, px, py, pz):
    ex, ey, ca, sa = ejes
    u = px*ex.x + py*ex.y + pz*ex.z
    w = px*ey.x + py*ey.y + pz*ey.z
    return (u*ca - w*sa, u*sa + w*ca)


def _extremos(v):
    """Rectangulo que ocupa la proyeccion, en milimetros de PIEZA.

    NO se pregunta por getVisibleEdges(): devuelve la geometria ESCALADA en
    un documento recien abierto y SIN escalar mientras corre el script que
    crea el plano. Medir con ella hacia que el isometrico del brazo se
    colocara encima de la planta creyendo que sobraban 9 mm. Aqui se
    tesela la pieza y se proyecta a mano, que no depende de ese estado.
    """
    ejes = _ejes_vista(v)
    us, ws = [], []
    for src in v.Source:
        sh = getattr(src, "Shape", None)
        if sh is None or sh.isNull():
            continue
        for pt in sh.tessellate(0.2)[0]:
            u, w = _proyecta(ejes, pt.x, pt.y, pt.z)
            us.append(u); ws.append(w)
    if not us:
        return None
    return min(us), max(us), min(ws), max(ws)


def caja_de_vista(v):
    """Rectangulo que ocupa una vista en la HOJA, en milimetros de papel.
    TechDraw centra la vista en el centro de su proyeccion, asi que X e Y
    son el centro de esta caja."""
    e = _extremos(v)
    if e is None:
        return None
    esc = _val(v.Scale)
    an = (e[1] - e[0]) * esc
    al = (e[3] - e[2]) * esc
    x, y = _val(v.X), _val(v.Y)
    return (x - an/2, x + an/2, y - al/2, y + al/2)


def punto_en_pieza(v, px, py, pz):
    """Donde cae un punto 3D dentro de la vista, en milimetros de PIEZA
    relativos al centro de la vista (o sea, sin multiplicar por la escala).

    Es lo que necesitan los globos: un DrawViewBalloon mide su X/Y y su
    OriginX/OriginY en milimetros de pieza, y TechDraw los multiplica por
    la escala de la vista al dibujarlos. Dandole milimetros de papel, con
    la explosionada a 0.6:1 las flechas se quedaban al 60% del camino y
    morian en el aire, sin tocar la pieza que senalaban.
    """
    e = _extremos(v)
    u, w = _proyecta(_ejes_vista(v), px, py, pz)
    return (u - (e[0]+e[1])/2.0, w - (e[2]+e[3])/2.0)


def punto_en_vista(v, px, py, pz):
    """Lo mismo, pero en milimetros de PAPEL: sirve para comprobar si algo
    cae dentro de la hoja."""
    esc = _val(v.Scale)
    u, w = punto_en_pieza(v, px, py, pz)
    return (u*esc, w*esc)


def caja_de_notas(ann):
    """Rectangulo que ocupa un bloque de texto en la hoja.

    La X de una DrawViewAnnotation NO es ni el centro del texto ni donde
    empieza: es el centro de una caja de ancho MaxWidth, y el texto se
    alinea a la IZQUIERDA dentro de esa caja. O sea que el texto arranca en
    X - MaxWidth/2. Medido sobre una captura del plano: con MaxWidth=150 y
    X=90 el texto empezaba en 15.1 mm. Encaja con el ajuste manual de las
    placas, donde X=96 dejaba el bloque justo pegado al marco (96-75=21).

    La Y si es el centro vertical del bloque.

    Las constantes salen de medir el render, no de la teoria: un caracter
    ronda 0.72 veces el tamano de texto y una linea 2.0 veces.
    """
    tam = _val(ann.TextSize)
    ancho_max = _val(getattr(ann, "MaxWidth", 0.0)) or 150.0
    texto = min(max(len(l) for l in ann.Text) * 0.72 * tam, ancho_max)
    alto = len(ann.Text) * 2.0 * tam
    x, y = _val(ann.X), _val(ann.Y)
    izq = x - ancho_max/2.0
    return (izq, izq + texto, y - alto/2, y + alto/2)


def cajas_ocupadas(doc, excluir=()):
    """Todo lo que ya tiene sitio en la hoja: vistas, cotas, notas, rotulo.

    Las cotas se cuentan como una etiqueta de 26x9 alrededor de su punto,
    aproximado a proposito: lo que interesa no es el texto exacto sino no
    dejar caer el isometrico encima de una escalera de cotas.
    """
    cajas = [ROTULO]
    for o in doc.Objects:
        if o.Name in excluir:
            continue
        if o.TypeId == "TechDraw::DrawViewPart":
            c = caja_de_vista(o)
            if c:
                cajas.append(c)
        elif o.TypeId == "TechDraw::DrawViewDimension":
            v = o.References2D[0][0]
            x, y = _val(v.X) + _val(o.X), _val(v.Y) + _val(o.Y)
            cajas.append((x-13, x+13, y-4.5, y+4.5))
        elif o.TypeId == "TechDraw::DrawViewAnnotation":
            cajas.append(caja_de_notas(o))
    return cajas


def _holgura(caja, ocupadas):
    """Distancia al estorbo mas cercano; negativa si se solapa con alguno."""
    peor = 1e9
    for o in ocupadas:
        dx = max(o[0] - caja[1], caja[0] - o[1])
        dy = max(o[2] - caja[3], caja[2] - o[3])
        peor = min(peor, max(dx, dy))
    return peor


def buscar_hueco(ocupadas, ancho, alto, paso=4.0, minimo=6.0):
    """Centro del mayor hueco libre donde quepa un ancho x alto.

    Barre la hoja y se queda con la posicion mas despejada, no con la
    primera que entra: colocar la vista pegada a una cota es legal pero
    se lee mal.
    """
    mejor, mejorxy = minimo, None
    x = UTIL[0] + ancho/2
    while x <= UTIL[1] - ancho/2:
        y = UTIL[2] + alto/2
        while y <= UTIL[3] - alto/2:
            h = _holgura((x-ancho/2, x+ancho/2, y-alto/2, y+alto/2), ocupadas)
            if h > mejor:
                mejor, mejorxy = h, (x, y)
            y += paso
        x += paso
    return mejorxy, mejor


def poner_isometrico(doc, pag, cuerpo, escalas=(1.5, 1.0, 0.75, 0.5),
                     nombre="Isometrico", x=None, y=None):
    """Vista 3D de apoyo, sin cotas, en el hueco libre que quede.

    Direccion (1,1,1) con la X del dibujo en (-1,1,0): es la isometrica
    normalizada, los tres ejes de la pieza forman 120 grados entre si y
    ninguna cara queda de canto.

    El signo de XDirection NO es indiferente. TechDraw toma como vertical
    del papel Direction x XDirection; con (1,-1,0) esa vertical sale con la
    Z de la pieza apuntando hacia ABAJO y la vista se dibuja mirando la
    pieza desde el suelo. Se vio midiendo la pata, que no es simetrica en
    Z: su brida proyecta 24.7 mm de ancho y su pie 8, y la parte ancha
    salia arriba. No lleva cotas a proposito: sirve para
    entender la forma de un vistazo, no para fabricar.

    La posicion NO se escribe a mano. Se crea la vista, se mide lo que de
    verdad ocupa proyectada, y se busca el hueco mas despejado de la hoja
    probando escalas de mayor a menor. Asi, si manana se mueve una cota o
    se alarga una nota, el isometrico se recoloca solo al regenerar.
    """
    import FreeCAD as App
    v = doc.addObject("TechDraw::DrawViewPart", nombre)
    pag.addView(v)
    v.Source = [cuerpo]
    v.Direction = App.Vector(0.5773503, 0.5773503, 0.5773503)
    v.XDirection = App.Vector(-0.7071068, 0.7071068, 0.0)
    v.ScaleType = "Custom"
    v.HardHidden = False
    v.X, v.Y = 0.0, 0.0

    # Recomputar ANTES de medir: al enganchar una vista nueva a la pagina
    # TechDraw invalida la geometria proyectada de las demas, y getVisibleEdges
    # devuelve vacio. Sin este recompute la planta del brazo no entraba en la
    # lista de ocupadas y el isometrico se colocaba encima de ella.
    doc.recompute()
    ocupadas = cajas_ocupadas(doc, excluir=(v.Name,))
    for esc in escalas:
        v.Scale = esc
        doc.recompute()
        c = caja_de_vista(v)
        if not c:
            continue
        ancho, alto = c[1]-c[0], c[3]-c[2]
        if x is not None and y is not None:
            v.X, v.Y = x, y
            doc.recompute()
            print("###   isometrico a mano %s: %.0f x %.0f mm" % (esc, ancho, alto))
            return v
        (pos, h) = buscar_hueco(ocupadas, ancho + 6, alto + 6)
        if pos:
            # el centro del hueco no es el centro de la vista: las aristas
            # no salen simetricas respecto de X/Y, hay que descontar el sesgo
            v.X = pos[0] - (c[0] + c[1])/2.0 + _val(v.X)
            v.Y = pos[1] - (c[2] + c[3])/2.0 + _val(v.Y)
            doc.recompute()
            print("###   isometrico %s:1 en (%.0f, %.0f), %.0f x %.0f mm, holgura %.0f"
                  % (esc, pos[0], pos[1], ancho, alto, h))
            return v
    print("###   AVISO: no cabe el isometrico en %s" % doc.Name)
    doc.removeObject(v.Name)
    return None


# Campos del rotulo que son iguales en todos los planos.
def rotulo_comun():
    import datetime
    hoy = datetime.date.today().strftime("%d/%m/%Y")
    return [
        ("date_of_issue", hoy),
        ("creator", "Jhon Olivos"),
        ("approval_person", ""),
        ("legal_owner_1", "Proyecto Dron-Agro"),
        ("legal_owner_2", "IIND-152 UPAO"),
        ("general_tolerances", "ISO 2768-m"),
        ("document_type", "Plano de pieza"),
        ("language_code", "ES"),
        ("revision_index", "0"),
    ]


def escribir_rotulo(tpl, propios):
    """propios: lista de tuplas (campo, valor) especificas de la pieza."""
    t = tpl.EditableTexts
    for k, v in list(rotulo_comun()) + list(propios):
        if k in t:
            t[k] = v
    tpl.EditableTexts = t
