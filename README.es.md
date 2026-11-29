<p align="center"><img src="assets/icon.svg" width="96" height="96" alt="badge-shelf"></p>

<h1 align="center">badge-shelf</h1>

<p align="center">Convierte tus repositorios de GitHub en una estantería ordenada de insignias SVG de dos partes para el README de tu perfil.</p>

[English](README.md) · [Français](README.fr.md) · **Español** · [Deutsch](README.de.md) · [Türkçe](README.tr.md)

![El editor de badge-shelf](assets/screenshots/editor.png)

## Qué es

badge-shelf es una pequeña herramienta de línea de comandos con un editor web local. Lee los repositorios públicos de un usuario de GitHub, encuentra un icono para cada uno y crea una insignia por proyecto: una etiqueta oscura con el icono y el nombre del proyecto, y un mensaje claro con unas pocas palabras. Obtienes archivos SVG independientes y un fragmento listo para pegar en tu README, agrupado en secciones, con un banner opcional arriba.

Está escrito en Python, sin dependencias obligatorias. El texto se mide con una tabla de anchos de Verdana Bold incluida, así que no hace falta ningún archivo de fuente y las insignias se ven igual en todas partes.

## Por qué existe

Un perfil de GitHub con muchos repositorios se convierte pronto en un muro de tarjetas fijadas o en una larga lista de viñetas. Los servicios genéricos de insignias dibujan una etiqueta y un mensaje, pero no el icono de tu proyecto, y acabas editando a mano decenas de URL. badge-shelf nació como un script puntual para una sola página de perfil. Ahora es una herramienta reutilizable para que cualquiera pueda montar la misma estantería en pocos minutos.

## Qué hace

- **Scan**: lista los repositorios públicos de un usuario con la API REST de GitHub (una llamada por cada 100 repositorios), omite por defecto los forks, los repositorios archivados y el repositorio del perfil, y busca un icono en los lugares habituales (`assets/icon.svg`, `icon.png`, `logo.svg`, `build/icon.png`, `docs/logo.png`, ...) y después en la primera imagen del README. Los repositorios sin icono reciben un monograma generado. Propone una etiqueta (el nombre del repositorio embellecido) y un mensaje corto (sacado de la descripción) y escribe una configuración JSON.
- **Build**: escribe `assets/badges/<id>.svg` para cada insignia activa, un `assets/banner.svg` opcional, `snippet.md` para tu README y `preview.html` para comprobar el resultado sobre fondo oscuro y claro.
- **Edición**: `badge-shelf ui` abre un editor local en tu navegador. Reordena las insignias arrastrando y soltando o con flechas, muévelas entre grupos, renombra grupos, edita etiquetas y mensajes, activa o desactiva insignias, cambia el tema y mira una vista previa en vivo sobre fondo oscuro y claro. Guarda, genera los archivos o descárgalo todo en un zip.
- **Temas**: cinco temas de color incluidos (`shelf`, `ocean`, `ember`, `forest`, `paper`), un tema por insignia si lo quieres y colores propios en la configuración.
- **Actualización en el sitio**: `--readme` sustituye el bloque entre `<!-- badge-shelf:start -->` y `<!-- badge-shelf:end -->` en un README existente.

## Para qué sirve

- Un README de perfil que muestra todos tus proyectos de un vistazo, cada uno con su propio icono.
- Páginas de organización, portafolios o un índice de proyectos en cualquier archivo Markdown que muestre imágenes HTML.
- Mantener esa página al día: vuelve a escanear, conserva tus cambios en la configuración y vuelve a generar.

## Instalación

Necesitas Python 3.10 o posterior.

```sh
pip install git+https://github.com/blgymtr/badge-shelf
```

o desde un clon:

```sh
git clone https://github.com/blgymtr/badge-shelf
cd badge-shelf
pip install .
```

Opcional: `pip install pillow` permite a badge-shelf reducir los iconos PNG grandes a 64 px antes de incrustarlos. Sin Pillow, los iconos rasterizados grandes se incrustan tal cual y aparece un aviso.

## Uso

```sh
# 1. Escanear tus repositorios públicos en badge-shelf.json (+ icons/ al lado)
badge-shelf scan your-name

# 2. Editarlo en el navegador (http://127.0.0.1:8765, solo local)
badge-shelf ui

# 3. Generar los archivos
badge-shelf build              # escribe out/assets/... + out/snippet.md + out/preview.html
```

Copia la carpeta `assets` de `out/` en tu repositorio de perfil (el que se llama como tu usuario) y pega `snippet.md` en su README, o deja que badge-shelf actualice el README:

```sh
badge-shelf build --out ../your-name --assets-only --readme ../your-name/README.md
```

Cada build también borra los archivos `.svg` de `assets/badges/` que ya no están en la configuración, así que esa carpeta debe pertenecer a badge-shelf.

Más opciones:

