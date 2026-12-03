import unittest

from balanceteshaters.routers.classification_model import (
    ClassificationJob, CommentClassificationResult,
)


class CommentClassificationResultTest(unittest.TestCase):
    def setUp(self):
        self.common_data = {
            "classification": ["Absence de cyberharcèlement"],
            "classified_at": "2026-09-18T07:53:34.986615Z",
        }

    def test_accepts_legacy_score_field(self):
        result = CommentClassificationResult.model_validate(
            {**self.common_data, "score": 0.0375}
        )

        self.assertEqual(result.hate_score, 0.0375)
        self.assertNotIn("score", result.model_dump())

    def test_accepts_hate_score_field(self):
        result = CommentClassificationResult.model_validate(
            {**self.common_data, "hate_score": 0.8125}
        )

        self.assertEqual(result.hate_score, 0.8125)

class ClassificationPayloadTest(unittest.TestCase):
    def test_legacy_and_nested_metadata(self):
        author = {"name": "A", "account_href": "https://example.com/a"}
        comment = {"id": "snapshot", "author": author, "text_content": "Text"}
        legacy = ClassificationJob(author=author, comments=[comment])
        self.assertIsNone(legacy.social_network)
        self.assertIsNone(legacy.comments[0].comment_id)
        enriched = ClassificationJob(
            author=author, social_network="youtube", post_id="video",
            comments=[{**comment, "replies": [{
                **comment, "id": "reply-snapshot", "comment_id": "platform-reply",
                "comment_url": "https://example.com/reply",
            }]}],
        )
        restored = ClassificationJob.model_validate(enriched.model_dump())
        self.assertEqual(restored.comments[0].replies[0].comment_id, "platform-reply")
        self.assertEqual(restored.comments[0].replies[0].id, "reply-snapshot")

    def test_historical_result_has_unknown_model(self):
        result = CommentClassificationResult(
            classification=[], hate_score=0, classified_at="2026-09-18T07:53:34Z",
        )
        self.assertIsNone(result.inf_model)


if __name__ == "__main__":
    unittest.main()
