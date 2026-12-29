# Aprendizajes y códigos compartidos — Labil

Registro vivo de explicaciones, decisiones y convenciones acordadas.

## 2026-11-16 · Identidad visual y favicon

- **Wordmark**: `labil` en minúscula, Plus Jakarta Sans semibold, verde `#6BCB77`
  (`src/app/page.tsx`, `LoginModal.tsx`). El verde es el color de *marca*.
- **Acento de UI**: violeta `#8B5CF6` (selección, foco, IA). Se usa como color
  secundario en el logo/favicon, nunca como principal.
- **Neutros "Warm Clarity"**: fondo `#FAFAFA`, superficie `#F3F2EE`, texto `#1A1919`.
- **Lenguaje gráfico**: Labil = diagramas → los iconos se construyen con nodos,
  conectores y formas de flujo (rect, rombo, círculo), no con letras sueltas.
  Una "l" sola a 16px se lee como "!" — evitarlo.
- Primera ronda de favicons (verde `#6BCB77` + violeta) descartada: Luis pidió
  usar el DS **LG Señal** (ver abajo). Queda en el historial de git.
- **Cómo activar una en Next.js (App Router)**: copiar `X.svg` → `src/app/icon.svg`
  y `X-180.png` → `src/app/apple-icon.png`. Next genera los `<link>` solo.

## 2026-11-16 · Design system de referencia: LG Señal

