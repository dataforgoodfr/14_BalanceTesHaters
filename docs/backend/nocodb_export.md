# Charger une capture de commentaires dans NocoDB

Le module `balanceteshaters.scripts.nocodb_export` charge une table noco à partir du contenu du endpoint  `/classification/{job_id}/export`.

Cette fonctionnalité est utile pour récupérer
des commentaires à classifier manuellement.


## Configuration et exécution

Depuis le répertoire `backend`, définir les variables suivantes avec les valeurs de votre environnement:

```sh
export BTH_BACKEND_URL=https://bth.cleverapps.io
export BTH_PRIVATE_API_TOKEN=...
export NOCODB_BASE_URL=https://noco.services.dataforgood.fr
export NOCODB_TOKEN=...
export NOCODB_BASE_ID=ppi0re931qn0gqh
export NOCODB_TABLE_NAME="export_backend_v3"
```

Sans `--job-id` ni `--submitted-after`, le module liste les jobs. Seules les deux variables `BTH_*` sont
nécessaires pour cette liste.

```sh
uv run python -m balanceteshaters.scripts.nocodb_export
uv run python -m balanceteshaters.scripts.nocodb_export \
  --job-id UUID --create-table --dry-run
```

### Importer les jobs depuis une date

`--submitted-after` sélectionne les jobs `COMPLETED` dont la date de soumission
est supérieure ou égale à la date donnée. Cette option est incompatible avec
`--job-id`. Une date `YYYY-MM-DD` commence à minuit UTC; un horodatage ISO 8601
doit préciser son fuseau, par exemple `2026-12-01T10:00:00+01:00`.
La date utilisée est `submitted_at`, car le backend ne stocke pas de date de fin du job.

```sh
uv run python -m balanceteshaters.scripts.nocodb_export --submitted-after 2026-12-01 --dry-run
```

Les jobs sont traités du plus ancien au plus récent. La recherche de la table,
la vérification des colonnes et la lecture des identités NocoDB sont effectuées
une seule fois pour le lot. La simulation partage aussi ces identités entre les
jobs, sans écriture. Si aucun job ne correspond, aucune table n'est créée.

Cette option ne mémorise pas les jobs déjà exportés. Elle applique les règles
d'écriture à tous les commentaires sélectionnés: un commentaire absent est créé,
la même capture peut être mise à jour et une autre capture déjà présente est
conservée. Les champs `lbl_*` restent gérés par les humains. Une relance avec la
même date ne crée donc pas de doublons et réessaie les imports qui ont échoué.

Les compteurs de commentaires sont cumulés pour le lot. Si la récupération d'un
export échoue, son identifiant est signalé, le traitement des autres jobs continue
et le code de sortie vaut 1. Les erreurs de configuration ou de lecture NocoDB
arrêtent l'import.

`NOCODB_BASE_ID` désigne la base cible. `NOCODB_TABLE_NAME` indique le titre exact
de la table à rechercher dans cette base, en respectant la casse. Plusieurs tables portant ce titre provoquent une erreur.

`--create-table` autorise la création d'une
table absente avec les 21 colonnes et l'ajout des colonnes manquantes à une table
existante. Sans ce flag, une table absente provoque une erreur avant toute écriture.
Avec `--dry-run`, une nouvelle table et ses colonnes sont seulement proposées,
et les compteurs simulent un import dans cette table vide.
Le jeton doit autoriser la liste des tables et, pour la création, la modification
du schéma. La table créée reçoit sa clé primaire générée par NocoDB.

Sans ce flag, une colonne requise absente arrête l'import avec la liste des noms manquants.
Les colonnes existantes ne sont pas modifiés.




`--dry-run` lit le backend et NocoDB et affiche les actions prévues sans écriture.
Le résumé final indique le nom de la table cible et un lien pour l'ouvrir dans
l'interface NocoDB. Si une nouvelle table est seulement prévue en simulation,
le résumé le précise et fournit un lien vers la base.
Les compteurs `created`, `updated`, `skipped`, `failed` indiquent alors les actions
qui seraient effectuées. Une erreur de requête ou une écriture échouée donne un
code de sortie 1. Les commentaires ignorés sont signalés avec leur raison. Les erreurs HTTP NocoDB
affichent aussi le corps de réponse du serveur, limité à 2000 caractères, pour
identifier par exemple une colonne absente ou un paramètre invalide.

`--timeout` fixe le délai maximal de chaque requête en secondes, 30 par défaut.

## Règles d'écriture

La clé de recherche est le couple exact `(social_network, comment_id)`.

- Aucun enregistrement correspondant: création.
- Un enregistrement avec le même `comment_snapshot_id`: mise à jour des seuls champs exportés.
- Un enregistrement avec un autre identifiant de capture, même manquant: commentaire ignoré.
- Plusieurs enregistrements pour la même clé: commentaire ignoré pour éviter une modification ambiguë.
- Plateforme, identifiant plateforme ou identifiant de capture manquant: commentaire ignoré.

