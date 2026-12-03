# Authentification

L'API nécessite un API tokentransmis en header :
`x-token: <token value`

_Note :_
Ce jeton n'est pas strictement un secret car il est intégré dans les artefacts de l'extension, mais c'est un moyen simple de réduire l'utilisation d'API en dehors de l'extension aux personnes ayant connaissance de l'extension...
Nous pourrons faire évoluer cela à l'avenir si on met en place une authentification des utilisateurs de l'extension.
Voir https://mattermost.services.dataforgood.fr/data-for-good/pl/4mc7gjz4opyybqahrm3nr4cyny pour plus de contexte.

# `POST /classification`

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
`null`. `social_network` accepte uniquement `youtube` ou `instagram`.
Chaque commentaire, y compris les réponses imbriquées, accepte les champs
optionnels `comment_id` et `comment_url`.

`id` reste l'identifiant de capture du commentaire, utilisé comme clé des
résultats. `comment_id` est l'identifiant fourni par la plateforme.
Les anciens clients peuvent omettre tous ces nouveaux champs.

Exemple:

```json
{
  "social_network": "youtube",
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

# `GET /classification/{job_id}`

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
        inf_model?: str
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

Le champ de résultat `inf_model` identifie le dépôt et la révision résolue de
l'artefact de classification au moment de l'inférence. Il vaut `null` pour
les anciens résultats sans provenance. Les résultats restent indexés par
l'identifiant de capture, jamais par l'identifiant plateforme.
