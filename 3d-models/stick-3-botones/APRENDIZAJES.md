# Stick de 3 botones — aprendizajes

**Borrador. Sin imprimir.** Mando de mano con 3 switches Cherry MX en columna que pulsa el pulgar; también
funciona tumbado en la mesa. Sin tornillos. Luis: «Voy a hacer solo un intento, así que haz todos los
cálculos que necesites»: no hay piezas de prueba; las holguras salen de impresiones reales cuando las hay
y, cuando no, del lado holgado.

**Medidas:** 32 × 22 × 96 mm (26 mm de fondo contando las teclas). Teclas a 34, 56 y 78 mm del extremo del
USB; los 25 mm de abajo no tienen teclas: ahí va la placa.

## Archivos

| Archivo | Qué es |
| --- | --- |
| `generate_stl.py` | Fuente paramétrica (CadQuery): STL, GLB, comprobaciones y tabla de resistencia. Corre en CI. |
| `resistencia.py` | Las 36 comprobaciones de resistencia (lo llama `generate_stl.py`). Lee `fem.json`. |
| `fem.py` → `fem.json` | Elementos finitos de la torsión y del golpe en una tecla. No corre en CI; si cambia la geometría, `resistencia.py` avisa y hay que repetirlo. |
| `stick_3_botones_A1.3mf` | **Lo que se imprime**: Bambu Studio, A1, 3 placas. |
| `placa_a1.py` · `renders.py` | Escriben el 3MF y los PNG de `renders/`. No corren en CI. |

```
uv run --python 3.11 --with cadquery --with trimesh --with manifold3d --with scipy 3d-models/stick-3-botones/generate_stl.py
uv run --python 3.11 --with cadquery --with trimesh --with manifold3d --with scipy --with gmsh --with scikit-fem --with pyamg 3d-models/stick-3-botones/fem.py
```

## Impresión (A1 0,4 · 0,20 mm · placa PEI texturizada)

| Placa | Filamento | Piezas | Tiempo (con preparación) | Plástico |
| --- | --- | --- | --- | --- |
| 1 | gris, **PLA Tough** | trasera (espalda en la cama), frontal (cara en la cama), placa de switches (cara superior en la cama) | 1 h 24 min | 37,1 g |
| 2 | blanco, PLA Basic | 2 teclas + 1 de repuesto (de pie, hendidura arriba, **sobre balsa, capas de 0,08, planchado**) | 35 min | ~6 g |
| 3 | rojo, PLA Basic | 1 tecla + 1 de repuesto (igual) | 27 min | ~4 g |

Total: **45 g, unas 2 h, 0,90 €**. 4 paredes, 25 % giroide, **sin soportes ni brim**. Laminado con Bambu
Studio (línea de comandos) sin ningún aviso, y **abierto en la aplicación** (2.9): piezas, tres colores y tres
placas. La primera entrega se abría vacía («Invalid configuration file»): ver `ajustes()` en `placa_a1.py`. 

El perfil de PLA Tough es «Bambu PLA Tough @BBL A1»: si la
bobina es **Tough+**, cambiar el filamento en la ranura 1 antes de laminar.

## Holguras: de dónde sale cada una

Fuentes: **A6** = NCH Accept v6, impreso en la A1 (sus quejas fueron roce y baile de una tecla grande, no
encajes); **S2** = El Secadero V2, impreso y montado en PLA Tough; **sin** = sin validar en impresión.