`Id` reste l'identifiant généré par NocoDB.
Le script ne l'envoie jamais dans les champs et utilise l'`id` renvoyé par l'API NocoDB pour les mises à jour. Il n'envoie aucun champ `lbl_*`, notamment `lbl_legally_actionable`, `lbl_potential_harassment` et `lbl_comment`.


## Description de la table d'export

Les colonnes `inf_*` proviennent du champ `classification_result` du commentaire exporté.

La table cible contient les 18 colonnes d'export et les 3 colonnes d'annotation
ci-dessous, ainsi que la clé primaire générée par NocoDB. Les types indiqués sont
ceux utilisés par le script lors de la création des colonnes.

| Colonne | Type et valeurs possibles | Description |
| --- | --- | --- |
| `Id` | Identifiant généré par NocoDB | Clé primaire ajoutée automatiquement par NocoDB lors de la création de la table. Le script utilise l'`id` renvoyé par l'API pour les mises à jour et n'envoie jamais cette valeur dans les champs exportés. |
| `comment_snapshot_id` | `SingleLineText` | Identifiant de capture `Comment.id` du backend. Clé de jointure des résultats de classification. Une mise à jour n'est autorisée que si cet identifiant correspond à celui déjà enregistré. |
| `comment` | `LongText` | Texte du commentaire enregistré dans cette capture, issu de `text_content`. |
| `social_network` | `SingleLineText`, `YOUTUBE` ou `INSTAGRAM` | Plateforme enregistrée sur le job. Avec `comment_id`, constitue la clé de recherche dans NocoDB. |
| `comment_id` | `SingleLineText` | Identifiant du commentaire fourni par la plateforme, distinct de l'identifiant de capture et de la clé primaire NocoDB. |
| `comment_url` | `URL` | Lien vers le commentaire enregistré dans cette capture. |
| `author_href` | `URL` | URL du compte de l'auteur du commentaire, issue de `author.account_href`. |
| `author_name` | `SingleLineText` | Nom de l'auteur du commentaire enregistré dans la capture, issu de `author.name`. |
| `post_title` | `LongText` | Titre du post enregistré sur le job, issu de `title`. |
| `post_id` | `SingleLineText` | Identifiant du post fourni par la plateforme et enregistré sur le job. |
| `post_text` | `LongText` | Texte du post enregistré sur le job, issu de `text_content`. |
| `post_author_href` | `URL` | URL du compte de l'auteur du post, issue de `author.account_href` du job. |
| `post_author_name` | `SingleLineText` | Nom de l'auteur du post enregistré sur le job, issu de `author.name`. |
| `parent_comment_id` | `SingleLineText` | Identifiant plateforme du parent immédiat. `null` pour une racine ou si cet identifiant est inconnu. |
| `previous_sibling_comment_id` | `SingleLineText` | Identifiant plateforme du commentaire précédent dans le même tableau capturé. `null` pour le premier commentaire du tableau ou si l'identifiant précédent est inconnu. |
| `parent_chain_content` | `LongText` | Chaîne des ancêtres capturés, du plus ancien au parent immédiat, sans le commentaire courant. Format détaillé ci-dessous. |
| `inf_hate_score` | `Decimal`, nombre entre 0 et 1 avec 4 décimales, ou `null` | Score `hate_score` enregistré par le backend pour cette capture, joint par `comment_snapshot_id`. |
| `inf_date` | `DateTime`, date et heure ISO 8601` | Date de classification `classified_at` enregistrée avec le résultat de classification de cette capture. |
| `inf_model` | `SingleLineText` | Identifiant `model_id` enregistré avec le résultat de classification, par exemple `embed+classify-v1`. Aucune provenance historique n'est reconstruite. |
| `lbl_legally_actionable` | `SingleSelect`, `yes`, `no` ou `null` | Annotation humaine indiquant si le commentaire peut faire l'objet d'une action en justice. `null` tant qu'il n'a pas été évalué. |
| `lbl_potential_harassment` | `SingleSelect`, `yes`, `no` ou `null` | Annotation humaine indiquant un potentiel harcèlement. `null` tant qu'il n'a pas été évalué. |
| `lbl_comment` | `LongText`, texte ou `null` | Notes libres de l'annotateur. |

Les colonnes `lbl_*`
n'ont pas de valeur par défaut et leurs valeurs ne sont jamais écrites par le script.

La chaîne des ancêtres a exactement ce format:

```text
from <auteur racine>
<texte racine>
—
from <auteur parent>
<texte parent>
```

Si le nom d'un ancêtre est absent, `null` ou vide, il est remplacé par
`<unknown author>` dans la chaîne. Les métadonnées de l'auteur restent inchangées.
Un texte d'ancêtre absent, `null` ou vide est rendu comme un texte vide.
Seules les racines ont `parent_chain_content` à `null`.
