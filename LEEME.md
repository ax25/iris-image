# IRIS IMAGE

Diseñar, emitir y recibir imágenes por radio, al estilo de la SSTV. Es un experimento de EA3GNU. Para instalarlo, descarga el instalador de la [última versión](https://github.com/ax25/iris-image/releases/latest); después se actualiza solo. La ventana está en inglés. English: [README.md](README.md).

## Antes de usarla
En **Settings**: tu indicativo, de dónde llega el audio del receptor (**Receive audio from**), a dónde va el de emisión (**Transmit audio to**) y cómo se pasa a transmitir (**Transmit control**):

| Método | Para | Lee frecuencia y modo |
|---|---|---|
| TCI | Thetis, ExpertSDR | sí |
| CAT, Kenwood commands | Kenwood, Elecraft y Thetis (`127.0.0.1:13013` o un COM) | sí |
| Hamlib (rigctld) | la mayoría de Icom, Yaesu y otras; hay que arrancar `rigctld` antes | sí |
| Serial line | interfaces con PTT por RTS o DTR | no |
| VOX or manual | cualquiera: solo pone el sonido | no |

El plan de bandas solo se comprueba si la radio informa de su frecuencia, y es el de IARU Región 1; fuera de ella se puede apagar. En la radio: USB, filtro de emisión de 250 a 2750 Hz, sin compresor ni ecualizador. Con VOX, cualquier otro sonido que Windows mande a ese dispositivo también se emite.

### Con Thetis y un solo cable virtual
Hacer un perfil de TX nuevo **antes** de cambiar nada (Thetis guarda los cambios en el perfil activo). En él: VAC1 con entrada `CABLE Output` y salida `CABLE Input`, ganancia de TX 0, sin EQ, CFC ni Phase Rotator, filtro 250-2750, MON apagado. Quedarse en USB: DIGU carga otro perfil. Para volver a fonía, elegir el perfil de siempre.

## La pantalla
Arriba, dos modos: **Receive** y **Transmit**. La radio escucha siempre, también al leer una grabación; la única pausa es mientras emites. Si estaba entrando una imagen, se guarda lo que haya llegado. **El botón naranja, el único que emite, solo está en Transmit.** Junto al nombre se ve lo que hace la radio (`RX 14230.0 USB`) o, en naranja, lo que falla. Al emitir, toda la barra se pone roja, con lo que falta y **Stop**.

### El botón Receive
Se enciende en azul en cuanto entra algo, estés donde estés: **Signal detected**, luego quién llama a quién, y se va llenando con los segundos que faltan. No cambia de pantalla si estás diseñando o mirando otra cosa: al pulsarlo se ve en directo, y si no, al acabar queda un número con lo que falta por mirar. Con la ventana detrás o minimizada parpadea en la barra de tareas. No suena nada, para que no se cuele en el audio que se emite. Solo con el contorno: estás mirando algo guardado, y al pulsarlo vuelves al directo.

### Receive
Sin nada elegido, el iris enseña el sonido en directo: cada ángulo es una frecuencia (arriba, 0 Hz; abajo, 3000 Hz) y el sonido sale de la pupila hacia fuera. Lo fuerte se ve ámbar.

Al llegar una emisión pone **Signal detected**: a veces ya con la melodía del comienzo, y si no, cuando la imagen lleva unos segundos. Cuando se lee la cabecera salen quién emite, si llama CQ o a quién se dirige, distancia y rumbo, y la imagen se abre desde la pupila y se va aclarando. Si no se consigue leer, avisa de que era demasiado débil. **Open recording** busca imágenes en una grabación de hasta 30 minutos: WAV, MP3, M4A, OGG o FLAC.

### El registro
Lo más nuevo, abajo. Verde: llaman CQ. Rojo: va dirigido a ti. Amarillo: es tuyo. Sin color: entre otras estaciones, o destinatario desconocido. El número grande es la SNR con que lo recibiste; en lo que envías tú, la SNR con que dicen haberte recibido, si llega un informe. RPT, AGN y HD son mensajes cortos, sin foto.

Un clic en una línea sirve **para mirar**: la imagen y sus datos. Para contestar hay tres botones, y los tres pasan a Transmit sin emitir nada:
- **Reply with a picture**: tu diseño, con el destinatario y el informe puestos y la imagen que te ha enviado, en pequeño, en una esquina: «así te he recibido».
- **Report only** y **Ask to repeat**: mensaje corto de unos 7 s, sin foto. Es una frase con los datos que se pueden cambiar. **Cancel** vuelve a la línea.

Si piden repetir una imagen tuya, el botón principal la prepara idéntica y con su mismo número, para que la puedan sumar. En lo que envías tú, **Send again** y **Edit a copy**. **Remove** aparta la línea en `galeria/deleted`, dentro de la carpeta de datos.

**Clear** vacía el listado sin borrar nada y **Show older** lo recupera entero. Lo que no se ve sigue contando para sumar repeticiones.

### Transmit
Lo que se ve es exactamente lo que se emite. Abajo a la derecha: a quién (**Call CQ** vuelve a poner CQ), **IRIS-30s** o **IRIS-60s**, y el botón naranja con lo que durará todo.
- **Change photo**: también vale arrastrar o pegar una foto. **Crop**: encuadre, giro y espejo, o un fondo de color.
- **Text**: 20 estilos; cada texto es una capa. Las esquinas cambian el tamaño, los lados el ancho y el punto naranja lo gira. **Fit** lo hace tan grande como quepa. **Your call**, **Their call**, **Locator** y **Report** insertan un dato que se actualiza solo. Al contestar, un texto que empieza por CQ se ve con el indicativo del otro («CQ EA3GNU» pasa a «F4XYZ DE EA3GNU»); si se alarga demasiado, se aparta del borde o encoge. El diseño guarda el CQ, y con **Call CQ** vuelve igual. Un CQ en medio de una frase no se toca.
- **Effects**: 17 efectos, luz, color y extras. **Frame**: marcos. **Templates**: plantillas y tus diseños (**Save this design**).
- **Their picture** (solo al contestar): la imagen del corresponsal. Cuatro esquinas, tamaño (de serie, 1/4 del ancho) y borde; también se arrastra, se estira por las esquinas o se quita. Se pone sola donde menos texto tape. No se guarda dentro de los diseños, y **Call CQ** la quita.
- Teclas: Ctrl+Z y Ctrl+Y, Ctrl+D duplica, Supr borra, flechas mueven (con Mayús, de 10 en 10). Alt al arrastrar evita que se pegue al centro.

Nombre, locator y potencia viajan con la imagen y se escriben una vez, en **Settings**. No emite si la radio no contesta, ya transmite, está en CW o FM, o la frecuencia queda fuera de los segmentos de 2,7 kHz del plan elegido.

### Al cerrar
Todo se guarda según cambia: diseño, foto original, línea elegida, respuesta a medias, campos, y sitio y tamaño de la ventana. Al abrir vuelve igual. Lo que no se conserva es la lista de Undo.

## Versión y actualizaciones
Arriba a la derecha se ve siempre la versión en uso; al pulsarla se abre el About. Al arrancar y cada seis horas el programa pregunta a GitHub por la última versión, sin enviar ningún dato de la estación. Si hay una nueva, la descarga, comprueba su SHA-256 y el botón se pone verde: se instala al cerrar el programa, o al momento con **Restart and update**. Ajustes, registro y diseños se conservan. Se puede apagar en el About. Si falla dos veces, deja de intentarlo y ofrece la página de descarga. Desde el código fuente no se actualiza.

Para publicar una versión nueva: sus novedades en `CHANGELOG.md` y `python instalador/publica.py 0.2.1`.

## Repeticiones
Si llega otra vez la misma imagen del mismo indicativo en las últimas 24 h (máximo, las 12 recepciones más recientes), el receptor la suma solo con las anteriores y lo indica: «Sum of 2 receptions of this picture». No importa que una dure 30 s y otra 60. Para que sea la misma, al repetir no hay que mover ni retocar nada de la foto. Reproducir dos veces la misma grabación no suma, y tampoco se suman una emisión de la 0.1.0 y otra de una versión posterior. Cada recepción se guarda en `galeria` con un `.npz`; quitar una imagen la saca también de las sumas.

## Formatos de la señal
Desde la 0.2.0 se emite en el formato 1, que aprovecha las celdas que antes salían vacías y da más detalle, sobre todo con buena señal. También se lee el formato 0, el de la 0.1.0. Al revés no: la 0.1.0 no puede leer lo nuevo, así que conviene que las dos estaciones actualicen. Detalles en [docs/SIGNAL_FORMAT.md](docs/SIGNAL_FORMAT.md).

## Archivos
Los datos (ajustes, imágenes, `estado.*` lo último abierto y `disenos/`) están en `%LOCALAPPDATA%\IRIS IMAGE` si el programa está instalado, y en `datos/` si se abre desde el código fuente. La variable `IRIS_IMAGE_DATA` permite usar otra carpeta.

El código, por carpetas; todo se ejecuta desde la raíz:

| Carpeta | Qué hay |
|---|---|
| `app.pyw` y `web/` | la ventana: `app.js` registro y respuestas, `editor.js` editor, `efectos.js` estilos, efectos y marcos |
| `iris/` | el programa: `modem.py`, `ficha.py`, `aviso.py`, `peticion.py` y `limpieza.py`, la señal; `motor.py`, sonido, receptor, emisor y galería; `equipo.py`, control de la radio; `actualiza.py` y `version.py`, las versiones |
| `pruebas/` | `python -m pruebas.prueba_app` lo prueba todo con radios falsas, sin emitir; con `ventana` abre la interfaz en el navegador |
| `simulacion/` | canales de HF simulados y comparación con Martin M1: `python -m simulacion.compara 60` |
| `instalador/` | cómo se fabrica y se publica |
| `docs/` | guía de uso, formato de la señal y cómo publicar, en inglés |