| Encaje | Valor | Fuente |
| --- | --- | --- |
| Hueco del switch en la placa | 14,1 mm (14,0 + 0,1), chapa de 1,5 | A6 |
| Rebaje bajo la placa | 18 × 18 | A6 |
| Cruz del vástago | 4,15 × 1,35 × 4,0, boca achaflanada 0,2 | A6 (el chaflán es nuevo; A6 la imprimió boca arriba) |
| Cruz de las teclas de repuesto | 4,15 × **1,40** | sin: por si la de 1,35 entra dura. Punto hundido bajo el techo |
| Poste de la tecla | Ø 5,5; canto inferior a 6,8 sobre la placa | A6 |
| Tecla ↔ boca | 1,0 mm por lado | A6 (con 0,4 rozaba) |
| Tecla ↔ nervios guía | 0,35 | sin |
| Boca inferior del faldón | 15,2 mm (14,4 arriba) | sin: sitio junto a la carcasa del switch |
| Topes bajo el faldón | 0,30 antes del fondo del switch (recorrido 3,7) | sin |
| RP2040-Zero, a los lados / a lo largo | 0,3 por lado / 0,2 | A6 |
| Pisador ↔ carcasa del USB-C | 0,25 | sin (el Accept v7, sin imprimir, usa 0,15) |
| Ventana USB-C | 10,2 × 4,8 | A6 |
| Caras que deslizan (ganchos, tapón, escalón) | 0,25 | S2 |
| Diente ↔ labio (cara a 45°) | 0,20 | sin |
| Placa de switches ↔ asiento | 0,2 | A6 usó 0,15 |

## Ergonomía y forma

- Del boceto de Luis sobre su mano izquierda (`proceso/stick/`): fino, botones en columna, el de arriba
  de otro color.
- Sección 32 × 22, perímetro ≈ 101 mm (cilindro de Ø 32), dentro de los 30–40 mm de agarre.
- **Radios, según el design system del repo (LG Señal: 0 / 2 / 4 px, rejilla de 4):** se copia la
  proporción, como se hizo con LG Casa, a 1 px = 1 mm. `radius-2` = 4 en el cuerpo (el «panel») y en los
  collares; `radius-1` = 2 en teclas, bocas y placa (los «controles»); nada lleva otro radio visible
  (los redondeos internos de la ventana del USB-C y de las raíces son de resistencia, no de estilo).
  `radius-0` es para píxeles: el stick no tiene. Ancho y largo caen en la rejilla de 4; el fondo, 22, no:
  lo fija el switch.
- **Grosor (22):** espalda 2 + 1,9 bajo los pines + 8,3 de switch + 9,8 de brocal. **Ancho (32):** tecla 18
  + 1,0 por lado + collar + ganchos + pared.
- **Tumbado:** espalda plana de 27 mm; las tres pulsaciones caen dentro y son perpendiculares a la mesa.

## Teclas

18 × 18 × 7, lados rectos, R2, hendidura esférica de 0,9. Asoman 4 mm; a fondo quedan 0,3 por encima de la cara.
**Cuatro topes** en cada boca paran la tecla a **3,7 mm** (el switch actúa a 2,0 ± 0,4): un golpe en el
borde apoya en el tope y no dobla el poste. Sin ellos, 100 N en el borde daban FS 0,6 en el poste.
Ojo: el margen depende de que el tope toque a tiempo. Calculado: con 0,05 mm de holgura real en el tope
el FS del poste en el borde baja a 1,4 y con 0,15 a 0,7. La altura a la que asienta la tecla sobre un switch
real no está validada, así que se diseña **0,30 «antes»**: aguanta que asiente hasta 0,3 más alta. Se
nota como un fondo de plástico algo antes que en un teclado.

## Teclas: primera capa y hendidura (impresión de Luis, dic 2026)

- **Fallo:** «los botones se rompen en todos la primera capa siempre». Al laminar se ve por qué: con el chaflán de
  0,2 en la boca de la cruz (`CRUZ_BOCA`) y la compensación de pie de elefante, la primera capa del poste salía en
  **cuatro trocitos sueltos** de ~1 mm² cada uno, sin unir entre sí ni al faldón. Se despegaban o partían.
- **Arreglo:** `CRUZ_BOCA = 0` y las teclas imprimen **sobre una balsa de 3 capas** (ajuste propio de cada tecla en
  el 3MF, `TECLA_AJUSTES` en `placa_a1.py`). Laminado con Bambu Studio: la primera capa de la tecla es un anillo
  continuo de 14,3 mm² en el poste más el faldón entero, todo apoyado en la balsa (1774 mm² en la cama por placa).
