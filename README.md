# maskapar

Show d'éclairage DMX (PAR seulement) pour QLC+ sur Windows. Projet indépendant de ipmi-panel.

## Contenu

| Dossier | Quoi |
|---|---|
| `show/Show-PAR.qxw` | Le show QLC+ : patch, groupes, scènes de couleur, chases, Virtual Console |
| `fixtures/*.qxf` | Définitions MOSFiATA 36 LED RGB (7CH) et U`King 18x10W RGBW (8CH) |
| `docs/Plan-adressage-DMX.pdf` | Plan de salle + liste d'adressage à imprimer |
| `tools/patch.html` | Page interactive pour marquer les PAR enlevés (adresses fixes) |
| `scripts/` | Scripts Python qui regénèrent le show et le PDF |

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

Télécharge ou met à jour le show dans `Documents\maskapar`, copie les fixtures dans QLC+ et ouvre le show. Si QLC+ est pas installé, la page de téléchargement s'ouvre : installe-le et relance la même commande.

## Effets

Arc-en-ciel (fondu de couleurs), Respiration (dimmer qui pulse), Police (rouge/bleu), Pétillant (aléatoire), Salle lente (U`King), **STROBE** (bouton Flash : tient tant qu'on appuie), presets FOH 35/50/70 %.

## Stream Deck XL

`install.ps1` installe le plugin **maskapar QLC+** et le profil **maskapar** (8 x 4) :

| Rangée | Touches |
|---|---|
| 1 | Couleurs : rouge, vert, bleu, ambre, magenta, cyan, blanc, mauve |
| 2 | Scène G>D, Vague, Alterne, Arc-en-ciel, Respiration, Police, Pétillant, STOP |
| 3 | Salle chaud/bleu/blanc/lente, Public flash/rouge/bleu, STROBE (tenir) |
| 4 | PAR 100/50/0 %, Salle 100/0 %, FOH 35 %, FOH 70 %, FOH off |

Le plugin parle à QLC+ par WebSocket (`ws://127.0.0.1:9999/qlcplusWS`), donc QLC+ doit être lancé avec `-w` (le script le fait). Point rouge sur une touche = QLC+ pas joint. Pour changer une touche : glisse l'action **Bouton QLC+** et choisis le widget dans la liste. Les IDs sont dans `docs/streamdeck-ids.md`.

## Installation à la main (Windows)

1. Copier `fixtures/*.qxf` dans `C:\Users\<toi>\QLC+\Fixtures`, puis redémarrer QLC+.
2. Ouvrir `show/Show-PAR.qxw`.
3. Onglet **Inputs/Outputs** : cocher la sortie DMX USB (DSD TECH SH-RS09B) ou l'Art-Net vers le Pi.
4. Virtual Console : monter le slider **MOSFiATA** pour voir les couleurs (les scènes de couleur ne touchent pas au dimmer).

## Regénérer après un changement

```bash
pip install reportlab
python scripts/build.py   # show/Show-PAR.qxw + fixtures/
python scripts/pdf.py     # docs/Plan-adressage-DMX.pdf
python scripts/streamdeck.py   # plugin + profil Stream Deck (pip install pillow)
```

Pour enlever un PAR sans changer les autres adresses, ajouter son ID dans `REMOVED` dans `scripts/build.py` (IDs : 0-2 scène, 3 scène 4, 4-5 colonnes, 6-7 mezzanine, 8-9 U`King, 10 lekos, 11 vers public), puis retirer sa ligne dans `scripts/pdf.py`.
