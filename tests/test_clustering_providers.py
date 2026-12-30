import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from env_report_analyser.clustering import cluster_texts, cosine, tfidf_vectors, tokenise
from env_report_analyser.config import Config
from env_report_analyser.providers import (ChatMessage, MockProvider,
                                           ProviderError, get_provider)
from env_report_analyser.summarise import extractive_summary


class TestClustering(unittest.TestCase):
    def test_similar_reports_cluster_together(self):
        texts = [
            "Thick smoke and smog in Rohini, hazardous PM2.5, school children choking.",
            "Smoke and smog again in Rohini, hazardous PM2.5, children choking in smoke.",
            "Untreated sewage in the canal, dead fish floating in discoloured water.",
        ]
        labels = cluster_texts(texts, threshold=0.35)
        self.assertEqual(labels[0], labels[1])
        self.assertNotEqual(labels[0], labels[2])

    def test_empty_and_single(self):
        self.assertEqual(cluster_texts([]), [])
        self.assertEqual(cluster_texts(["only one report"]), [0])

    def test_identical_texts_cosine_near_one(self):
        vecs = tfidf_vectors(["smoke over the river", "smoke over the river"])
        self.assertAlmostEqual(cosine(vecs[0], vecs[1]), 1.0, places=5)

    def test_disjoint_texts_low_cosine(self):
        vecs = tfidf_vectors(["smoke smog dust", "sewage canal fish"])
        self.assertLess(cosine(vecs[0], vecs[1]), 0.1)

    def test_tokenise_drops_stopwords(self):
        self.assertNotIn("the", tokenise("the smoke and the smog"))


class TestProviders(unittest.TestCase):
    def test_mock_is_default_and_offline(self):
        provider = get_provider(Config())
        self.assertIsInstance(provider, MockProvider)
        resp = provider.complete([ChatMessage("user", "REPORT:\nSmoke covered Rohini. Children coughed.")])
        self.assertEqual(resp.provider, "mock")
        self.assertIn("mock provider", resp.text)
        self.assertIn("Smoke", resp.text)

    def test_mock_empty_report(self):
        resp = MockProvider().complete([ChatMessage("user", "REPORT:\n")])
        self.assertIn("empty", resp.text)

    def test_unknown_provider_raises(self):
        with self.assertRaises(ProviderError):
            get_provider(Config(provider="nope"))

    def test_real_provider_without_key_raises_no_network(self):
        with self.assertRaises(ProviderError):
            get_provider(Config(provider="claude", anthropic_api_key=""))
        with self.assertRaises(ProviderError):
            get_provider(Config(provider="openai", openai_api_key=""))


class TestSummary(unittest.TestCase):
    def test_extractive_picks_sentences(self):
        text = ("Smoke covered the city. Smoke made children cough. "
                "The mayor likes tea. Smoke and smog stayed all day.")
        s = extractive_summary(text, max_sentences=2)
        self.assertIn("Smoke", s)
        self.assertLessEqual(s.count("."), 2)

    def test_empty_summary(self):
        self.assertEqual(extractive_summary(""), "")


if __name__ == "__main__":
    unittest.main()
