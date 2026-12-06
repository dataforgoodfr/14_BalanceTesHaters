# Authentification


Les endpoints sont authentifié par le header:
`x-token: <token value>`. 


## Endpoints Public 
Les endpoints PUBLIC exigent le jeton public configuré sur le backend avec  `BTH_PUBLIC_API_TOKEN`.

_⚠️ Note 1:_
Le jeton public  n'est pas strictement un secret car il est intégré dans les artefacts de l'extension, mais c'est un moyen simple de réduire l'utilisation d'API en dehors de l'extension aux personnes ayant connaissance de l'extension...
Nous pourrons faire évoluer cela à l'avenir si on met en place une authentification des utilisateurs de l'extension.
Voir https://mattermost.services.dataforgood.fr/data-for-good/pl/4mc7gjz4opyybqahrm3nr4cyny pour plus de contexte.

## Endpoints Private
Les endpoints PRIVATE  exigent le jeton privé configuré sur le backend avec `BTH_PRIVATE_API_TOKEN`.
_⚠️ Note 2:_
Le jeton privé ne doit jamais être intégré dans l'extension.

# `POST /classification` (PUBLIC)

Soumet au backend un Job de classification d'un post et de ses commentaires

## Requête

```mermaid
classDiagram
    class Author {
        name: str
        account_href: str
    }

    class ClassificationJob {
        social_network?: str
        post_id?: str
        title?: str
        text_content?: str
        comments: list[Comment]
    }
    Author "1" <-- "0..n" ClassificationJob : author

    class Comment {
        id: str
        comment_id?: str
        comment_url?: str
        text_content: str
        replies: list[Comment]
    }
    Author "1" <-- "0..n" Comment : author
    Comment "1" -- "0..n" Comment : replies
```

Les champs `social_network` et `post_id` sont optionnels et acceptent
`null`. `social_network` accepte uniquement `YOUTUBE` ou `INSTAGRAM`.
Chaque commentaire, y compris les réponses imbriquées, accepte les champs
optionnels `comment_id` et `comment_url`.

`id` reste l'identifiant de capture du commentaire, utilisé comme clé des
résultats. `comment_id` est l'identifiant fourni par la plateforme.
Les anciens clients peuvent omettre tous ces nouveaux champs.

Exemple:

```json
{
  "social_network": "YOUTUBE",
  "post_id": "video-id",
  "title": "Titre",
  "author": {"name": "Auteur", "account_href": "https://www.youtube.com/@auteur"},
  "comments": [
    {
      "id": "0698ce2e-2716-7d7e-8000-5f7481c5d55a",
      "comment_id": "platform-comment-id",
      "comment_url": "https://www.youtube.com/watch?v=video-id&lc=platform-comment-id",
      "text_content": "Commentaire",
      "author": {"name": "Lecteur", "account_href": "https://www.youtube.com/@lecteur"},
      "replies": []
    }
  ]
}
```

## Réponse

Identifiant unique du job soumis au backend

```mermaid
classDiagram
    class Reponse {
        job_id: uuid
    }
```

Exemple:

```
{'job_id': '0698ce2e-2708-7030-8000-2a4bac70cb66'}
```

# `GET /classification/{job_id}` (PUBLIC)

Interroge le backend pour connaitre le statut et le résultat d'un job de classification.

## Requête

`job_id` : identifiant du job à interrogé

## Réponse

```mermaid
classDiagram
    class ClassificationJob {
        id: str
        status: str
        comments: dict[str, Comment]
    }
    Author "1" <-- "0..n" ClassificationJob : author

    class Comment {
        classification: list[str]
        hate_score: float
        classified_at: datetime
        model_id?: str
    }
    Author "1" <-- "0..n" Comment : author
    Comment "1" -- "0..n" Comment : replies
```

`status` peut avoir les valeurs:

- `SUBMITTED`: le job vient d'être soumis au backend et pas encore traité
- `IN_PROGRESS`: classification en cours
- `COMPLETED` / `FAILED` : la classification est terminé en succès / en échec.

Exemple:

