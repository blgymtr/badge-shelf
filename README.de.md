<p align="center"><img src="assets/icon.svg" width="96" height="96" alt="badge-shelf"></p>

<h1 align="center">badge-shelf</h1>

<p align="center">Macht aus deinen GitHub-Repositories ein aufgeräumtes Regal aus zweiteiligen SVG-Badges für dein Profil-README.</p>

[English](README.md) · [Français](README.fr.md) · [Español](README.es.md) · **Deutsch** · [Türkçe](README.tr.md)

![Der badge-shelf-Editor](assets/screenshots/editor.png)

## Was es ist

badge-shelf ist ein kleines Kommandozeilenwerkzeug mit einem lokalen Web-Editor. Es liest die öffentlichen Repositories eines GitHub-Nutzers, findet zu jedem ein Icon und baut ein Badge pro Projekt: ein dunkles Label mit dem Icon und dem Namen des Projekts und eine helle Nachricht mit ein paar Worten dazu. Heraus kommen eigenständige SVG-Dateien und ein fertiger README-Abschnitt zum Einfügen, in Gruppen gegliedert und auf Wunsch mit einem Banner darüber.

Es ist in Python geschrieben und hat keine Pflichtabhängigkeiten. Text wird mit einer mitgelieferten Breitentabelle für Verdana Bold vermessen, daher braucht es keine Schriftdatei, und die Badges sehen überall gleich aus.

## Warum es das gibt

Ein GitHub-Profil mit vielen Repositories wird schnell zu einer Wand aus angepinnten Karten oder zu einer langen Aufzählung. Allgemeine Badge-Dienste zeichnen ein Label und eine Nachricht, aber nicht das Icon deines Projekts, und am Ende bearbeitet man Dutzende URLs von Hand. badge-shelf begann als einmaliges Skript für eine einzige Profilseite. Jetzt ist es ein wiederverwendbares Werkzeug, mit dem jeder dasselbe Regal in wenigen Minuten bauen kann.

## Was es macht

- **Scan**: listet die öffentlichen Repositories eines Nutzers über die GitHub-REST-API auf (ein API-Aufruf pro 100 Repositories), überspringt standardmäßig Forks, archivierte Repositories und das Profil-Repository und sucht ein Icon an den üblichen Stellen (`assets/icon.svg`, `icon.png`, `logo.svg`, `build/icon.png`, `docs/logo.png`, ...) und danach im ersten Bild des READMEs. Repositories ohne Icon bekommen ein erzeugtes Monogramm. Es schlägt ein Label (den aufbereiteten Repository-Namen) und eine kurze Nachricht (aus der Beschreibung) vor und schreibt eine JSON-Konfiguration.
- **Build**: schreibt `assets/badges/<id>.svg` für jedes aktive Badge, ein optionales `assets/banner.svg`, `snippet.md` für dein README und `preview.html`, um das Ergebnis auf dunklem und hellem Hintergrund zu prüfen.
- **Bearbeiten**: `badge-shelf ui` öffnet einen lokalen Editor im Browser. Sortiere Badges per Drag-and-drop oder mit Pfeiltasten, verschiebe sie zwischen Gruppen, benenne Gruppen um, bearbeite Labels und Nachrichten, schalte Badges ein und aus, wechsle das Theme und sieh eine Live-Vorschau auf dunklem und hellem Hintergrund. Speichern, Dateien erzeugen oder alles als Zip herunterladen.
- **Themes**: fünf eingebaute Farbthemes (`shelf`, `ocean`, `ember`, `forest`, `paper`), auf Wunsch ein eigenes Theme pro Badge und eigene Farben in der Konfiguration.
- **Direkt aktualisieren**: `--readme` ersetzt in einem vorhandenen README den Block zwischen `<!-- badge-shelf:start -->` und `<!-- badge-shelf:end -->`.

## Wofür es gut ist

- Ein Profil-README, das alle deine Projekte auf einen Blick zeigt, jedes mit eigenem Icon.
- Organisationsseiten, Portfolios oder ein Projektverzeichnis in jeder Markdown-Datei, die HTML-Bilder darstellt.
- Diese Seite aktuell halten: neu scannen, die eigenen Änderungen in der Konfiguration behalten, neu bauen.

## Installation

Benötigt wird Python 3.10 oder neuer.

```sh
pip install git+https://github.com/blgymtr/badge-shelf
```

oder aus einem Klon:

```sh
git clone https://github.com/blgymtr/badge-shelf
cd badge-shelf
pip install .
```

Optional: Mit `pip install pillow` verkleinert badge-shelf große PNG-Icons vor dem Einbetten auf 64 px. Ohne Pillow werden große Rastericons unverändert eingebettet, und es erscheint eine Warnung.

## Verwendung

```sh
# 1. Öffentliche Repositories in badge-shelf.json scannen (+ icons/ daneben)
badge-shelf scan your-name

# 2. Im Browser bearbeiten (http://127.0.0.1:8765, nur lokal)
badge-shelf ui

# 3. Dateien erzeugen
badge-shelf build              # schreibt out/assets/... + out/snippet.md + out/preview.html
```

Kopiere den Ordner `assets` aus `out/` in dein Profil-Repository (das Repository mit deinem Nutzernamen) und füge `snippet.md` in dessen README ein, oder lass badge-shelf das README aktualisieren:

```sh
badge-shelf build --out ../your-name --assets-only --readme ../your-name/README.md
```

