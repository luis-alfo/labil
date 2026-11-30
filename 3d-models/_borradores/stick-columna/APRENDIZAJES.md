# Stick de 3 botones · borrador «columna» (32 × 28 × 88) — archivado

**Borrador, sin imprimir.** Segundo diseño del stick, del 30 nov 2026. Lo sustituye la columna fina
de `3d-models/stick-3-botones/` (32 × 22 × 96). Se guarda por sus lecciones.

## Qué era

- Cuerpo de 32 × 28 × 88 mm, radios de LG Señal por proporción (R4 en el cuerpo, R2 en las teclas).
- Tres teclas de 18 mm en columna (roja arriba, dos blancas), centros a 20, 42 y 64 mm del USB.
- La RP2040-Zero **debajo de las teclas**: los pines de los switches tenían que pasar por encima del
  USB-C (2,35 mm libres para soldar). Eso fijaba el grosor: 28 mm.
- Cierre sin tornillos: 6 ganchos rígidos que suben de la espalda y una lengüeta de 22 mm.

## Por qué se dejó

Luis (30 nov): «Para lograr que sea un poco más fina, lo que podemos hacer es que las teclas no vayan
como por encima de la altura de la placa, de manera que sea un poquito más alargado y hay una zona abajo
en la que no hay teclas porque es donde está la placa». Con las teclas fuera de la placa el stick
baja de 28 a 22 mm de grueso.

Al calcularlo para usarlo trasteando salieron, además, puntos que no llegaban (ver el APRENDIZAJES.md
del objeto): una caída sobre una punta cargaba la traba (labio del tapón a ~48 MPa entre capas), los
ganchos eran voladizos de 13 mm entre capas y la placa de switches apoyaba en costillas a 22 mm
(85 MPa con 50 N sobre una tecla).

## Archivos

STL, 3MF de la A1, `generate_stl.py`, pruebas y renders tal cual estaban en el commit `2f1ffc6`.
Los GLB de la web están en `docs/models/stick_columna*.glb`. El `generate_stl.py` escribe en
`docs/models/stick_3_botones*.glb` y calcula `docs/` con `AQUI.parents[1]`: desde esta carpeta ya no
apunta bien; si se recupera, hay que ajustarlo.
