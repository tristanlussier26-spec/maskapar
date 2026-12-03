# maskapar

Show d'éclairage DMX (PAR seulement) pour QLC+ sur Windows. Projet indépendant de ipmi-panel.

## Contenu

| Dossier | Quoi |
|---|---|
| `show/Show-PAR.qxw` | Le show QLC+ : patch, groupes, scènes de couleur, chases, Virtual Console |
| `fixtures/*.qxf` | Définitions MOSFiATA 36 LED RGB (7CH) et U`King 18x10W RGBW (8CH) |
| `docs/Plan-adressage-DMX.pdf` | Plan de salle + liste d'adressage à imprimer |
| `tools/patch.html` | Page interactive pour marquer les PAR enlevés (adresses fixes) |
| `streamdeck/` | Plugin + profil Stream Deck XL (`.streamDeckPlugin`, `.streamDeckProfile`) |
| `scripts/` | Scripts Python qui regénèrent le show, le PDF et le plugin Stream Deck |
| `tests/` | Tests automatiques contre un vrai QLC+ (voir plus bas) |

## Patch (adresses fixes)

| Adr. | Fixture | Position |
|---|---|---|
| 1 | MOSFiATA 7CH | Scène 1 (gauche) |
| 11 | MOSFiATA 7CH | Scène 2 |
| 21 | MOSFiATA 7CH | Scène 3 (droite) |
| 41 | MOSFiATA 7CH | Colonne avant |
| 51 | MOSFiATA 7CH | Colonne fond |
| 61 | MOSFiATA 7CH | Mezzanine avant |
| 81 | U`King 8CH | Salle avant (mur droit) |
| 91 | U`King 8CH | Salle fond (mur droit) |
| 121-123 | Lekos FOH sur dimmer Chauvet DMX-4 | **Jamais plus de 70 %** (slider limité à 178) |
| 131 | MOSFiATA 7CH | Vers le public |

Retirés (adresses gardées libres) : 31 Scène 4, 71 Mezzanine fond, 101 PAR couloir (DIP).

Ordre des canaux supposé, à vérifier dans le manuel :
- MOSFiATA : Dimmer, R, G, B, Strobe, Fonction, Vitesse
- U`King : Dimmer, R, G, B, Blanc, Strobe, Fonction, Vitesse

## Installation en une commande (Windows)

Dans PowerShell :

```powershell
irm https://raw.githubusercontent.com/tristanlussier26-spec/maskapar/main/install.ps1 | iex
```

Télécharge ou met à jour le show dans `Documents\maskapar`, copie les fixtures dans QLC+, relance QLC+ avec le show (`-w` accès web pour le Stream Deck, `-p` mode Operate), vérifie que Windows voit l'adaptateur USB-DMX et installe le plugin + profil Stream Deck.

**Sortie DMX :** le show est déjà branché sur le câble USB-DMX (plugin « DMX USB », 1er appareil) **et** sur l'Art-Net (vers le Pi). Une sortie sans appareil est simplement ignorée. Si rien s'allume : onglet *Inputs/Outputs* de QLC+ → vérifie que ton adaptateur est coché pour Universe 1. Si le diagnostic de l'installeur dit qu'il voit pas l'adaptateur, c'est un problème de câble ou de pilote FTDI (Gestionnaire de périphériques). Si QLC+ est pas installé, la page de téléchargement s'ouvre : installe-le et relance la même commande.

## Virtual Console

![Virtual Console](docs/Virtual-Console-apercu.png)

