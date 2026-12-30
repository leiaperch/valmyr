<p align="center"><img src="docs/images/title.jpg" alt="Valmyr title screen: a road at night leading to a burning city, with hooded figures walking towards it" width="100%"></p>

<h1 align="center">Valmyr</h1>

<p align="center">A first-person exploration game in a fallen dark fantasy kingdom, made with Unity 6.<br>
<a href="https://www.altaxia.fr/projets/valmyr/">Project page</a> · <a href="README.fr.md">Lire en français</a></p>

Two years ago the kingdom fell, and its cathedral is still burning on the horizon. Josse follows the road his wife and son took before him and finds what they left along it. The dead walk the same road in a long queue towards the city gate. The gods fell too, and their bodies are part of the landscape.

There is no combat. You walk, search and read, and six of the dead have stopped walking and agree to talk. What you answer leads to one of three endings.

| | |
|---|---|
| ![A god chained to a mountain peak, under a storm](docs/images/peak.jpg) | ![A fallen colossus with a sword planted in its knee, in front of a red sun](docs/images/outskirts.jpg) |
| ![Giant hands rising over a graveyard, with the burning cathedral behind](docs/images/graveyard.jpg) | ![The main street of the city climbing to the burning cathedral](docs/images/soots.jpg) |
| ![Hooded figures following a rope through the mist](docs/images/mist.jpg) | ![The nave of the Mechanarium, lined with robed singers](docs/images/mechanarium.jpg) |

## What is in the game

- Ten places crossed on foot, from a roadside inn to an ossuary under the cathedral, then a last scene.
- 80 texts to find: letters, prayers, songs, edicts, inscriptions. Together they tell how the kingdom fell and what Josse's family went through.
- Six conversations with choices, and three endings.
- French and English, including the writing carved, painted and pinned in the scenery.
- Keyboard and mouse. Gamepad controls are in place but have not been tested yet.

| Reading | Talking |
|---|---|
| ![A found text held in the player's hands](docs/images/reading.jpg) | ![A conversation with one of the dead, with possible answers](docs/images/dialogue.jpg) |

## How it is made

```mermaid
flowchart LR
  A[Python scripts<br>terrain, buildings, bodies] --> B[Blender Cycles<br>indirect light per vertex]
  B --> C[Custom Unity importer<br>.vmsh files]
  C --> D[Editor scripts<br>build the 11 scenes]
  D --> E[Application plays<br>itself to check]
```

Each place started from one wide shot with a viewpoint, a silhouette and a light. The rest was built around it.

- The scenery comes from Python scripts in [`Jeu/Source/decor`](Jeu/Source/decor). They write the geometry, Blender computes the indirect light for each vertex, and one editor script per place builds the Unity scene from scratch.
- The creatures and most of the giant bodies are sculpted in code too. [`rodeur_corps.py`](Jeu/Source/decor/rodeur_corps.py) describes the marsh demon as volumes, and [`rodeur.py`](Jeu/Source/decor/rodeur.py) turns them into a rigged, animated mesh.
- Every sound is synthesised with NumPy: rain, thunder, chains, footsteps, creatures. See [`sons.py`](Jeu/Source/sons.py).
- Writings are drawn by [`ecritures.py`](Jeu/Source/ecritures.py) from the text files, in both languages, then projected as ink onto wood, stone or paper.

### Checks

- When a scene is built, [`Pistes.cs`](Jeu/Assets/_Project/Scripts/Editor/Pistes.cs) surveys everything a walker can reach and finds the path to each text. The build fails if a text cannot be reached.
- [`Essais.cs`](Jeu/Assets/_Project/Scripts/Runtime/Essais.cs) makes the built application play itself with a virtual keyboard: walking, reading, talking, pausing, changing language. It writes a report and screenshots.

### Performance

The target is 60 frames per second at 1080p on an integrated Intel Iris Xe. [`Finesse.cs`](Jeu/Assets/_Project/Scripts/Runtime/Finesse.cs) adjusts the internal resolution from the measured GPU time. Depending on the place, the 95th percentile of the slowest view is between 11 and 19 ms per frame.

## Open the project

1. Install [Git LFS](https://git-lfs.com), then clone with `git clone --depth 1` (the full history is heavy). One scenery file is over GitHub's size limit and needs it.
2. Open the `Jeu` folder with Unity 6000.0.85f2. The first import can take a while.
3. Open `Assets/_Project/Scenes/Auberge.unity` and press Play.

To build the Windows application from Git Bash:

```bash
bash Jeu/Source/unity.sh Valmyr.Edition.Atelier.Livrer build
```

The result goes to `Application/Valmyr.exe`.

| Action | Keyboard and mouse | Gamepad |
|---|---|---|
| Move | WASD (ZQSD on a French keyboard) or arrows | Left stick |
| Look | Mouse | Right stick |
| Run | Left Shift | Left stick press |
| Read, talk, act | E or left click | South button |
| Pause | Escape | Start |

## Repository layout

| Folder | Content |
|---|---|
| `Jeu/Assets/_Project/Scripts/Runtime` | The game: player, queue of the dead, creatures, conversations, interface, sound |
| `Jeu/Assets/_Project/Scripts/Editor` | One builder per place, importers, materials, reachability survey, build |
| `Jeu/Assets/_Project/Shaders` | Scenery, skin, water, rain, smoke, light shafts, ink |
| `Jeu/Source/decor` | Python generators for the scenery, the dead and the creatures, and the Blender light bake |
| `TEXTES.md`, `DIALOGUES.md` | All texts and conversations in both languages. They reveal the whole story. |

Code comments and identifiers are in French. The rigged bodies the dead were made from are not in the repository, so the scripts that shape them cannot be run again from here. The finished meshes are included. Some sculpting scripts need `openvdb` in Blender's Python.

## Status

The game can be played from start to finish on Windows. It is not published yet: sounds, translation and gamepad still need a review.

## Credits and rights

- Game, texts and code: Altaxia
- Photographed textures and rocks: [Poly Haven](https://polyhaven.com), CC0. The other textures are computed by the scripts, see [`SOURCES.md`](Jeu/Assets/_Project/Art/Textures/SOURCES.md).
- Typeface: IM Fell English by Igino Marini, SIL Open Font License

This repository has no open source licence. You are welcome to read the code and run the project; please ask before reusing it.