- **Hendidura:** a 0,2 mm la esfera de 0,9 de hondo salía en 4-5 escalones (los «redondeles»). Ahora las teclas van a
  **0,08 mm** con **planchado** de la cara de arriba: 11 escalones de 0,08 y cada uno alisado.
- **Quitar la balsa:** doblarla con los dedos desde una esquina; sale entera. La cara de abajo de la tecla queda
  algo rugosa, pero no se ve (va dentro del switch). Si la cruz entra dura, usar la de repuesto (1,40).
- **Sin validar hasta imprimir:** que la balsa se despegue limpia de la cruz y que la cruz sin chaflán entre bien.

## Cierre sin tornillos

Decisión de Luis (YOLOKey): los M3 × 10 se clavan en el plástico; los mínimos tornillos y encajes que se
desencajen. La frontal baja **9 mm adelantada** y se desliza hacia el USB; **8 ganchos** rígidos entran en
bolsillos de la pared; las dos tapas de los extremos son enteras; una **lengüeta** de 37 × 8 × 2 en la
espalda la traba. **Abrir:** destornillador plano en la ranura de la tapa de arriba, girar para bajar la
lengüeta ~1 mm (no más de 3) y deslizar la frontal hacia la cabeza.

## Cableado

Verificado contra el plano oficial de la **Waveshare RP2040-Zero** (wiki de Waveshare, imágenes
«RP2040-Zero details» y «details size», consultadas el 2026-11-30) y contra su STEP: USB, botones y LED en
una cara; el chip RP2040 en la otra (hacia la espalda del stick).

| Tecla | Pin | Dónde (cara de componentes, USB abajo, mirando las teclas) | Cortar |
| --- | --- | --- | --- |
| arriba (roja) | **GP9** | canto opuesto al USB, a 3,92 mm del lateral izquierdo | ~10 cm |
| medio | **GP11** | mismo canto, centro | ~8 cm |
| abajo | **GP13** | mismo canto, lado derecho | ~6 cm |
| masa de las tres | **GND** | 2.ª almohadilla desde el USB, lateral **derecho** (rotulada GND) | ~12 cm con los puentes |

Cada switch entre su GPIO y GND con `Pull.UP`: `PINS = (board.GP9, board.GP11, board.GP13)`. El LED de la
placa es GP16 (no hay mirilla: queda tapado). **Cable AWG 28 de silicona (Ø ≤ 1,3)**: `generate_stl.py`
comprueba que los cuatro hilos caben en su recorrido sin chocar. Dejan ~4 cm de sobra para abrir; el
sobrante va en la zona libre encima de la placa.

**Montaje:** 1) switches en la placa **con los pines hacia el USB**; 2) soldar los hilos a los pines
**por el lateral** (bajo la punta quedan 1,9 mm) y a la RP2040; 3) **cargar y probar el firmware** (BOOT y
RESET quedan dentro); 4) placa de switches en la frontal (rebaje hacia la espalda) y RP2040 en su cuna,
canto del USB contra la pared; 5) cerrar; 6) **poner las teclas con el stick cerrado**.

## Resistencia

**Material** (ficha oficial Bambu PLA Tough V1.0): 44 MPa en capa, 39 entre capas, E 2330, rotura al 8,2 %.
**Límites de diseño:** 40 en capa; **20 entre capas (supuesto: la mitad de la ficha, que usa probetas
recocidas al 100 %)**; cortante 0,6 ×; fatiga 22 MPa a 10⁴ ciclos (supuesto). **Objetivo: FS ≥ 2 en todo.**
**Caída:** 0,75 m, choque de 0,4 ms (≈ 1500 g, supuesto). Con un suelo que pare en 0,25 ms los FS de caída
se multiplican por 0,62 y el peor quedaría en 1,4.

