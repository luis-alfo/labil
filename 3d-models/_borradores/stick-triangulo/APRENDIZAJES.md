# Stick de 3 botones — aprendizajes

**Borrador. Sin imprimir.** Mando de mano con 3 switches Cherry MX que pulsa el pulgar; también
funciona tumbado en la mesa. Sin tornillos.

## Archivos

| Archivo | Qué es |
| --- | --- |
| `generate_stl.py` | Fuente paramétrica (CadQuery). Escribe STL y GLB y hace todas las comprobaciones. Corre en CI. |
| `test_cierre.py`, `test_tecla.py`, `test_usb.py` | Piezas de prueba: cortes de las piezas reales, en su orientación. |
| `stick_3_botones_A1.3mf` | Bambu Studio, A1: placa 1 carcasas (negro), placa 2 placa y teclas (blanco), placa 3 tecla de arriba (verde). |
| `stick_3_botones_pruebas_A1.3mf` | Las 3 pruebas en una placa. |
| `placa_a1.py` · `renders.py` | Escriben los 3MF y los PNG de `renders/`. No corren en CI. |

```
uv run --python 3.11 --with cadquery --with trimesh --with manifold3d 3d-models/stick-3-botones/generate_stl.py
```

## Datos y de dónde salen

| Dato | Valor | Origen | Fiabilidad |
| --- | --- | --- | --- |
| Hueco MX / placa / chapa | 14,1 · 3,0 · 1,5 mm | NCH Accept (impreso) | probado |
| Hueco en cruz del vástago | 4,15 × 1,35 × 4,0 mm | NCH Accept | probado |
| Poste de la tecla a 6,8 sobre la placa | recorrido 4 mm | NCH Accept | probado |
| RP2040-Zero | 23,5 × 18 × 1,1 mm; USB-C vuela 1,2 | STEP oficial de Waveshare | medido en CAD |
| Ventana USB-C | 10,2 × 4,8 | NCH Accept | probado |
| Capuchón del cable | 15 × 9 mm | nicho del Accept | supuesto holgado |
| Forma del switch MX | envolvente simplificada | cotas habituales MX | **aproximada** |
| Mano (4 dedos ≈ 70 mm, base del pulgar) | — | supuesta | **sin medir la mano de Luis** |

## Ergonomía

- **Mango** 33,5 × 30 mm, sección octogonal (perímetro 113 mm ≈ cilindro de Ø 36): dentro del
  rango de agarre de 30–40 mm. Los chaflanes de 6 mm a 45° quitan aristas y se imprimen sin soportes.
- **Largo** 140 mm: ~70 mm de mango para los cuatro dedos y la cabeza encima.
- **Cabeza** de 56 mm: se abre en z = 62–80 y hace de tope, el stick no resbala hacia abajo.
- **Teclas en triángulo** (dos abajo y una arriba), como un grupo de botones de mando: centros a
  22,4 mm las de abajo y 24,7 mm de la de arriba a cada una. Son lo más juntas que dejan los
  switches MX con 2 mm de pared entre bocas. Es **simétrico**: vale para las dos manos.
- La de arriba (verde) es la principal: queda con el pulgar estirado; las de abajo, con el pulgar
  recogido.
- **Ángulo 0°** respecto a la cara. Inclinar la cabeza habría obligado a imprimir con soportes y a
  que el apoyo en la mesa dejara de ser paralelo a las teclas.
- **Tumbado**: la espalda es un solo plano (44 mm de ancho en la cabeza, 21 en el mango). Las tres
  pulsaciones caen dentro del apoyo (≥ 10,8 mm de margen) y se aprietan en perpendicular a la mesa:
  no bascula. El cable sale 5,5 mm por encima de la mesa y no lo levanta. Si resbala, cuatro topes
  de silicona adhesivos (opcional, no están en el modelo).

## Teclas

18 × 18 × 7 mm (huella de un 1u), **lados rectos**, esquinas de radio 2,5, **hendidura esférica de
0,9 mm** para el pulgar. Asoman 4 mm de la cara; a fondo quedan enrasadas. Holgura con la boca:
1,0 mm.

**Baile** (lección del Accept): allí la tecla medía 60 mm y llevó pivotes. En 18 mm no caben pivotes
junto al switch y la palanca del dedo es 3 veces menor, así que en su lugar cada boca lleva **4
nervios redondeados** a 0,3 mm de la tecla (`HOLG_GUIA`): frenan el cabeceo tocando en una línea.
Si suena a roce, `HOLG_GUIA = 0.5`; con 1,0 desaparecen. **Por validar con `test_tecla`.**

## Montaje sin tornillos

Decisión de Luis (del prototipo de la YOLOKey): los M3 × 10 que compró se quedan clavados en el
plástico (piloto de 2,6 mm roscado directo); quiere los mínimos tornillos posibles y encajes que se
desencajen. **El stick no lleva ninguno.**

- **Cierre deslizante**: la frontal baja 6 mm adelantada (hacia la cabeza) y se desliza hacia el USB.
- **6 ganchos** en la trasera (z = 30, 68 y 129,5) pasan por debajo de 6 enganches de la frontal.
  Caras a 45°: se imprimen sin soportes. Son rígidos, no flexan.
