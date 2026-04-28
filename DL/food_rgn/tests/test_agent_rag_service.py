import unittest

from services.agent_rag_service import HybridRAGService


class AgentRAGServiceTestCase(unittest.TestCase):
    def test_retrieve_rerank(self):
        def fake_search(query, limit=12):
            return [
            {
                "chunk_id": 1,
                "source_type": "guideline",
                "source_id": "aha-sodium-limit",
                "title": "Sodium",
                "chunk_title": "Sodium reminder",
                "chunk_text": "high sodium takeout should be reduced",
                "keywords": "sodium,takeout",
                "tags": "sodium,hypertension",
                "ft_score": 0.7,
            },
            {
                "chunk_id": 2,
                "source_type": "guideline",
                "source_id": "myplate-balanced-plate",
                "title": "Balanced plate",
                "chunk_title": "Plate guide",
                "chunk_text": "vegetable and protein balance",
                "keywords": "vegetable,protein",
                "tags": "balanced",
                "ft_score": 0.4,
            },
        ]

        service = HybridRAGService(search_fn=fake_search)
        out = service.retrieve("sodium takeout", top_k=2)
        self.assertEqual(len(out), 2)
        self.assertGreaterEqual(out[0]["score"], out[1]["score"])
        self.assertIn("sourceId", out[0])


if __name__ == "__main__":
    unittest.main()