- **El DS que manda es LG Señal** (https://claude.ai/artifact/5Rrn4fTxHfgcLRTrFg4XEz),
  el sistema de **Lagu**: la marca rápida (día a día, facturas, cobros, trading).
  Hermana de **La Guarida**, cuyo DS es **LG Casa**. «La Casa permanece, la Señal cambia».
- Reglas clave: **siempre en oscuro**; fósforo `signal #24e824` = lo vivo/lo elegido;
  `surface #2b312b`, `surface-raised #333a33`, `ink #f3fbf1`, `ink-muted #c9e1c9`
  (Verde La Guarida), `ink-faint/line-strong #86a08a`; píxeles apagados
  `rgba(201,225,201,.07)`. Rejilla de **4px**, radios 0/2/4px, **sin sombras**.
  Una sola letra: **JetBrains Mono**; **minúsculas siempre**. Movimiento a saltos (`steps`).
- **Logo de Lagu** = hexágono con «l a g u» del FigJam. **No se dibuja a mano**:
  ningún favicon/icono debe usar un hexágono hasta que se exporte el SVG oficial.
- ⚠️ El código de Labil aún usa la paleta "Warm Clarity" (claro, violeta `#8B5CF6`,
  Plus Jakarta) y el wordmark verde `#6BCB77`. Pendiente decidir si Labil migra a LG Señal.
- **Favicons LG Señal** en `public/favicon-options/` (8×8 píxeles de 4px, gesto `BitFigure`):
  - **A · Bitfigura**: la «l» de labil en bitmap fósforo + nodo `ink`, sobre rejilla apagada.
  - **B · Flujo**: nodo → arista (`ink-faint`) → nodo, en píxeles.
  - **C · Capa encima**: marcas de esquina de `Panel` + nodo de fósforo, sobre `surface-raised`.

## 2026-11-16 · Reencuadre: «de la letra al objeto»

- **Tesis de Luis**: *diseño objetos desde la escritura, con IA*. Labil no es "un editor
  de diagramas con IA": la **escritura es el material** y el objeto es una forma que toma.
- **El nombre ya lo dice**: *lábil* = inestable, que cambia de estado con facilidad.
  Labil es el estado intermedio entre letra y objeto. Encaja con LG Señal
  («la Señal cambia», «ruido que se ordena»).
- **Lo que el código ya demuestra**: `mermaidToFlow` / `flowToMermaid` hacen
  texto ⇄ objeto en ambos sentidos. Ese ida y vuelta es el núcleo; el canvas es una vista.
- **Respuestas de Luis (2026-11-16)**:
  - **Objeto** = *descripciones digitales que crean objetos reales*. La escritura genera
    una descripción (modelo, plano, fichero de fabricación) y esa descripción se fabrica.
  - **Quién escribe**: Luis. Labil es su herramienta/taller, no (de momento) un producto para terceros.
  - **Labil es parte de Lagu** → usa **LG Señal** entero (oscuro, fósforo, píxel, JetBrains Mono, minúsculas).
- **Cadena de Labil**: `letra (lo que escribe Luis) → descripción digital (la IA la genera) → objeto real`.
  Hoy la "descripción" es Mermaid y el "objeto" un diagrama; mañana la descripción puede ser
  un modelo paramétrico (p. ej. OpenSCAD/CadQuery) o un plano de corte (SVG) y el objeto, una pieza.
- **Implicaciones** (iniciales):
  - La fuente de verdad es el texto; el objeto se regenera y se puede volver a escribir.
  - "Objeto" hoy = diagrama. ¿Mañana: documentos, interfaces, piezas físicas?
  - Gesto de marca: una letra que se reordena hasta ser forma (animación de descifrado).
  - El favicon muestra la transición letra → objeto. Propuestas actuales (LG Señal, 8×8 píxeles):
    - **A · Extrusión**: la «l» en fósforo gana volumen (extrusión en `ink-faint`): la letra se vuelve sólido.
    - **B · Capa a capa**: arriba, renglones de escritura; abajo, el objeto fabricándose por capas (impresión 3D).
    - **C · Ruido que se ordena**: píxeles sueltos (letras) que se compactan en un bloque de fósforo.
  - Las rondas anteriores (Warm Clarity y LG Señal "diagrama") quedan en el historial de git.

## 2026-11-16 · Favicon elegido

- **Luis eligió C · Ruido que se ordena**: píxeles sueltos (letras) que se compactan en un
  bloque de fósforo `#24e824`. Es el gesto de LG Señal aplicado a «de la letra al objeto».
- Activo en `src/app/icon.svg` (pestaña) y `src/app/apple-icon.png` (180px, iOS).
  Next.js App Router genera los `<link>` automáticamente; no hace falta tocar `layout.tsx`.
- Las alternativas siguen en `public/favicon-options/` como referencia.

## 2026-11-16 · Web v2: una página por objeto (LG Señal)

- **Qué pidió Luis**: pasar la web a LG Señal sin perder lo anterior; guardar la web actual
  como archivo y tener el histórico; que cada objeto tenga su página con sus versiones y
  borradores; pensar el paso entre borradores en el móvil; y el coste de cada uno a 20 €/kg.
- **Dónde estaba "el site"**: GitHub Pages sale de `docs/` y lo despliega
  `.github/workflows/pages.yml` en cada push a `main` o a `claude/**` que toque esas carpetas.
  **El último push gana**: si otra sesión empuja una rama con la web vieja, la pisa.
  Lo seguro es fusionar a `main` y desplegar solo desde `main`.
- **El histórico**: el trabajo estaba repartido en ramas. Se unieron (merge, con su historia):
  estropajero + barra de baño, botonera NCH y cajones de la isla. El llavero de la habitación 26
  se copió (su rama tocaba la app Next.js). La web anterior queda en `docs/v1/`.
- **Vocabulario de la web**: *objeto* (el secadero, la botonera…) → *estados* en orden.
  Tipos: **impresa** (versión, verde fósforo), **por imprimir** (versión aún no impresa, ámbar),
  **prueba** (pieza para validar un encaje), **borrador** (diseño sin imprimir, cuadro hueco).
- **Móvil, entre un borrador y otro**: un estado por pantalla. Arriba, un raíl con todos los
  estados (el actual en fósforo, centrado). Abajo, en la zona del pulgar, «← anterior · n/N ·
  siguiente →» con el nombre del vecino. Se puede deslizar sobre la ficha, no sobre el visor
  (ahí el dedo gira el modelo). Cada estado dice qué cambia en gramos y euros respecto al anterior.
- **Coste (cómo se calcula)**: los 3MF del repo solo traen geometría (sin datos del laminador),
  así que `3d-models/costes.py` corta cada pieza en capas de 0,2 mm y suma pared, techos/suelos
  macizos y relleno al 15 % (PLA 1,26 g/cm³). Con la pared de 2 perímetros salía un 25 % corto;
  con una pared efectiva de 4 líneas coincide con el laminador real: **error medio 4 %, máximo 9 %**
  en 8 piezas. Contrastes: cajón 102 g (notas: 109), botonera 2×2 20 g (≈19), marco 11 g (11).
  **No incluye la purga** de los cambios de color (en el llavero ST26 fue el 52 % del filamento).
- **Cifras (16 nov 2026)**: imprimir todo el archivo ≈ 722 g ≈ 14,46 €. El Secadero v2 ≈ 43 g ≈ 0,86 €.
- **Respuestas de Luis (16 nov 2026)**: la web se publica **solo desde `main`**. De los cajones
  de la isla y de la barra de baño **no se ha impreso nada**: siguen como borradores y pruebas sin imprimir.
- El **llavero «habitación 26»** (tipo motel, «Room 26» grabado detrás, mayo 2026) **se imprimió**.
- **Prueba en CI (16 nov 2026)**: la generación entera pasa en GitHub, incluido el paso de la web v2.
  El paso de publicar falló en 3 s y GitHub no guarda su registro. Lo más probable es que el entorno
  `github-pages` solo deje publicar desde ciertas ramas, sin confirmar. La web v2 sale al fusionar en `main`.

## 2026-11-16 · Página de objeto limpia (boceto de Luis en la pizarra)

- **El modelo ocupa toda la pantalla** y encima solo va lo imprescindible:
  - **arriba a la izquierda**, el icono de labil, que lleva al inicio con el listado de objetos;
  - **arriba en el centro**, el nombre del objeto;
  - **arriba a la derecha**, el precio del estado que se ve, en bitmap y sin tarjeta;
  - **abajo a la izquierda (fijo)**, el desplegable de **versiones**. Es un `<select>` nativo:
    en el móvil abre el selector del sistema, el más cómodo con el pulgar;
  - **abajo a la derecha (fijo)**, las **posiciones**: las vistas del modelo (abajo, levantada,
    placa a1…) o, si el estado solo tiene imágenes, las imágenes. Con más de 3 se compactan en
    cuadros numerados con el nombre de la activa encima;
  - **una banda abajo, «↑ detalles»**, que sube una hoja con el resto: tipo, fecha, texto, coste,
    diferencia con el anterior, piezas, imágenes, descargas y anterior/siguiente.
    Se abre tocando o deslizando hacia arriba, y se cierra hacia abajo, tocando fuera o con Esc.
- En escritorio, la hoja de detalles se abre como panel lateral.
- **Vocabulario**: *posición* = una vista o colocación del mismo estado (no es otra versión).

## 2026-11-16 · Proceso y memoria en la web

- **Qué pidió Luis**: que la web enseñe también su **proceso de diseño** (las imágenes que sube:
  bocetos, pizarras, capturas) y una **memoria** de cómo cambia de una versión a otra, con las
  razones (diseño, resistencia del clic, montaje…). Quedó como norma en `CLAUDE.md`.
- **Dónde**: imágenes en `proceso/<objeto>/` (con `proceso/guardar.py`, que reduce y quita el GPS).
  La memoria va en cada estado de `3d-models/objetos.json`. En la web, la hoja de detalles muestra
  «qué cambia y por qué» y «proceso», y `#/<objeto>/memoria` lo cuenta todo seguido.
- **Vocabulario**: *proceso* = el camino (lo que dibuja o fotografía Luis); *imágenes* = el resultado
  (renders, capturas finales); *memoria* = el porqué de cada cambio, por temas.
- **La web es un objeto más** (`labil-web`): v1 beige → v2 LG Señal → página limpia (boceto de la pizarra).
  Para la web, «versión» se dice «publicada».
- Una imagen que Luis pegó en la conversación (su captura de la v2) no llegó como archivo al repositorio.
  Se rehízo la misma captura y el pie lo dice. Si vuelve a pasar, se le avisa.
- **Autonomía (16 nov 2026)**: Luis autorizó a fusionar en `main` yo mismo cuando esté todo listo.

## 2026-11-16 · Desplegable de versiones con la marca

- **Por qué**: el `<select>` nativo abría el selector del sistema (iOS/Android), fuera de LG Señal.
  Luis lo marcó: los controles de la web tienen que ser de la marca, no del sistema.
- **Cómo es**: botón abajo a la izquierda (estado, nombre, «7/7», flecha de píxeles). Al tocarlo
  sube una lista con cada versión: cuadro de estado, nombre, tipo · fecha y precio. La elegida va
  en fósforo, con esquinas rectas. Los nombres se descifran al abrir.
- **Lo que no se pierde del nativo**: filas de 52 px para el pulgar; teclado (↑ ↓, Inicio, Fin,
  Intro, Esc); se cierra tocando fuera; el lector de pantalla lo anuncia como lista de opciones (`listbox`).
- **Norma aplicada**: el cambio entra como estado nuevo de «labil · la web», con su captura y su memoria.
- **Caché del móvil (16 nov 2026)**: justo después de fusionar, Luis seguía viendo el desplegable del
  sistema. Había dos motivos: la publicación tarda unos 3 min y GitHub Pages deja que el móvil guarde
  `app.js` y `app.css` hasta 10 min. Arreglo: `web.py` añade `?v=<commit>` a esos dos archivos en cada
  publicación. `index.html` puede tardar hasta 10 min en refrescarse; si corre prisa, se recarga la página.

## 2026-11-16 · Portada, burbujas y versiones plegadas

- **Safari sí, Chrome no**: el mismo motor lo pintaba bien. Era la caché: Pages deja guardar los
  archivos 10 min y Chrome seguía con el `index.html` viejo. Arreglo de raíz: `index.html` pide
  `version.json` sin caché y carga `app.js`/`app.css` con esa versión. Lo escribe `web.py` en cada publicación.
- **Desplegable**: solo versiones a la vista. Los borradores y las pruebas entre dos versiones van
  plegados en una línea («2 borradores · 31 oct – 1 nov»). Un objeto sin versiones los enseña todos.
- **Burbujas** (vocabulario): *qué cambió* · *feedback* (de Luis o de una *revisión*) · *nos llevó a*
  (el estado siguiente). Dos líneas como mucho, entran por la derecha y se cierran con la ×.
- **Memoria**: línea de tiempo de lo más reciente a lo más antiguo, con flecha grande para volver.
- **Portada**: explica qué es labil, sin precio total. Animación en píxeles: escribes → la IA modela →
  calcula resistencias → evalúa el montaje → prototipa → se imprime. El historial pasa al pie.
- **Realidad aumentada**: en Android aparecía el botón del visor como un círculo blanco. Ahora es
  «ver en tu espacio», con la marca.

## 2026-11-16 · Portada en movimiento (menos texto)

- **Luis: «demasiado texto»** en la portada. Ahora solo quedan la marca, una palabra por fase y la flecha.
- **Secuencia** (unos 14 s, en bucle): *escribes* (la frase) → *se diseña* (las letras se ordenan
  en la pieza, en la rejilla de píxeles) → *se calcula* (mapa de tensiones) → *se imprime* (impresora 3D
  con la placa real de El Secadero v2) → *objeto*.
- **Librería**: three.js 0.160, con versión fija y cargada solo en la portada (importmap en `index.html`).
  La impresión es un plano de corte que sube, y la capa activa es una copia en verde.
- **Lección técnica**: los GLB de trimesh no traen normales; en three.js hay que calcularlas
  (`computeVertexNormals`) o las caras salen negras. model-viewer las calcula solo.

## 2026-11-16 · Portada: fases con nombre, cálculo legible y montaje

- **Vocabulario de las fases** (Luis: nada de «se» impersonal): **definición → diseño → cálculo →
  impresión → montaje**.
- **Cálculo legible**: una flecha de 20 N cae sobre la cuna, la tensión viaja por la estructura hasta
  la unión brazo-pata, el valor sube a 17 MPa y un medidor lo compara con el límite (20 MPa ✓).
- **Montaje**: las piezas salen de la placa y se montan en el grifo en orden: brazo, cuña, marco y cuna.
  El movimiento exacto lo calcula `3d-models/montaje.py`, que alinea la malla de cada pieza en la placa
  con la del modelo montado (error 0,000 mm) y lo guarda en `docs/models/el_secadero_v2_montaje.json`.
  CI lo recalcula en cada publicación.
- **Lecciones técnicas**: (1) el mismo número de vértices no significa el mismo orden; para emparejar
  dos mallas hace falta ICP, no el índice. (2) trimesh necesita `rtree` para su ICP; se escribió uno con
  `scipy` para no añadir dependencias. (3) three.js guarda el color del GLB sin convertir: se compara tal cual.

## 2026-11-16 · Portada: montaje real, estropajo y transiciones

- **Montaje con movimientos reales** (Luis: «que no esté atravesando la pieza»). Cada pieza hace dos tramos:
  sale de la placa hasta su punto de entrada y luego hace su movimiento de montaje. El brazo se desliza
  hacia la pared, la cuña baja, el marco entra a 50° y cae a vertical, y la cuna entra a 60° y baja girando.
  Los ejes y ángulos los calcula `3d-models/montaje.py` a partir del `.scad`.
- **Estropajo realista**: salvauñas con espuma amarilla porosa y una capa verde de fibra, cantos redondeados.
- **Suavidad**: la rejilla conserva el píxel, pero los movimientos ya no van a saltos. Hay fundidos entre fases
  y al reiniciar. Regla para la marca: *a saltos* en la UI, *suave* en el movimiento 3D.

## 2026-11-17 · Barra de baño: de tres borradores a «Trazo»

- Luis pidió repensar el modelo entero: «creo que podemos mejorar mucho». Los tres
  borradores (hilo, carril, rama) se quedan como borradores y el diseño actual es
  **Trazo** (`3d-models/bathroom-trazo/`, con su `APRENDIZAJES.md`).
- **Código compartido**: un modelo no se enseña sin haberlo renderizado y mirado antes.
  `is_volume` solo dice que la malla está cerrada.
- **Código compartido**: la boca de un clip va al lado contrario de la carga.
- **Marco de los GLB**: Y arriba, a derechas y en metros. Para modelos pensados con
  «x derecha, y hacia ti, z arriba» se usa `export_glb()` de `3d-models/_bathroom_context.py`.
- **Realidad de Luis**: sigue el trabajo desde el móvil. La web solo se publica desde `main`,
  así que para verlo antes de fusionar hace falta otra vía (un artefacto de Claude sirvió).
- Las fotos del baño llegaron solo dentro de la conversación; faltan en `proceso/`.

## 2026-11-17 · La web: precio de la prueba bajo el precio del diseño

- Luis vio que al pasar a una pieza de prueba el precio de arriba no cambiaba. No quiere que
  cambie: quiere **el precio del diseño siempre arriba y, debajo, el de la prueba que se ve**,
  con su nombre.
- **Código compartido**: una prueba no es parte del precio del diseño; se enseña aparte.
- Cómo se marca: en `3d-models/objetos.json`, el modelo lleva `"prueba": "<ruta al STL>"`.
  `web.py` le calcula gramos y euros; `app.js` los pinta bajo el precio y en «pruebas antes
  de imprimir», dentro de detalles.

## 2026-11-17 · Regresión: una rama vieja publicó el visor antiguo encima de la web v2

- Qué pasó: Luis pidió poner en la web las fotos de El Secadero ya impreso. Claude trabajaba
  en `claude/3d-model-generation-IEA7l`, una rama que no se había actualizado desde `main`.
  Seguía con el `pages.yml` antiguo, que desplegaba desde cualquier rama `claude/**`, y con el
  visor v1 en `docs/`. Al hacer push, publicó el visor viejo encima de la web v2. Luis lo vio:
  «está la web vieja, no la nueva».
- Cómo se arregló: se relanzó el despliegue de `main` (`workflow_dispatch`) y la web v2 volvió
  en unos dos minutos. La rama se rehízo desde `main` y las fotos se añadieron con el sistema
  de la web v2 (`proceso/guardar.py` y `3d-models/objetos.json`).
- **Código compartido**: antes de tocar la web o hacer push, `git fetch` y mirar si `main` ha
  cambiado. Si ha cambiado, la rama se rehace desde `main` antes de seguir. Otras sesiones
  trabajan en paralelo y la web puede no ser la que la sesión recuerda.
- **Código compartido**: «he comprobado que la web carga» no basta. Hay que comprobar que es
  **la web que toca** (aquí, que siguiera siendo la v2), no solo que responde 200.
- Ninguna otra rama remota conserva el disparador antiguo (comprobado el 17 nov). Para que no
  pueda repetirse ni con una rama vieja, Luis puede limitar el entorno `github-pages` a `main`
  en los ajustes del repo (Settings → Environments → github-pages → Deployment branches).

## 2026-10-20 → 11-19 · Llavero ST26: impresión multicolor en la A1 (y un trabajo perdido)

Detalle del objeto en `llaveros/st26/APRENDIZAJES.md`; aquí, lo que vale para cualquier pieza.

- **Equipo de Luis**: Bambu Lab A1 (no la mini), boquilla 0,4 mm, AMS lite (4 filamentos), placa
  PEI texturizada. Se le entrega un proyecto `.3mf` de Bambu Studio con piezas, filamentos,
  colores y ajustes ya puestos (`llaveros/st26/fuente/make_3mf.py` + `bbl_profiles.py`).
- **Reglas de PLA para letras finas**: trazo mínimo ~0,9 mm (más fino sale en bolitas) y hueco
  mínimo 0,5 mm entre letras. Se engorda solo lo que no llega, por su esqueleto, para no
  perder detalles como el rombo de la S.
- **Color por dentro no es pared**: las capas de otro color en una zona que carga no cuentan
  para la resistencia (la unión entre colores en la misma capa es débil).
- **Primera capa**: nada de biseles por la cara de la cama en puntas estrechas; brim solo por
  fuera; pata de elefante a 0 si hay detalles a ras en la primera capa; placa lavada y sin
  corrientes de aire (la ventana abierta combó varios llaveros).
- **El brim sale del color de menos área**: Bambu hace el brim con el primer filamento de la
  primera capa y por defecto empieza por el de menos área. Se fija el orden en la placa
  (`first_layer_print_sequence`).
- **Relleno por zonas**: un modificador (pieza invisible) cambia el relleno solo dentro de su
  volumen: 70 % en el cuerpo para que pese, 100 % en cuello y tapón, que es donde se tira.
- **Coste multicolor**: la purga y la torre pesan más que la pieza (52 % en un llavero suelto).
  Imprimir en tandas reparte la purga: en la A1 caben hasta 28 de estos llaveros; Luis fijó 16.
- **Códigos compartidos**: «tirón» = fuerza al sacar las llaves del bolsillo (2–10 N normal,
  20–50 N enganchón); «inclinación de la anilla» = ángulo que deja el agujero a un alambre de
  1,5 mm (una llave típica, ~46°); «traspaso» = letras de detrás con la misma forma que las de
  delante, que se ven en espejo como si atravesaran la pieza.

### Por qué no se veía en la web (19 nov)

- **Se perdió trabajo sin subir.** GitHub rechazó la subida (403) y la sesión se quedó parada dos
  días. El contenedor se renovó y se llevó los commits locales, los scripts y las imágenes subidas.
  Se rehízo desde lo que había quedado fuera: las siluetas guardadas en el artefacto, el texto de
  los aprendizajes y la imagen del logo, que Luis volvió a subir.
- **Código compartido**: se sube cada paso en cuanto está hecho y comprobado. Si la subida falla,
  se avisa a Luis en el momento, porque lo que está solo en el contenedor puede desaparecer.
- **La web solo se publica desde `main`.** Lo que está en una rama `claude/**` (aquí, PR #6) no se
  ve en la web hasta que se fusiona. Para verlo antes: `python3 -m http.server -d docs`.
- **El visor mira las piezas tumbadas de frente.** Una pieza larga orientada hacia el fondo se ve
  de punta. Para la web se exporta una vista girada (`_vista.stl`), sin tocar las piezas de imprimir.

## 2026-11-20 · Barra de baño: las pruebas mandan sobre las fotos

- Las dos pruebas impresas encajan, pero una queda a 6 mm de la placa y la otra a 2. Desde
  las fotos se había supuesto 3,5 mm en las dos. **Código compartido**: una medida estimada
  de una foto se da por buena solo cuando la confirma una pieza impresa.
- Luis decide con la pieza en la mano y lo dice en milímetros: «sumarle esos 4 milímetros
  con un relleno por detrás».
- **Realidad de Luis**: quiere ver el objeto en su sitio antes de imprimirlo. Sirve colocar
  el modelo sobre sus propias fotos, sacando la cámara de un rectángulo conocido de la foto.
- Estética de la barra: gris claro y naranja, «rollito Braun Dieter Rams».
- Fotos con reflejos o espejo: se recorta o se difumina a la persona antes de publicarlas.

## 2026-11-20 · Barra de baño: contarlo de palabra antes de diseñar

- Luis pidió oír primero cómo sería cada enganche. Corrigió dos cosas que el modelo no
  habría dejado ver a tiempo: la **usabilidad** (objetos de uso diario, con una mano) y la
  **estética** (nada encima de la placa del grifo). **Código compartido**: antes de un
  rediseño, contarlo de palabra y esperar.
- **Código compartido**: lo pesado, cerca de los apoyos; y se calculan todas las
  combinaciones de «puesto / quitado», no solo «todo puesto». El peor caso es quitar un lado.
- Para enseñar un cálculo sirve una página donde Luis pone y quita cada objeto y ve cambiar
  las fuerzas (artefacto «Trazo en uso»).
- Los pesos los da Luis con la báscula; los tamaños sacados de una foto son estimaciones y
  se dicen como tales.

## 2026-11-20 · Lección: qué son los N, los MPa y el margen

Luis: «no sé qué son estas cifras». Antes de dar un número, decir qué mide y traducirlo a
algo que se pueda sopesar. **Código compartido**: las fuerzas se dan también en gramos.

- **N (newton)**: unidad de fuerza. Regla de casa: **100 g pesan 1 N**. La colonia (370 g)
  tira con 3,6 N; todo lo de la barra (1.050 g), con 10 N. Un lazo que aguanta 24 N es como
  colgarle 2,4 kg tirando hacia arriba.
- **Apoya / tiran**: la barra es un balancín con dos apoyos, los lazos. Con los dos lados
  cargados, los dos lazos apoyan sobre el grifo y no pueden fallar. Si se vacía un lado, el
  otro hace palanca y quiere levantar el lazo lejano: de ese tiran, y solo lo sujeta su clic.
- **MPa (megapascal)**: tensión, la fuerza repartida por dentro del material.
  **1 MPa = 10 kg sobre 1 cm²**. El PLA rompe hacia los 50 MPa; a 15 aguanta años sin
  ceder, y ese es el tope que se usa. La barra trabaja a 1,8 en su peor caso.
- **Margen ×**: cuántas veces más aguanta de lo que se le pide. Por debajo de ×1 falla; en
  una pieza de plástico de uso diario se busca ×2 o más.
- **Flecha (mm)**: cuánto baja la punta con lo que tiene colgado. El PLA cede con los años
  y puede llegar al doble.

## 2026-11-20 · La web: simulación de cargas dentro del modelo

- Luis no quiere una página aparte con scroll: quiere la simulación **en la misma pantalla
  que el modelo**, con los mandos alrededor, «como el velocímetro y los controles de un coche».
- **Código compartido** (disposición): tablero arriba (viga + un dial por apoyo), objetos de
  cada lado a su lado de la pantalla, «i» abajo a la izquierda con la lección de las cifras.
  En móvil estrecho, los objetos van en una tira deslizable.
- Cómo se activa: en `3d-models/objetos.json`, el modelo lleva
  `"simulacion": "<ruta a cargas.json>"`; el GLB nombra cada objeto `obj_<id>_<n>`.
  El código está en `docs/sim.js`.
- El primer artefacto de Claude sirvió para acordar el contenido; la web es donde se queda.

## 2026-11-20 · La web: luz, sombras y la pieza en su sitio

- **Lo que pidió Luis** (mirando los cajones de la isla): «me faltaría ver más sombras… y poder colocarlo en
  lo que sería la estantería, pero como STL, no como una foto… si no, veo una pieza blanca que no se
  entiende dónde se va a encajar».
- **Luz del visor**: `docs/luz-visor.hdr` (lo escribe `3d-models/luz_visor.py`). Sustituye al entorno
  «neutral» de `<model-viewer>`, que ilumina igual desde todos lados y aplana las piezas claras. Es un
  estudio de tres luces: principal arriba a la izquierda, relleno a la derecha y contraluz. Vale para todos
  los objetos. En `app.js`: `environment-image`, `exposure="0.9"`, `tone-mapping="neutral"` y sombra en el suelo.
- **Sombras de verdad**: `<model-viewer>` solo pinta una sombra en el suelo, que sobre el fondo oscuro de
  LG Señal casi no se ve. No calcula la sombra de una pieza sobre otra. Cuando hace falta (una pieza dentro
  de un mueble), la sombra se calcula antes y viaja en el color de los vértices del GLB. Receta en
  `cajones-isla/conceptos/escenas.py`.
- **Vistas con encuadre**: en `3d-models/objetos.json`, una vista de `modelos` admite `orbita`
  (`camera-orbit`, p. ej. `"32deg 76deg 1.5m"`) y `objetivo` (`camera-target`, en metros y en el marco del
  GLB). Sin ellos, el encuadre de siempre. Con encuadre propio la cámara puede acercarse hasta 25 cm.
- **Trampa de `<model-viewer>`**: si solo se le cambia el `src`, conserva el ángulo de la vista anterior y
  no recalcula bien la distancia. Por eso `app.js` crea un visor nuevo en cada cambio de vista.
- **Códigos**: *vista* o *posición* = cada botón de abajo a la derecha; *escena* = una vista con contexto
  (la pieza y lo que la rodea); *encuadre* = desde dónde mira la cámara al abrir una vista.
- **Orden de las vistas**: primero la pieza en su sitio, después la pieza suelta.

## 2026-11-20 · La web: todo lo que rodea al modelo se puede plegar

- Luis quiere poder dejar la pantalla limpia. **Código compartido**: cualquier panel que
  rodee al modelo se pliega, y plegado sigue diciendo lo esencial en poco sitio.
- En la simulación: el tablero se pliega en dos barras de progreso (una por lazo) con el
  veredicto entre las dos; cada lista de objetos, en una pestaña lateral con «3/4».
  El estado se recuerda mientras dura la visita.

## 2026-11-20 · Barra de baño: quitar material sin perder resistencia

- Petición de Luis: bandejas que no sean opacas, con menos material y la misma resistencia.
- Una pieza que trabaja a flexión aguanta según su **módulo resistente (W)**, no según su peso.
  W crece con el cuadrado del fondo de la sección: doblar el fondo vale por cuatro de ancho.
- Por eso unos nervios estrechos y hondos sustituyen a una lámina ancha y fina con menos plástico.
- Abrir ventanas en una lámina fina, sin más, sí pierde resistencia: queda menos ancho y el mismo fondo.
- Engrosar toda la lámina y abrirla tampoco ahorra: las zonas macizas crecen con el grosor.
- Al cambiar la forma cambia también la carga: el bote quedó 5 mm más afuera y la palanca subió un 24 %.
  Hay que recalcular la tensión, no solo comparar secciones.
- Resultado en las bandejas colgadas: 18–20 % menos de peso, misma tensión y el triple de rigidez.
- Código compartido: «nervio» es la tira honda que carga; «travesaño», la que une nervios;
  «alma», la diagonal del codo; «lomo», la U que cabalga sobre la línea.
- Los radios de LG Casa se llevan a la pieza por proporción (canto 2, esquina 4, encuentro 6,
  doblez a 4 veces el grosor). Detalle en `3d-models/bathroom-trazo/APRENDIZAJES.md`.

## 2026-11-21 · Electrónica: cómo habla un chip con el ordenador (botón Claude)

- Primer objeto con electrónica: un botón impreso cuya palanca pulsa el BOOT de un ESP32-C3 Super Mini.
- El ESP32-C3 **no puede ser teclado USB**: su USB es un puerto serie fijo. Teclado USB (HID) lo dan
  el ESP32-S2/S3, el RP2040 o el ATmega32U4.
- Tres caminos: teclado USB, teclado Bluetooth, o serie + programa en el ordenador. Solo el
  tercero deja que el botón actúe según lo que pasa en la pantalla.
- En estas placas, **RST no es un botón programable**: reinicia el chip. BOOT (GPIO9) sí.
- Códigos: «palanca», «serie», «HID», «BOOT/RST». Detalle en `fidgets/boton-claude/APRENDIZAJES.md`.
- Reparto: la placa solo dice «pulsado» y «soltado»; el Mac mide el tiempo y decide (toque = traer Claude
  o aceptar; larga = F18 para dictar). Cambiar un gesto no obliga a recargar la placa.
- Una funda que aloja una placa con conector debe acabar donde acaba la placa: el cuerpo del cable
  es más alto que el hueco interior.
- Si la pieza entera pesa 2 g, ella misma es la prueba de encaje.

## 2026-11-21 · Botón Claude en dos piezas: separar lo que puede fallar

- Luis quiere **modular lo incierto**: si una parte depende de medidas dudosas (la placa), va en una
  pieza pequeña y barata de repetir, y lo demás se conserva.
- **Código compartido**: «muescas» = marcas impresas en la pieza para leer el error contra el objeto
  real; «galga» = pieza suelta que mide. La pieza de prueba no solo dice «encaja o no»: dice cuánto falla.
- «La Guarida» en un objeto = sus radios (LG Casa) y su marca, **el arco**. El SVG oficial está en el
  artefacto LG Casa (grupo Logos: `arco-menta`, `arco-tinta`, `arco-bosque`); se copia de ahí, no se dibuja.
- Una marca puede ser parte que trabaja: en el botón, el arco es el corte que suelta la palanca.
- Una cara que se imprime sobre la placa no admite canto redondeado ni relieve saliente: solo hundido o a ras.

## 2026-11-21 · Visor: encuadre propio en piezas pequeñas

- Una vista con `orbita` y sin `objetivo` hacía desaparecer el botón (3 cm): el visor limitaba el
  acercamiento a 25 cm, pensado para escenas con mueble. Ahora ese límite solo se aplica si la vista
  trae `objetivo` (escena con contexto).
- Código: una pieza suelta puede llevar solo `orbita` (desde dónde se mira); una escena lleva las dos.
- El botón se enseña desde arriba (`25deg 28deg`): de frente no se veían ni el arco ni las muescas.

## 2026-11-21 · La web enseña: lecciones de tres minutos

- Luis quiere **asimilar** electrónica y modelado, no solo recibir piezas. La web lleva, bajo los
  objetos, lecciones de 3 minutos en tres módulos: electrónica, modelado y combinado.
- **Código compartido**: una *lección* = *apertura* (una pregunta), varias *lecturas* (una idea por
  pantalla) y un *recap*. Una lectura puede llevar una *clave*: la frase que hay que recordar.
- Fuente: `3d-models/lecciones.json`. Las siete primeras salen del botón Claude y de los aprendizajes
  de impresión. Lo que se explique a Luis y sirva para más de un objeto, se convierte en lección.
- Datos que hay que comprobar con el fabricante antes de fiarse: temperaturas de soldadura (dependen
  del estaño) y corriente máxima por pin (depende del chip).

## 2026-11-30 · Stick: cerrar sin tornillos

- Los tornillos M3 roscados directamente en un piloto impreso se clavan (prototipo de la YOLOKey).
  Luis quiere **los mínimos tornillos posibles** y encajes que se puedan abrir.
- **Código compartido**: *cierre deslizante* = ganchos rígidos a 45° + una **lengüeta** que flexa en
  el plano de las capas y traba. Los ganchos aguantan, la lengüeta solo impide volver atrás; así la
  única pieza que flexa se calcula sola (deformación = 1,5·grosor·flecha/largo²).
- **Código compartido**: *simular el montaje* = mover la pieza por su recorrido (bajar, deslizar) y
  medir el volumen común en cada paso. Lo mismo vale para los **cables**: se modelan como tubos.
- Para imprimir por colores sin purgas: un 3MF con **una placa por color**
  (`3d-models/stick-3-botones/placa_a1.py`).

## 2026-11-30 · Un solo intento: calcular lo que no se va a probar

- Luis: «Voy a hacer solo un intento». Entonces cada holgura dice de dónde sale (impresión real o sin
  validar, del lado holgado) y se imprimen repuestos de la pieza más frágil.
- **Código compartido**: *FEM* (elementos finitos) = trocear la pieza y calcular tensiones en todas
  partes. Hace falta cuando la fórmula de mano no representa la pieza: el cálculo de torsión «de
  perfil abierto» daba FS 1,0 y el FEM, con los extremos macizos, FS 5,6.
- Un **tope** que recibe el golpe antes que la pieza frágil vale más que engordarla, pero su holgura
  manda: se diseña 0,1 «antes» para que la dispersión de la impresora caiga del lado seguro.
- **Leer los avisos del laminador**: «floating regions» destapó un poste de tecla cortado que pasaba
  las comprobaciones de malla. Ahora se comprueba que llega entero.
- **Un 3MF se prueba abriéndolo en la aplicación.** Laminar por línea de comandos tragaba unos ajustes
  que Bambu Studio 2.9 rechaza («Invalid configuration file») y abría las placas vacías. Exige
  `filament_self_index`, `filament_map` y `flush_multiplier` como lista, sin `different_settings_to_system`.
- Un `generate_stl.py` en CadQuery necesita `cadquery` en `pages.yml`.

## 2026-12-29 · Las camas de la A1: agarrar en caliente, soltar en frío

- Guía ilustrada para Luis: <https://claude.ai/artifact/1up82MPbMGyDkLK7PQ7Y6q>. Datos de la wiki de Bambu
  Lab leídos a través del buscador (la web no deja abrir las páginas); precios sin comprobar.
- **La placa de Luis (PEI texturizada) vale para PLA, PETG y TPU sin pegamento.** Rangos de Bambu: PLA
  45–65 °C, PETG 60–80 °C, TPU 35–45 °C. Sus proyectos usan 65 °C (PLA) y 70 °C (PETG).
- **Elegir la placa en Bambu Studio no es un detalle**: cambia la temperatura, y con la texturizada la A1
  baja la boquilla 0,04 mm más. Un 3MF sin ajustes obliga a elegirla a mano, así que conviene entregarlos
  con placa, material y brim puestos.
- **Código compartido**: *apoyo* = mm² de plástico que tocan la cama. Pieza alta con poco apoyo → brim de
  8–10 mm, porque en la A1 la cama se mueve y la pieza se balancea.
- **Lavar con lavavajillas, no con acetona** (daña el PEI); el alcohol puede extender la grasa.
- En PETG el pegamento sirve para **separar**; en TPU sobre PEI texturizada no se usa, pega aún más.
- Otras placas: *Dual-Texture* (texturizada y lisa) para caras vistas lisas; *SuperTack* para mucho PLA a
  45 °C, nunca con TPU.
