# Modèle de données

```mermaid
classDiagram
    class Author {
        name: str
        account_href: str
    }

    class ClassificationJob {
        id: UUID
        title: str
        text_content?: str
        social_network?: str
        post_id?: str
    }

    Author "1" --> "0..n" ClassificationJob : publish
    class Comment {
        id: str
        comment_id?: str
        comment_url?: str
        text_content: str
        classification: list[str]
        classified_at: datetime
    }

    ClassificationJob "1" *-- "0..n" Comment : comments
    Author "1" --> "0..n" Comment
    Comment "1" -- "0..n" Comment : replies


```

`Post` : Publication d'un auteur posté sur un réseau social

`Comment` : Commentaire posté par un auteur sur une publication

`Author`: Auteur d'une publication ou d'un commentaire

Les jobs sont stockés dans `classification_jobs`. Les colonnes nullables
`social_network` et `post_id` identifient le réseau social et la publication
sur cette plateforme. Les anciens jobs conservent des valeurs nulles.

Les commentaires et leurs réponses sont stockés dans l'arbre JSONB `comments`.
`Comment.id` est l'identifiant de capture transmis par l'extension.
`comment_id` est l'identifiant plateforme et `comment_url` son URL, tous deux
optionnels. Les auteurs sont déjà conservés avec chaque commentaire et le job.

Les classifications sont stockées séparément dans le JSONB `result`, indexé
par `Comment.id`. Chaque résultat contient `classification`, `hate_score`,
`classified_at` et `inf_model`. Ce dernier enregistre le dépôt Hugging Face,
la révision résolue et le fichier de classification chargé. Il n'est pas
reconstitué pour les anciens résultats. Le modèle d'encodage reste
`Snowflake/snowflake-arctic-embed-l-v2.0`.
