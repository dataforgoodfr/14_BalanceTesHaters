import unittest

from balanceteshaters.classification.classification_task import ClassificationTask


class Classifier:
    model_id = "classifier@commit/model.joblib"

    async def classify(self, text):
        return [], 0.125


class ClassificationProvenanceTest(unittest.IsolatedAsyncioTestCase):
    async def test_nested_results_keep_snapshot_keys_and_model(self):
        task = ClassificationTask(db=None, classifier=Classifier())
        results = await task.classify_comments([{
            "id": "snapshot", "comment_id": "platform", "text_content": "Root",
            "replies": [{"id": "reply-snapshot", "text_content": "Reply"}],
        }])
        self.assertEqual(set(results), {"snapshot", "reply-snapshot"})
        for result in results.values():
            self.assertEqual(result["inf_model"], Classifier.model_id)
            self.assertEqual(result["hate_score"], 0.125)
            self.assertTrue(result["classified_at"].endswith("Z"))