**Elementos finitos** (`fem.py`: gmsh + tetraedros de segundo orden, elástico lineal, isótropo):
- *Torsión*, 2 N·m, manos que agarran 22 mm de cada extremo, las dos carcasas sin tocarse fuera de ahí:
  giro 1,1°, 51 / 49 % del par para trasera / frontal. Mallas de 1,8 y 1,2 mm dan lo mismo (±3 % en el
  percentil 99,5). Con agarres de 12 mm el FS mínimo sigue ≥ 4.
- El **FS 1,0 anterior era un error de método**: Saint-Venant sobre secciones abiertas, como si el cuerpo
  fuera un perfil largo sin extremos. Las tapas macizas impiden que las secciones se alabeen y el cuerpo es
  unas 4 veces más rígido. La geometría de torsión casi no ha cambiado.
- *Golpe de 100 N* en el centro, el borde y la esquina de una tecla a fondo, con contacto en topes y switch.
- Se toma el percentil 99,5 en volumen: el máximo puntual en aristas vivas depende de la malla.

| Caso | Punto | Carga | Tensión o deformación / límite | FS |
| --- | --- | --- | --- | --- |
| caída plana: espalda | placa de switches sobre las costillas | 262 N | 2,0 / 40,0 MPa (compresión) | 20,3 |
| caída plana: espalda | RP2040 sobre sus apoyos | 30 N | 0,4 / 40,0 MPa (compresión) | 99,8 |
| caída plana: cara | switch con su tecla sobre la chapa | 78 N | 1,7 / 40,0 MPa (compresión) | 22,9 |
| caída de canto | asiento de la placa, a los lados (1.4 mm) | 187 N | 7,8 / 20,0 MPa (entre capas) | 2,6 |
| caída de canto | guía lateral de la RP2040 (2.0 mm) | 30 N | 3,4 / 20,0 MPa (entre capas) | 5,9 |
| caída de canto | escalón de las paredes (1.4 × 0.8) | 615 N | 8,9 / 20,0 MPa (entre capas) | 2,3 |
| caída de canto | tecla contra un nervio guía | 25 N | 11,4 / 40,0 MPa (aplastamiento) | 3,5 |
| caída sobre un extremo | asiento de la placa, en el extremo (3.2 mm) | 187 N | 8,4 / 20,0 MPa (entre capas) | 2,4 |
| caída sobre un extremo | la frontal empuja la tapa de abajo | 615 N | 2,5 / 40,0 MPa (compresión) | 15,9 |
| caída sobre un extremo | la trasera empuja la tapa de arriba | 290 N | 2,6 / 40,0 MPa (compresión) | 15,3 |
| caída sobre un extremo | topes de esquina de la RP2040 | 30 N | 3,9 / 20,0 MPa (entre capas) | 5,1 |
| golpe sobre una tecla | FEM, en el centro: poste | 100 N | 4,7 / 20,0 MPa (entre capas) | 4,3 |
| golpe sobre una tecla | FEM, en el borde: poste | 100 N | 4,2 / 12,0 MPa (cortante, ent.) | 2,9 |
| golpe sobre una tecla | FEM, en el esquina: faldón y techo | 100 N | 3,8 / 12,0 MPa (cortante, ent.) | 3,2 |
| golpe sobre una tecla | chapa de la placa alrededor del switch | 100 N | 9,2 / 40,0 MPa (en capa) | 4,3 |
| golpe sobre una tecla | poste en cruz, todo el golpe por el vástago | 100 N | 7,0 / 40,0 MPa (compresión) | 5,8 |
| golpe sobre una tecla | topes de la boca (un solo tope) | 100 N | 5,4 / 40,0 MPa (compresión) | 7,4 |
| golpe lateral en tecla | faldón contra el nervio (1.8 mm) | 30 N | 9,6 / 20,0 MPa (entre capas) | 2,1 |
| tirón de una tecla | chapa de la placa (clips del switch) | 30 N | 2,8 / 40,0 MPa (en capa) | 14,5 |
| apretar con la mano | paredes laterales (vano 9.6 mm) | 300 N en 70 mm | 2,3 / 20,0 MPa (entre capas) | 8,6 |
| apretar con la mano | espalda, de cara a espalda (vano 27.2) | 300 N en 70 mm | 18,6 / 40,0 MPa (en capa) | 2,2 |
| doblar con las manos | cara-espalda: frontal, tecla del medio | 200 N, vano 80 | 11,8 / 40,0 MPa (en capa) | 3,4 |
| doblar con las manos | de lado: frontal, zona de la placa | 200 N, vano 80 | 1,6 / 40,0 MPa (en capa) | 24,7 |
| retorcer | FEM, trasera entre las manos | 2 N·m | 1,5 / 12,0 MPa (cortante, ent.) | 8,1 |
| retorcer | FEM, frontal entre las manos | 2 N·m | 2,1 / 12,0 MPa (cortante, ent.) | 5,6 |
| cable USB, empujar | canto de la RP2040 contra los topes de esquina | 20 N | 3,6 / 40,0 MPa (compresión) | 11,0 |
| cable USB, empujar | raíz de los topes de esquina | 20 N | 2,6 / 20,0 MPa (entre capas) | 7,7 |
| cable USB, tirar | canto de la RP2040 contra la pared, junto a la ventana | 20 N | 2,3 / 40,0 MPa (compresión) | 17,2 |
| cable USB tirado de lado | receptáculo contra el borde de la ventana | 20 N a 25 mm | 19,5 / 40,0 MPa (aplastamiento) | 2,1 |
| abrir y cerrar (fatiga) | lengüeta 36 mm, flecha 1.4 (suelta a 0.9) | 10⁴ veces | 10,1 / 22,0 MPa (en capa) | 2,2 |
| abrir y cerrar (fatiga) | ganchos | 10⁴ veces | 0,0 / 22,0 MPa (—) | ∞ |
| abrir de más | lengüeta a 3 mm (destornillador ancho) | una vez | 0,9 / 2,5 % (deformación) | 2,8 |
| tirar sin soltar la traba | labio del tapón (1.6 mm) | 30 N | 4,8 / 20,0 MPa (entre capas) | 4,2 |
| tirar sin soltar la traba | base del diente | 30 N | 2,8 / 12,0 MPa (cortante, ent.) | 4,4 |
| separar las carcasas | vástago de un gancho (1.5 × 9) | 30 N en uno solo | 9,4 / 20,0 MPa (entre capas) | 2,1 |
| separar las carcasas | labio del bolsillo (1.2 mm en su borde) | 30 N en uno solo | 7,6 / 20,0 MPa (entre capas) | 2,6 |

