import argparse
import logging
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from tqdm import tqdm
from dotenv import load_dotenv
from typesafe_sdk import TypeSafeClient, Noul

from balanceteshaters.services.nocodb import NocoDBService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


PROMPT = """You are part of a cyberbullying classification system. You will receive a comment from social media (typically Youtube or Instagram) and score various properties which relate to cyberbullying.

Most comments are in expressed in french. Pay attention to the use of emojis (e.g. 💩 is considered insulting) and sarcasm.

You may also receive additional context:
- author_name: the username of the comment's author
- post_author_name: the username of the person who made the post which received the comment
- post_text: the description associated to the post
- parent_chain_content: if this comment is part of a thread, you'll find the content of this thread up to the current comment here"""


@dataclass
class CyberbullyingClassificationInput:
    author_name: str | None
    comment: str | None
    post_author_name: str | None
    post_text: str | None
    parent_chain_content: str | None


@dataclass
class CyberbullyingScores:
    is_insulting: float | None
    is_discriminatory: float | None
    is_threatening: float | None
    is_incitement_to_hatred_or_crime: float | None

    @property
    def average(self) -> float | None:
        scores = [
            self.is_insulting,
            self.is_discriminatory,
            self.is_threatening,
            self.is_incitement_to_hatred_or_crime,
        ]
        valid = [s for s in scores if s is not None]
        return sum(valid) / len(valid) if valid else None

    @property
    def max(self) -> float | None:
        scores = [
            self.is_insulting,
            self.is_discriminatory,
            self.is_threatening,
            self.is_incitement_to_hatred_or_crime,
        ]
        valid = [s for s in scores if s is not None]
        return max(valid) if valid else None


def classify_comment(client: TypeSafeClient, classification_input: CyberbullyingClassificationInput) -> CyberbullyingScores | None:
    """Classify a single comment across multiple dimensions."""

    comment = classification_input.comment

    if not comment:
        logger.warning("No comment to classify")
        return None

    try:
        response = client.system_one(
            state={
                "instructions": PROMPT,
                "author_name": classification_input.author_name,
                "comment": comment.strip(),
                "post_author_name": classification_input.post_author_name,
                "post_text": classification_input.post_text,
                "parent_chain_content": classification_input.parent_chain_content,
            },
            questions={
                "is_insulting": Noul(
                    instructions="Is this comment insulting a person or a community?"
                ),
                "is_discriminatory": Noul(
                    instructions="Is this comment expressing discriminatory claims (e.g. towards minorities)?"
                ),
                "is_threatening": Noul(
                    instructions="Does this comment contain explicit or implicit threats of violence, harm, or negative consequences?"
                ),
                "is_incitement_to_hatred_or_crime": Noul(
                    instructions="Does this comment incite its readers to commit hate crimes against a person or community? Could it be considered as incitement to hatred?"
                ),
            },
        )
    except Exception as e:
        logger.error(f"API error for comment '{comment[:50]}...': {e}")
        return None

    scores = {}
    for key in ["is_insulting", "is_discriminatory", "is_threatening", "is_incitement_to_hatred_or_crime"]:
        answer = response.answers.get(key)
        if answer is None:
            logger.warning(f"No answer for '{key}' on comment '{comment[:50]}...'")
            scores[key] = None
        else:
            scores[key] = answer.noul

    return CyberbullyingScores(
        is_insulting=scores["is_insulting"],
        is_discriminatory=scores["is_discriminatory"],
        is_threatening=scores["is_threatening"],
        is_incitement_to_hatred_or_crime=scores["is_incitement_to_hatred_or_crime"],
    )


def read_comments_from_nocodb(table_id:str, view_id: str, service: NocoDBService, limit: int | None = None) -> pd.DataFrame:
    """Fetch all comments from a NocoDB view, returning a DataFrame with a 'comment' column."""
    logger.info(f"Fetching comments from NocoDB view '{table_id}.{view_id}'")
    records = service.get_records(table_id=table_id, view_id=view_id, fields=None, limit=limit)
    rows = [record.get("fields", {}) for record in records.get("records", [])]
    df = pd.DataFrame(rows)

    if "comment" not in df.columns:
        logger.error("'comment' column not found in NocoDB view")
        sys.exit(1)

    df["comment"] = df["comment"].astype(str)
    logger.info(f"Fetched {len(df)} comments from NocoDB")
    return df


def classify_batch(df: pd.DataFrame, client: TypeSafeClient) -> pd.Series:
    """Classify all comments in a DataFrame, logging progress."""
    predictions = []

    for i, row in tqdm(df.iterrows()):
        author_name = row["author_name"]
        comment = row["comment"]
        post_author_name = row["post_author_name"]
        post_text = row["post_text"]
        parent_chain_content = row["parent_chain_content"]

        if not comment or pd.isna(comment):
            prediction = None
        else:
            classification_input = CyberbullyingClassificationInput(
                author_name=author_name,
                comment=comment,
                post_author_name=post_author_name,
                post_text=post_text,
                parent_chain_content=parent_chain_content,
            )
            prediction = classify_comment(client, classification_input)
        predictions.append(prediction)
        avg = prediction.average if prediction else None
        logger.info(
            f"[{i + 1}/{len(df)}] '{comment[:60] if comment and not pd.isna(comment) else None}...' -> {avg}"
        )

    return pd.Series(predictions, index=df.index)


def build_result_df(df: pd.DataFrame, predictions: pd.Series) -> pd.DataFrame:
    """Build output DataFrame with original columns + all scores."""
    result = df.copy()

    # Extract individual scores and average
    scores_list = predictions.tolist()
    result["avg_cyberbullying"] = [p.average if p else None for p in scores_list]
    result["max_cyberbullying"] = [p.max if p else None for p in scores_list]

    for key in ["is_insulting", "is_discriminatory", "is_threatening", "is_incitement_to_hatred_or_crime"]:
        result[key] = [getattr(p, key) if p else None for p in scores_list]

    return result


def save_predictions(df: pd.DataFrame, output_path: Path):
    """Save the original comments with their predictions."""
    df.to_csv(output_path, index=False, encoding="utf-8")
    logger.info(f"Saved predictions to {output_path}")


if __name__ == "__main__":
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Classify comments as cyberbullying or not using Jev"
    )
    parser.add_argument(
        "--nocodb-table-id",
        type=str,
        help="NocoDB table ID"
    )
    parser.add_argument(
        "--nocodb-view-id",
        type=str,
        help="NocoDB view ID",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Output CSV path",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of comments to classify (for testing)",
    )
    args = parser.parse_args()

    client = TypeSafeClient()

    # Validate NocoDB env vars if using NocoDB
    if args.nocodb_view_id:
        nocodb_url = os.environ.get("NOCODB_BASE_URL")
        nocodb_token = os.environ.get("NOCODB_TOKEN")
        nocodb_base_id = os.environ.get("NOCODB_BASE_ID")

        for var_name, var_value in [
            ("NOCODB_BASE_URL", nocodb_url),
            ("NOCODB_TOKEN", nocodb_token),
            ("NOCODB_BASE_ID", nocodb_base_id),
        ]:
            if not var_value:
                logger.error(f"Environment variable '{var_name}' is not set")
                sys.exit(1)

    service = NocoDBService(
        nocodb_url=nocodb_url,
        token=nocodb_token,
        base_id=nocodb_base_id,
    )
    df = read_comments_from_nocodb(args.nocodb_table_id, args.nocodb_view_id, service, limit=args.limit)

    predictions = classify_batch(df, client)

    result = build_result_df(df, predictions)

    save_predictions(result, args.output)