| Comando | Qué hace |
| --- | --- |
| `badge-shelf scan USER -o shelf.json` | escribir la configuración en otro archivo |
| `badge-shelf scan USER --group-by language` | un grupo por lenguaje (`topic` también funciona) |
| `badge-shelf scan USER --include-forks --include-archived` | incluir también forks y repositorios archivados |
| `badge-shelf scan USER --no-icons` | no buscar iconos, usar monogramas |
| `badge-shelf build --theme ocean` | generar con otro tema sin tocar la configuración |
| `badge-shelf build --zip shelf.zip` | escribir un zip en lugar de una carpeta |
| `badge-shelf build --print` | mostrar también el fragmento |
| `badge-shelf build --assets-only` | escribir solo la carpeta de recursos, sin `snippet.md` ni `preview.html` |
| `badge-shelf ui --port 9000 --no-browser` | elegir el puerto, no abrir el navegador |
| `badge-shelf themes` | listar los temas incluidos |

Define `GITHUB_TOKEN` si llegas al límite de la API (60 peticiones por hora sin token). El escaneo solo lee datos públicos.

## Formato de configuración

`badge-shelf.json` es JSON simple, pensado para editarse a mano o en el editor:

```json
{
  "version": 1,
  "user": "your-name",
  "theme": "shelf",
  "uppercase": true,
  "rounded": false,
  "style": "html",
  "asset_dir": "assets",
  "banner": { "enabled": true, "title": "your-name", "tagline": "small tools · games" },
  "intro": "",
  "outro": "",
  "groups": [
    {
      "title": "Apps and tools",
      "badges": [
        {
          "id": "pixel-forge",
          "label": "Pixel Forge",
          "message": "sprite editor",
          "url": "https://github.com/your-name/pixel-forge",
          "icon": "icons/pixel-forge.svg",
          "enabled": true
        }
      ]
    }
  ]
}
```

| Campo | Significado |
| --- | --- |
| `theme` | un nombre de tema, o `{"base": "ocean", "label_bg": "#0b2540", ...}` para cambiar colores (`label_bg`, `label_fg`, `message_bg`, `message_fg`, `banner_bg1`, `banner_bg2`, `banner_fg`, `banner_sub`, `accent1`, `accent2`) |
| `uppercase` | escribir etiqueta y mensaje en mayúsculas (el aspecto clásico) |
| `rounded` | esquinas redondeadas |
| `style` | `html` (filas de `<a><img></a>`, como en la captura) o `markdown` (`[![alt](src)](url)`) |
| `asset_dir` | carpeta de las insignias y del banner, usada en las rutas del fragmento |
| `intro`, `outro` | Markdown que va encima y debajo de la estantería |
| `badges[].id` | nombre de archivo de la insignia (`a-z`, `0-9`, `.`, `_`, `-`) |
| `badges[].icon` | una ruta relativa a la configuración (`icons/x.png`), `monogram`, `none` o una URL `https://` |
| `badges[].theme` | tema opcional solo para esta insignia |
| `badges[].enabled` | `false` mantiene la insignia en la configuración pero la deja fuera de la estantería |

Hay un ejemplo completo en [`examples/demo.json`](examples/demo.json).

## Capturas

![Editor](assets/screenshots/editor.png)
*El editor con un perfil real: 30 repositorios encontrados por `scan`, agrupados a mano, vista previa en vivo a la derecha.*

![Editor con la configuración de ejemplo](assets/screenshots/editor-demo.png)
*La configuración de ejemplo con el tema `ocean` y esquinas redondeadas, sobre fondo oscuro y claro.*

![Resultado del build](assets/screenshots/output.png)
*`preview.html` generado por `badge-shelf build`: banner, grupos e insignias tal como se ven en GitHub en modo oscuro y claro.*

![Temas](assets/screenshots/themes.png)
*Los cinco temas incluidos sobre páginas oscuras y claras.*

## Cómo podría mejorar

- Escanear desde el editor y volver a escanear sin perder los cambios hechos a mano (fusionar repositorios nuevos en una configuración existente).
- Una GitHub Action que regenere la estantería de forma periódica y suba el resultado al repositorio del perfil.
- Elegir iconos en el editor: subir un archivo, escoger entre todas las imágenes del repositorio o recortar una captura.
- Mostrar estrellas, la última versión o la última actualización como tercera parte opcional de la insignia.
- Más temas, degradados y un creador de temas con comprobación de contraste.
- Tablas de anchos para otras fuentes, para no depender de Verdana.
- Soporte para GitLab, Codeberg y otras forjas.

## Seguridad

El editor solo escucha en `127.0.0.1`, comprueba la cabecera `Host`, exige un token aleatorio distinto en cada ejecución para cada llamada a la API y solo sirve sus propios archivos. Los builds solo escriben dentro de la carpeta de salida, y las rutas de iconos de la configuración no pueden salir de la carpeta de la configuración. Todo el texto del usuario se escapa en SVG y HTML.

## Desarrollo

```sh
python -m unittest            # no necesita red, las llamadas a GitHub están simuladas
python tools/make_width_table.py path/to/verdanab.ttf   # regenerar la tabla de anchos (requiere Pillow + fontTools)
```

## Licencia

[MIT](LICENSE) © blgymtr
