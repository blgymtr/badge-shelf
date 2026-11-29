<p align="center"><img src="assets/icon.svg" width="96" height="96" alt="badge-shelf"></p>

<h1 align="center">badge-shelf</h1>

<p align="center">Transformez vos dépôts GitHub en une étagère soignée de badges SVG en deux parties pour le README de votre profil.</p>

[English](README.md) · **Français** · [Español](README.es.md) · [Deutsch](README.de.md) · [Türkçe](README.tr.md)

![L'éditeur badge-shelf](assets/screenshots/editor.png)

## Ce que c'est

badge-shelf est un petit outil en ligne de commande avec un éditeur web local. Il lit les dépôts publics d'un utilisateur GitHub, trouve une icône pour chacun et crée un badge par projet : une étiquette sombre avec l'icône et le nom du projet, et un message clair de quelques mots. Vous obtenez des fichiers SVG autonomes et un extrait prêt à coller dans votre README, organisé en sections, avec une bannière facultative en haut.

Il est écrit en Python, sans dépendance obligatoire. Le texte est mesuré avec une table de largeurs Verdana Bold intégrée : aucun fichier de police n'est nécessaire et les badges ont le même rendu partout.

## Pourquoi il existe

Un profil GitHub avec beaucoup de dépôts devient vite un mur de cartes épinglées ou une longue liste à puces. Les services de badges génériques savent dessiner une étiquette et un message, mais pas l'icône de votre projet, et il faut ensuite modifier à la main des dizaines d'URL. badge-shelf a commencé comme un script ponctuel pour une seule page de profil. C'est maintenant un outil réutilisable pour que chacun puisse construire la même étagère en quelques minutes.

## Ce qu'il fait

- **Scan** : liste les dépôts publics d'un utilisateur via l'API REST de GitHub (un appel par tranche de 100 dépôts), ignore par défaut les forks, les dépôts archivés et le dépôt du profil, et cherche une icône aux emplacements habituels (`assets/icon.svg`, `icon.png`, `logo.svg`, `build/icon.png`, `docs/logo.png`, ...) puis dans la première image du README. Les dépôts sans icône reçoivent un monogramme généré. Il propose une étiquette (le nom du dépôt mis en forme) et un message court (tiré de la description), puis écrit une configuration JSON.
- **Build** : écrit `assets/badges/<id>.svg` pour chaque badge actif, une `assets/banner.svg` facultative, `snippet.md` pour votre README et `preview.html` pour vérifier le résultat sur fond sombre et sur fond clair.
- **Édition** : `badge-shelf ui` ouvre un éditeur local dans votre navigateur. Réordonnez les badges par glisser-déposer ou avec les flèches, déplacez-les d'un groupe à l'autre, renommez les groupes, modifiez étiquettes et messages, activez ou désactivez des badges, changez de thème et voyez un aperçu en direct sur fond sombre et clair. Enregistrez, générez les fichiers ou téléchargez le tout en zip.
- **Thèmes** : cinq thèmes de couleurs intégrés (`shelf`, `ocean`, `ember`, `forest`, `paper`), un thème par badge si vous le souhaitez, et des couleurs personnalisées dans la configuration.
- **Mise à jour sur place** : `--readme` remplace le bloc compris entre `<!-- badge-shelf:start -->` et `<!-- badge-shelf:end -->` dans un README existant.

## À quoi il sert

- Un README de profil qui montre tous vos projets d'un coup d'œil, chacun avec sa propre icône.
- Des pages d'organisation, des portfolios ou un index de projets dans tout fichier Markdown qui affiche des images HTML.
- Garder cette page à jour : relancez le scan, gardez vos modifications dans la configuration, régénérez.

## Installation

Il faut Python 3.10 ou plus récent.

```sh
pip install git+https://github.com/blgymtr/badge-shelf
```

ou depuis un clone :

```sh
git clone https://github.com/blgymtr/badge-shelf
cd badge-shelf
pip install .
```

Facultatif : `pip install pillow` permet à badge-shelf de réduire les grandes icônes PNG à 64 px avant de les intégrer. Sans Pillow, les grandes icônes matricielles sont intégrées telles quelles et un avertissement s'affiche.

## Utilisation

```sh
# 1. Scanner vos dépôts publics dans badge-shelf.json (+ icons/ à côté)
badge-shelf scan your-name

# 2. Le modifier dans le navigateur (http://127.0.0.1:8765, en local uniquement)
badge-shelf ui

# 3. Générer les fichiers
badge-shelf build              # écrit out/assets/... + out/snippet.md + out/preview.html
```

Copiez le dossier `assets` de `out/` dans votre dépôt de profil (le dépôt qui porte votre nom d'utilisateur) et collez `snippet.md` dans son README, ou laissez badge-shelf mettre le README à jour :

```sh
badge-shelf build --out ../your-name --assets-only --readme ../your-name/README.md
```

Chaque build supprime aussi les fichiers `.svg` de `assets/badges/` qui ne figurent plus dans la configuration : ce dossier doit donc appartenir à badge-shelf.

Autres options :

| Commande | Effet |
| --- | --- |
| `badge-shelf scan USER -o shelf.json` | écrire la configuration dans un autre fichier |
| `badge-shelf scan USER --group-by language` | un groupe par langage (`topic` fonctionne aussi) |
| `badge-shelf scan USER --include-forks --include-archived` | inclure aussi les forks et les dépôts archivés |
| `badge-shelf scan USER --no-icons` | ne pas chercher d'icônes, utiliser des monogrammes |
| `badge-shelf build --theme ocean` | générer avec un autre thème sans modifier la configuration |
| `badge-shelf build --zip shelf.zip` | écrire un zip au lieu d'un dossier |
| `badge-shelf build --print` | afficher aussi l'extrait |
| `badge-shelf build --assets-only` | écrire seulement le dossier des ressources, sans `snippet.md` ni `preview.html` |
| `badge-shelf ui --port 9000 --no-browser` | choisir le port, ne pas ouvrir de navigateur |
| `badge-shelf themes` | lister les thèmes intégrés |

Définissez `GITHUB_TOKEN` si vous atteignez la limite de l'API (60 requêtes par heure sans jeton). Le scan ne lit que des données publiques.

## Format de configuration

`badge-shelf.json` est du JSON simple, prévu pour être modifié à la main ou dans l'éditeur :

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

| Champ | Signification |
| --- | --- |
| `theme` | un nom de thème, ou `{"base": "ocean", "label_bg": "#0b2540", ...}` pour remplacer des couleurs (`label_bg`, `label_fg`, `message_bg`, `message_fg`, `banner_bg1`, `banner_bg2`, `banner_fg`, `banner_sub`, `accent1`, `accent2`) |
| `uppercase` | écrire l'étiquette et le message en majuscules (le style classique) |
| `rounded` | coins de badge arrondis |
| `style` | `html` (lignes de `<a><img></a>`, comme sur la capture) ou `markdown` (`[![alt](src)](url)`) |
| `asset_dir` | dossier des badges et de la bannière, utilisé dans les chemins de l'extrait |
| `intro`, `outro` | Markdown placé au-dessus et au-dessous de l'étagère |
| `badges[].id` | nom du fichier du badge (`a-z`, `0-9`, `.`, `_`, `-`) |
| `badges[].icon` | un chemin relatif à la configuration (`icons/x.png`), `monogram`, `none` ou une URL `https://` |
| `badges[].theme` | thème facultatif pour ce badge seulement |
| `badges[].enabled` | `false` garde le badge dans la configuration mais le retire de l'étagère |

Un exemple complet se trouve dans [`examples/demo.json`](examples/demo.json).

## Captures d'écran

![Éditeur](assets/screenshots/editor.png)
*L'éditeur avec un vrai profil : 30 dépôts trouvés par `scan`, regroupés à la main, aperçu en direct à droite.*

![Éditeur avec la configuration de démonstration](assets/screenshots/editor-demo.png)
*La configuration de démonstration avec le thème `ocean` et des coins arrondis, sur fond sombre et clair.*

![Résultat du build](assets/screenshots/output.png)
*`preview.html` produit par `badge-shelf build` : bannière, groupes et badges tels qu'ils apparaissent sur GitHub en mode sombre et clair.*

![Thèmes](assets/screenshots/themes.png)
*Les cinq thèmes intégrés sur des pages sombres et claires.*

## Pistes d'amélioration

- Lancer le scan depuis l'éditeur, et rescanner sans perdre les modifications faites à la main (fusionner les nouveaux dépôts dans une configuration existante).
- Une GitHub Action qui régénère l'étagère à intervalles réguliers et publie le résultat dans le dépôt du profil.
- Choisir les icônes dans l'éditeur : envoyer un fichier, choisir parmi toutes les images trouvées dans le dépôt ou recadrer une capture.
- Afficher les étoiles, la dernière version ou la dernière mise à jour dans une troisième partie facultative du badge.
- Plus de thèmes, des dégradés et un créateur de thèmes avec vérification du contraste.
- Des tables de largeurs pour d'autres polices, pour ne pas dépendre de Verdana.
- La prise en charge de GitLab, Codeberg et d'autres forges.

## Sécurité

L'éditeur écoute uniquement sur `127.0.0.1`, vérifie l'en-tête `Host`, exige un jeton aléatoire propre à chaque lancement pour chaque appel d'API et ne sert que ses propres fichiers. Les builds écrivent uniquement dans le dossier de sortie, et les chemins d'icônes de la configuration ne peuvent pas sortir du dossier de la configuration. Tout le texte saisi est échappé dans le SVG et le HTML.

## Développement

```sh
python -m unittest            # pas de réseau nécessaire, les appels GitHub sont simulés
python tools/make_width_table.py path/to/verdanab.ttf   # régénérer la table de largeurs (Pillow + fontTools requis)
```

## Licence

[MIT](LICENSE) © blgymtr
