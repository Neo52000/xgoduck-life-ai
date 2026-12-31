# Audit path traversal du 19/12/2026

Périmètre : CWE-22, CWE-23, CWE-36. Dépôt xgoduck-life-ai, branche de base `main`.
Méthode : lecture du code, règle Semgrep maison en mode taint, fixtures, tests pytest existants.

## Pile

Python 3.12, FastAPI, SQLAlchemy, stockage local des images dans `DATA_DIR/images`. Pas de Storage distant, pas de TypeScript côté serveur. `static/app.js` s'exécute dans le navigateur.

## Cartographie

| Entrée | Source du chemin | Contrôle | Verdict |
| --- | --- | --- | --- |
| `GET /assets/{filename}` (`lifeai/app.py`) | Paramètre de route | Dictionnaire fermé de fichiers, 404 sinon. Le chemin servi vient du dictionnaire | Sûr |
| `GET /api/images/{observation_id}` | Identifiant de route, puis `obs.image_name` lu en base | L'identifiant sert de clé de recherche. Le nom de fichier est généré côté serveur (`uuid4().jpg`), colonne limitée à 80 caractères | Sûr |
| `POST /api/observations` (UploadFile) | Contenu du fichier | `file.filename` n'est jamais utilisé. Écriture sous `{uuid4}.jpg` | Sûr |
| `DELETE /api/observations/{id}` et lecture de fond (`app.py` lignes 137, 154) | `obs.image_name` lu en base | Même nom généré côté serveur | Sûr |
| `tools/create_candidate.py` | `relative_path` d'une proposition | Liste blanche `REVIEWABLE_CODE_PATHS`, `resolve()` puis contrôle de la racine. Sortie sous `out_root/<uuid de la base>` | Sûr, script d'opérateur |
| `--output-dir` de `create_candidate.py` | Argument de ligne de commande | Refusé s'il est dans la racine du dépôt | Non exposé à un tiers |
| `tools/simulate_duck`, `start_local`, `init_local`, `generate_demo_images`, `verify_candidate` | Constantes ou arguments d'opérateur | Aucun nom dérivé de données importées | Non exposé à un tiers |

## Vulnérabilités confirmées

0.

Point de vigilance : la sûreté de `/api/images` et de la suppression repose sur le fait que `image_name` est toujours produit côté serveur. Aucun import ni API n'écrit cette colonne depuis une entrée externe (vérifié par lecture, pas par test dédié).

## Correctifs

Aucun correctif de code. Ajout d'un garde-fou CI uniquement.

## Garde-fou ajouté

- `.semgrep/path-traversal.yml` : règle taint Python `request-input-to-filesystem-path`.
  - Sources : `request.*` Flask, paramètres de handler FastAPI/Starlette, `UploadFile.filename`.
  - Puits : `open`, `os.path.join`, `Path` (lecture, écriture, suppression), `FileResponse`, `send_file`, `shutil`, `os.*`, `zipfile`, `tarfile`.
  - Assainisseurs : `secure_filename`, `os.path.basename`, `Path(x).name`, UUID, `int()`, garde `is_relative_to` suivie de `raise`, liste blanche `not in` suivie de `raise`, lecture en base via `db.get`.
- `.semgrep/tests/path-traversal.py` : cas `ruleid` et `ok`.
- Job CI `semgrep` dans `.github/workflows/ci.yml` : `p/secrets --error`, `semgrep --test`, scan maison `--error` sur `lifeai/` et `tools/`.
- `sys.argv` n'est pas une source : les scripts `tools/` sont lancés par l'opérateur.

Nuance de l'assainisseur `db.get` : il suppose que la valeur stockée est sûre. À revoir si une route écrit un jour un nom de fichier issu d'une entrée.

## Tests réellement exécutés

- `semgrep --test --metrics=off --config .semgrep/path-traversal.yml .semgrep/tests/path-traversal.py` : tous les tests passent.
- `semgrep scan --metrics=off --config=.semgrep/path-traversal.yml --error lifeai/ tools/` : 0 finding, code de sortie 0.
- `python -m pytest -q` (Python 3.13 local, la CI utilise 3.12) : 32 passés.
- `p/secrets` : non exécuté en local, `semgrep.dev` est bloqué par le proxy de l'environnement. Il tournera en CI.

## Risques résiduels

- Le fichier `xgoduck_life_ai_github_ready.zip` est suivi par git. Son contenu n'a pas été examiné.
- Aucun test pytest ne couvre le refus d'un nom de fichier hostile sur `/api/images`, car aucune entrée ne contrôle ce nom.
- Les règles Semgrep ne couvrent pas les chemins qui traversent plusieurs fonctions avec des types opaques. Une revue humaine reste nécessaire pour toute nouvelle route qui touche le disque.
- La règle ne prouve pas l'absence de faille. Elle signale les flux directs connus.
