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
```

Pour enlever un PAR sans changer les autres adresses, ajouter son ID dans `REMOVED` dans `scripts/build.py` (IDs : 0-2 scène, 3 scène 4, 4-5 colonnes, 6-7 mezzanine, 8-9 U`King, 10 lekos, 11 vers public), puis retirer sa ligne dans `scripts/pdf.py`.