| Cadre | Boutons |
|---|---|
| Couleurs | Rouge, Vert, Bleu, Ambre, Magenta, Cyan, Blanc, Mauve, « Scène blanc côté rouge » (solo : une couleur à la fois) |
| Chases | Scène G>D, Vague, Alterne, Stop chase |
| Effets | Arc-en-ciel, Respiration, Police, Pétillant, Salle lente |
| Salle | Chaud, Bleu, Blanc, Mauve (U`King) |
| Public | Flash, Rouge, Bleu, Ambre (les « vers public ») |
| FOH | 35 / 50 / 70 % + slider **FOH max 70 %** (plafonné à 178, impossible de dépasser) |
| Strobe | **STROBE** : clignote tant qu'on appuie, relâché = tout revient normal |
| Général | **STOP TOUT** (arrête chases et effets), **BLACKOUT** |
| Sliders | MOSFiATA (dimmer des PAR), Salle |

Les scènes de couleur ne touchent pas au dimmer : monte le slider **MOSFiATA** pour voir la couleur.

Le strobe est fait par logiciel (le dimmer clignote à ~8 Hz) et pas avec le canal Strobe du PAR : ce canal garde sa valeur tant qu'on la change pas, donc une scène l'aurait laissé collé. Chaque scène remet quand même Strobe à 0.

## Stream Deck XL

`install.ps1` installe le plugin **maskapar QLC+** et le profil **maskapar** (8 x 4, livré dans le plugin) :

| Rangée | Touches |
|---|---|
| 1 | Couleurs : rouge, vert, bleu, ambre, magenta, cyan, blanc + BLACKOUT |
| 2 | Scène G>D, Vague, Alterne, Arc-en-ciel, Respiration, Police, Pétillant + STOP TOUT |
| 3 | Salle chaud/bleu/blanc/lente, Public flash/rouge/bleu + STROBE (tenir) |
| 4 | PAR 100/50/0 %, Salle 100/0 %, FOH 35 %, FOH 70 %, FOH off |

![Stream Deck XL](docs/Stream-Deck-apercu.png)

Chaque touche a son icône et son nom dessinés. Éteinte : tuile sombre avec liseré de couleur. Active : tuile pleine couleur avec contour blanc (retour d'état de QLC+, même si tu appuies sur QLC+ ou sur un autre appareil). Les touches retrouvent leur bouton par le **nom** dans QLC+, pas par le numéro. Point rouge sur une touche = QLC+ pas joint. Le plugin parle à QLC+ par WebSocket (`ws://127.0.0.1:9999/qlcplusWS`). Pour changer une touche : glisse l'action **Bouton QLC+** et choisis le widget dans la liste (modes : appuyer, valeur de slider, tenir). Les IDs des widgets sont dans `docs/streamdeck-ids.md`.

## Installation à la main (Windows)

1. Copier `fixtures/*.qxf` dans `C:\Users\<toi>\QLC+\Fixtures`, puis redémarrer QLC+.
2. Ouvrir `show/Show-PAR.qxw`.
3. Onglet **Inputs/Outputs** : cocher la sortie DMX USB (DSD TECH SH-RS09B) ou l'Art-Net vers le Pi.
4. Lancer QLC+ avec `qlcplus.exe -w -p -o show\Show-PAR.qxw` (ou passer en mode Operate à la main) et monter le slider **MOSFiATA**.

## Regénérer après un changement

```bash
pip install reportlab
python scripts/build.py   # show/Show-PAR.qxw + fixtures/
python scripts/pdf.py     # docs/Plan-adressage-DMX.pdf
python scripts/streamdeck.py   # plugin + profil Stream Deck (pip install pillow)
```

Pour enlever un PAR sans changer les autres adresses, ajouter son ID dans `REMOVED` dans `scripts/build.py` (IDs : 0-2 scène, 3 scène 4, 4-5 colonnes, 6-7 mezzanine, 8-9 U`King, 10 lekos, 11 vers public), puis retirer sa ligne dans `scripts/pdf.py`.

## Tests

Le show et le plugin Stream Deck sont testés contre un vrai QLC+ (4.12.7, sans écran) :

```bash
cp fixtures/*.qxf show/ && xvfb-run -a qlcplus -d 0 -w -p -o show/Show-PAR.qxw &
pip install websockets && python3 tests/test_show.py          # adresses, couleurs, FOH plafonné, strobe, chases, STOP/BLACKOUT
cd tests && npm i && node test_plugin.mjs                     # plugin Stream Deck : 32 touches du profil, retour d'état, mode tenir, résolution par nom
node preview_streamdeck.mjs apercu.html  # aperçu 8x4 des touches (ouvrir dans un navigateur)
```

Pas testé sur un vrai Windows ni avec un vrai Stream Deck physique ; l'ordre des canaux des PAR est à valider sur le matériel.
