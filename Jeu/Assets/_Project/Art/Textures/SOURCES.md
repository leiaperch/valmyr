# Sources des textures et des rochers

Tous les jeux viennent de Poly Haven sous licence CC0 (domaine public, sans attribution requise), en résolution 2K.
Fichiers d'origine : albédo `*_diff_2k.jpg`, normale OpenGL `*_nor_gl_2k.jpg` (convention d'Unity), ARM `*_arm_2k.jpg` (AO, rugosité, métal), hauteur `*_disp_2k.jpg` pour les couches de terrain, modèle `*_2k.fbx` pour les rochers.
Les fichiers `*_cr_*.png` sont dérivés par `DressingTextures.cs` (albédo recalé sur la palette, masque HDRP) et ne font pas partie du téléchargement.

| id | dossier | usage | URL | licence | taille |
|---|---|---|---|---|---|
| burned_ground_01 | `Assets/_Project/Art/Textures/burned_ground_01/` | terrain, cendre (deux échelles) | https://polyhaven.com/a/burned_ground_01 | CC0 | 7.2 Mo |
| dark_rock_02 | `Assets/_Project/Art/Textures/dark_rock_02/` | terrain, roche des pentes ; rochers d'étranglement ; gravats du keep | https://polyhaven.com/a/dark_rock_02 | CC0 | 9.5 Mo |
| gravel_ground_01 | `Assets/_Project/Art/Textures/gravel_ground_01/` | terrain, chemin ; rampes des lacets | https://polyhaven.com/a/gravel_ground_01 | CC0 | 11.0 Mo |
| brown_mud_02 | `Assets/_Project/Art/Textures/brown_mud_02/` | terrain, boue (ravin, pied du keep) | https://polyhaven.com/a/brown_mud_02 | CC0 | 8.0 Mo |
| stone_floor | `Assets/_Project/Art/Textures/stone_floor/` | terrain, dalles de la cour | https://polyhaven.com/a/stone_floor | CC0 | 11.6 Mo |
| stone_block_wall | `Assets/_Project/Art/Textures/stone_block_wall/` | murs du keep et de la porte (CR_KeepStone_PBR) | https://polyhaven.com/a/stone_block_wall | CC0 | 9.9 Mo |
| rusty_metal_04 | `Assets/_Project/Art/Textures/rusty_metal_04/` | armure du colosse, couche fer ; chaînes | https://polyhaven.com/a/rusty_metal_04 | CC0 | 10.0 Mo |
| rust_coarse_01 | `Assets/_Project/Art/Textures/rust_coarse_01/` | armure du colosse, couche rouille | https://polyhaven.com/a/rust_coarse_01 | CC0 | 10.7 Mo |
| metal_plate_02 | `Assets/_Project/Art/Textures/metal_plate_02/` | liserés de laiton (CR_ArmorTrim_PBR) | https://polyhaven.com/a/metal_plate_02 | CC0 | 7.6 Mo |
| worn_rock_natural_01 | `Assets/_Project/Art/Textures/worn_rock_natural_01/` | os (CR_Bone_PBR) | https://polyhaven.com/a/worn_rock_natural_01 | CC0 | 9.4 Mo |
| poly_wool_herringbone | `Assets/_Project/Art/Textures/poly_wool_herringbone/` | tissu, bannières (CR_Cloth_PBR) | https://polyhaven.com/a/poly_wool_herringbone | CC0 | 12.9 Mo |
| weathered_planks | `Assets/_Project/Art/Textures/weathered_planks/` | bois : étals, caisses, hampes (CR_Wood_PBR) | https://polyhaven.com/a/weathered_planks | CC0 | 7.9 Mo |
| moon_rock_01 | `Assets/_Project/Art/Rocks/moon_rock_01/` | rocher | https://polyhaven.com/a/moon_rock_01 | CC0 | 4.6 Mo |
| moon_rock_03 | `Assets/_Project/Art/Rocks/moon_rock_03/` | rocher | https://polyhaven.com/a/moon_rock_03 | CC0 | 4.9 Mo |
| moon_rock_05 | `Assets/_Project/Art/Rocks/moon_rock_05/` | rocher | https://polyhaven.com/a/moon_rock_05 | CC0 | 4.9 Mo |
| moon_rock_06 | `Assets/_Project/Art/Rocks/moon_rock_06/` | rocher | https://polyhaven.com/a/moon_rock_06 | CC0 | 4.9 Mo |

Total téléchargé : 57 fichiers, 134.9 Mo (plafond autorisé : 600 Mo).

## Faites maison

Calculées par `Jeu/Source/textures.py`, sans source extérieure : couverture, jute, toison, armure, chaux, cire, poterie, cuir, paille, lin, pain, parchemin.