Jeder Build entfernt außerdem `.svg`-Dateien in `assets/badges/`, die nicht mehr in der Konfiguration stehen. Dieser Ordner sollte also badge-shelf gehören.

Weitere Optionen:

| Befehl | Wirkung |
| --- | --- |
| `badge-shelf scan USER -o shelf.json` | Konfiguration in eine andere Datei schreiben |
| `badge-shelf scan USER --group-by language` | eine Gruppe pro Sprache (`topic` geht auch) |
| `badge-shelf scan USER --include-forks --include-archived` | auch Forks und archivierte Repositories aufnehmen |
| `badge-shelf scan USER --no-icons` | keine Icons suchen, Monogramme verwenden |
| `badge-shelf build --theme ocean` | mit einem anderen Theme bauen, ohne die Konfiguration zu ändern |
| `badge-shelf build --zip shelf.zip` | ein Zip statt eines Ordners schreiben |
| `badge-shelf build --print` | den Abschnitt zusätzlich ausgeben |
| `badge-shelf build --assets-only` | nur den Asset-Ordner schreiben, ohne `snippet.md` und `preview.html` |
| `badge-shelf ui --port 9000 --no-browser` | Port wählen, keinen Browser öffnen |
| `badge-shelf themes` | eingebaute Themes auflisten |

Setze `GITHUB_TOKEN`, wenn du an das API-Limit stößt (60 Anfragen pro Stunde ohne Token). Der Scan liest nur öffentliche Daten.

## Konfigurationsformat

`badge-shelf.json` ist einfaches JSON, gedacht zum Bearbeiten von Hand oder im Editor:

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

| Feld | Bedeutung |
| --- | --- |
| `theme` | ein Theme-Name oder `{"base": "ocean", "label_bg": "#0b2540", ...}` zum Überschreiben von Farben (`label_bg`, `label_fg`, `message_bg`, `message_fg`, `banner_bg1`, `banner_bg2`, `banner_fg`, `banner_sub`, `accent1`, `accent2`) |
| `uppercase` | Label und Nachricht in Großbuchstaben (der klassische Look) |
| `rounded` | abgerundete Ecken |
| `style` | `html` (Reihen aus `<a><img></a>`, wie im Screenshot) oder `markdown` (`[![alt](src)](url)`) |
| `asset_dir` | Ordner für Badges und Banner, wird in den Pfaden des Abschnitts verwendet |
| `intro`, `outro` | Markdown über und unter dem Regal |
| `badges[].id` | Dateiname des Badges (`a-z`, `0-9`, `.`, `_`, `-`) |
| `badges[].icon` | ein Pfad relativ zur Konfiguration (`icons/x.png`), `monogram`, `none` oder eine `https://`-URL |
| `badges[].theme` | optionales Theme nur für dieses Badge |
| `badges[].enabled` | `false` behält das Badge in der Konfiguration, lässt es aber im Regal weg |

Ein vollständiges Beispiel liegt in [`examples/demo.json`](examples/demo.json).

## Screenshots

![Editor](assets/screenshots/editor.png)
*Der Editor mit einem echten Profil: 30 Repositories, gefunden von `scan`, von Hand gruppiert, Live-Vorschau rechts.*

![Editor mit der Demo-Konfiguration](assets/screenshots/editor-demo.png)
*Die Demo-Konfiguration mit dem Theme `ocean` und abgerundeten Ecken, auf dunklem und hellem Hintergrund.*

![Build-Ergebnis](assets/screenshots/output.png)
*`preview.html` aus `badge-shelf build`: Banner, Gruppen und Badges so, wie sie auf GitHub im dunklen und hellen Modus erscheinen.*

![Themes](assets/screenshots/themes.png)
*Die fünf eingebauten Themes auf dunklen und hellen Seiten.*

## Was sich verbessern ließe

- Scannen direkt im Editor und erneutes Scannen, ohne Handänderungen zu verlieren (neue Repositories in eine bestehende Konfiguration einfügen).
- Eine GitHub Action, die das Regal regelmäßig neu baut und das Ergebnis ins Profil-Repository committet.
- Icons im Editor wählen: Datei hochladen, unter allen Bildern des Repositories auswählen oder einen Screenshot zuschneiden.
- Sterne, neuestes Release oder letzte Aktualisierung als optionalen dritten Badge-Teil anzeigen.
- Mehr Themes, Verläufe und ein Theme-Baukasten mit Kontrastprüfung.
- Breitentabellen für weitere Schriften, damit nicht nur Verdana möglich ist.
- Unterstützung für GitLab, Codeberg und andere Forges.

## Sicherheit

Der Editor lauscht nur auf `127.0.0.1`, prüft den `Host`-Header, verlangt für jeden API-Aufruf ein zufälliges Token, das bei jedem Start neu erzeugt wird, und liefert nur seine eigenen Dateien aus. Builds schreiben nur in den Ausgabeordner, und Icon-Pfade in der Konfiguration können nicht aus dem Ordner der Konfiguration hinausführen. Alle Texte werden in SVG und HTML maskiert.

## Entwicklung

```sh
python -m unittest            # kein Netzwerk nötig, GitHub-Aufrufe sind simuliert
python tools/make_width_table.py path/to/verdanab.ttf   # Breitentabelle neu erzeugen (braucht Pillow + fontTools)
```

## Lizenz

[MIT](LICENSE) © blgymtr