- **1 lengüeta** en la espalda (22 × 8 × 2 mm, en el plano de las capas) con un diente de 1,2 mm que
  traba la aleta de la frontal. Sobre la mesa no puede abrirse sola.
- **Abrir**: uña o destornillador plano en la muesca bajo la punta, levantar **1–2 mm** (no más) y
  deslizar la frontal 6 mm hacia la cabeza.
- La **placa de switches** queda atrapada: la frontal la apoya en los collares y 7 costillas de la
  trasera la sujetan (0,08 mm de holgura).
- La **RP2040-Zero** cae en una cuna (canto USB contra la pared inferior, dos topes de esquina) y un
  **pisador** único sobre la carcasa del USB-C la sujeta al cerrar. Cantos libres para los cables.

## Cableado

| Tecla (mirando la cara) | Pin | Dónde está en la placa |
| --- | --- | --- |
| arriba (verde) | **GP11** | centro del canto opuesto al USB |
| abajo izquierda | **GP9** | mismo canto, lado izquierdo |
| abajo derecha | **GP13** | mismo canto, lado derecho |
| masa de las tres | **GND** | 2.ª almohadilla desde el USB, lado derecho |

Cada switch entre su GPIO y GND, con `Pull.UP` (como `code.py` del NCH Accept, cambiando `PINS` a
`(board.GP9, board.GP11, board.GP13)`; el firmware no está en este repo). **Comprobar con la
serigrafía de la placa antes de soldar**: el orden sale del esquema de pines de Waveshare, no del
STEP.

**Recorrido**: los pines del switch quedan 8,3 mm bajo la cara superior de la placa. Los cables bajan
por el centro del hueco (|x| < 8 mm, entre los ganchos), pasan a los lados de la aleta y llegan al
canto alto de la placa; la masa hace puente por los tres switches y baja por la derecha. Cable fino
(AWG 28–30, silicona), ~11 cm por hilo: dejar **unos 4 cm de sobra** para poder abrir y tumbar la
frontal al lado.

Orden: 1) switches en la placa (pines hacia el USB), 2) soldar cables a los switches y a la
RP2040, 3) cargar el firmware (los botones BOOT/RESET quedan dentro), 4) placa de switches en la
frontal (rebaje hacia la espalda) y RP2040 en su cuna, 5) cerrar, 6) **poner las teclas con el
stick ya cerrado** (las costillas sujetan la placa al apretar).

## Luz

Mirilla de Ø 3 mm en la cara, sobre el LED de la placa: luz sin teñir por el color de la carcasa
(lección del Accept). Con el stick en la mano la tapa el meñique; se ve tumbado.

## Impresión (A1, PLA, placa PEI texturizada)

Capa 0,2 · 4 paredes · 25 % giroide · **sin soportes ni brim**. Trasera: espalda en la cama.
Frontal: cara en la cama. Placa: cara superior en la cama. Teclas: de pie, hendidura arriba (el
techo es un puente de ~5 mm entre el poste y el faldón).

Laminado de comprobación con Bambu Studio (CLI, sin avisos): placa 1 **57,7 g · 1 h 52 min**, placa 2
**5,1 g · 13 min**, placa 3 **1,4 g · 5 min** → **64 g, ~2 h 10 min, 1,29 €**. Pruebas: **28 g, 1 h 9 min**.

## Comprobaciones (`generate_stl.py`)

- Cuatro mallas estancas y de un solo cuerpo.
- 0 mm³ de intersección entre piezas, switches y RP2040; teclas en reposo y a fondo (4 mm).
- Montaje simulado: bajar desplazada y deslizar sin choques; la única interferencia es la de la
  aleta con el diente (la lengüeta cede 1 mm). Cerrado: no retrocede ni se separa.
- Capuchón de 15 × 9 mm libre; boca del USB-C a 0,2 mm de la cara.

## Resistencia (cálculo de mano; PLA ~50 MPa en capa, ~30 MPa entre capas, deformación ≤ 2 %)

| Punto | Carga supuesta | Resultado |
| --- | --- | --- |
| Lengüeta al abrir/cerrar | 1,0 mm | 0,65 % · 5 N · margen ×3,1 |
| Lengüeta abriendo de más | 2,0 mm | 1,3 % · 11 N · margen ×1,5 |
| Gancho (tirar para separar) | 10 N / 20 N por gancho | 15 / 29 MPa entre capas |
| Diente de traba | 30 N | 2 MPa |
| Aleta de traba | 30 N | 11 MPa |
| Chapa de la placa | golpe de 100 N en un switch | 9 MPa |
| Techo de la tecla en el borde | 20 / 50 N | 10 / 26 MPa |
| Topes de la RP2040 | 20 N al enchufar | 11 MPa |

No calculado: caída al suelo y fatiga. Riesgo heredado del Accept: la pared alrededor de la cruz del
vástago es fina (~0,7 mm) y puede rajarse al encajar la tecla.

## Antes de imprimir el stick entero

1. `stick_3_botones_pruebas_A1.3mf` y las listas de cada `test_*.py`.
2. Si el cierre va duro: `GANCHO_HOLG` + 0,1. Si baila: − 0,05.
3. Si la tecla entra dura en el switch: `CRUZ_A` + 0,05.
