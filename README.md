# GeoPytri

Un jeu platformer auto-runner inspiré de Geometry Dash, réinventé en Python/Pygame.

## Lancer le jeu

```bash
pip install pygame
python main.py
```

## Contrôles

| Touche | Action |
|--------|--------|
| Espace / ↑ / Clic | Sauter / Action |
| R | Recommencer (après mort) |
| Échap | Retour au menu |

## Formes de jeu

- **■ Cube** — Double saut. La forme de base.
- **◆ Wave** — Maintenir pour monter, relâcher pour descendre.
- **● Ball** — Inverser la gravité à la volée.

Des portails changent automatiquement de forme au fil du niveau.

## Innovations par rapport à Geometry Dash

| Fonctionnalité | Description |
|----------------|-------------|
| **Echo trail chromatique** | Traîne de fantômes colorés qui change de teinte en temps réel |
| **Système Near-Miss** | Passer frôlant un obstacle sans mourir déclenche un combo et un bonus de score |
| **Beat Pulse** | La grille de fond pulse au rythme d'un BPM simulé (128 BPM) |
| **ORB / Bouclier** | Collecter un orbe donne 2 secondes d'invincibilité + effet visuel |
| **Hue drift** | La couleur du joueur dérive en continu sur le spectre HSV |
| **Vitesse progressive** | La vitesse de défilement augmente lentement jusqu'à ×11 |
| **Génération procédurale** | Chunks aléatoires avec difficulté croissante |

## Structure

```
main.py       — point d'entrée
game.py       — boucle principale, états (menu / jeu / mort)
entities.py   — Player, Block, Spike, Portal, Orb
level.py      — générateur de niveau par chunks
particles.py  — système de particules
constants.py  — constantes globales
```