**Cambios que salieron de estos cálculos** (sobre la versión de la tarde): topes bajo las teclas; asiento de
la placa con extremos de 3,4 (antes 3,0, FS 1,8) y relleno desde 11,6 (antes 11,9, FS 1,5 a los lados);
escalón de las paredes de 1,35 (antes 1,2, FS 1,8); ganchos de 9 mm y recorrido de 9 (antes 8).

## Riesgos que quedan (un solo intento)

1. **Teclas en el switch:** la cruz tiene 0,68 mm de pared (lo avisó el Accept) y no se calcula la
   apertura al meterla. Hay una de repuesto de cada color con 1,40. Meterlas rectas, sin forzar.
2. **Cierre nunca impreso:** si va duro, repasar con lija las caras a 45° de los dientes; si baila, una
   vuelta de cinta en el tapón. La placa de la frontal cae sola hasta que se cierra: montarla cara abajo.
3. **Switch real frente a la envolvente del modelo:** la carcasa superior es aproximada; si una tecla roza a
   fondo, es la boca del faldón. Si la tecla asentara más de 0,3 por encima de lo previsto, los topes
   llegarían tarde: se usa igual, pero un golpe fuerte en el borde tendría menos margen.
4. **Retención del switch en la placa:** depende de sus pestañas (A6: sin quejas).
5. **Sin calcular:** soldaduras y conector USB-C, impacto con entalla, desgaste de las caras de 45°.
6. **Soldar con 1,9 mm** bajo los pines: por el lateral del pin.