```
{
    "id": "0698cee8-dce2-79a5-8000-3bed6b870158",
    "status": "COMPLETED",
    "comments": {
        "0698ce2e-2716-7d7e-8000-5f7481c5d55a": {
            "classification": ["Catégorie 1"],
            "hate_score": 0.9321,
            "classified_at": "2026-02-11T19:54:10.920Z"
        },
        "0698ce2e-2716-7e37-8000-a9362feb377d": {
            "classification": ["Catégorie 2", "Catégorie 3"],
            "hate_score": 0.8473,
            "classified_at": "2026-02-11T19:54:10.920Z"
        },
        "0698ce2e-2716-7e69-8000-f012d86bb1b4": {
            "classification": [],
            "hate_score": 0.9024,
            "classified_at": "2026-02-11T19:54:10.920Z"
        }

    }
}
```

Le champ de résultat `model_id` est un identifiant court géré manuellement,
actuellement `embed+classify-v1`.
Il vaut `null` pour les anciens résultats sans provenance. Les résultats restent
indexés par l'identifiant de capture, jamais par l'identifiant plateforme.

# `GET /classification/` (PRIVATE)

Liste les jobs. Réponse `200`: tableau d'objets contenant `id` UUID,
`title` nullable, `author` objet avec `name` et `account_href`, `text_content`
nullable, `status` et `submitted_at` date ISO 8601. Ce format existant est conservé.

# `GET /classification/{job_id}/comments` (PRIVATE)

Renvoie les commentaires enregistrés pour cette capture, avec leurs réponses
imbriquées. Réponse `200`: tableau de `Comment` selon le schéma de soumission,
ou `null` si aucun tableau n'a été enregistré. Les anciens commentaires peuvent
omettre `comment_id` et `comment_url`. Aucun résultat de classification n'est
joint à cette réponse. Job introuvable: `404`.

# `GET /classification/{job_id}/export` (PRIVATE)

Renvoie une capture complète avec ses résultats joints. Réponse `200`:

| Champ | Type |
| --- | --- |
| `id` | UUID du job |
| `submitted_at` | date ISO 8601 |
| `status` | `SUBMITTED`, `IN_PROGRESS`, `COMPLETED` ou `FAILED` |
| `social_network` | `YOUTUBE`, `INSTAGRAM` ou `null` |
| `post_id`, `title`, `text_content` | chaîne ou `null` |
| `author` | objet `{name, account_href}` ou `null`, chaque champ nullable |
| `comments` | tableau de commentaires, vide si aucun commentaire enregistré |

Chaque commentaire contient `id`, l'identifiant de capture, `comment_id` et
`comment_url` chaînes nullables, `author` selon le schéma ci-dessus,
`text_content` chaîne nullable, `replies` tableau récursif et `classification_result`.
L'ordre des tableaux enregistrés est conservé.

`classification_result` vaut `null` en l'absence de résultat pour cet identifiant de capture.
Sinon, cet objet contient `classification` tableau de chaînes nullable,
`hate_score` nombre entre 0 et 1 nullable, `classified_at` date ISO 8601 nullable
et `model_id` chaîne nullable. Le champ historique `score` est exposé sous
`hate_score`. `model_id` est repris tel qu'enregistré, sans reconstruction.
La jointure utilise uniquement `Comment.id`, jamais `comment_id`. Les résultats
sans commentaire correspondant ne sont pas exportés.

Les métadonnées et résultats de classification historiques manquants restent `null`.
Le backend ne déduit ni plateforme, ni identifiant plateforme, ni URL, ni modèle
à partir du texte ou des valeurs actuelles du classifieur. Un job en cours ou en
échec peut donc contenir des commentaires sans résultat de classification.

Exemple de commentaire exporté:

```json
{
  "id": "snapshot-id",
  "comment_id": "platform-id",
  "comment_url": null,
  "author": {"name": "Lecteur", "account_href": "https://example.org/lecteur"},
  "text_content": "Commentaire capturé",
  "replies": [],
  "classification_result": {
    "classification": [],
    "hate_score": 0.1,
    "classified_at": "2026-02-11T19:54:10.920Z",
    "model_id": "embed+classify-v1"
  }
}
```

Job introuvable: `404`. Identifiant de job invalide: `422`.
Les endpoints publics de soumission et de consultation du résultat restent inchangés.
