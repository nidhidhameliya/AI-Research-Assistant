import asyncio
import unittest
from unittest.mock import patch

from routers.stats import get_system_stats


class SystemStatsTests(unittest.TestCase):
    def test_document_count_uses_current_indexed_sources(self) -> None:
        with (
            patch("routers.stats.get_stats", return_value={
                "documents_indexed": 16,
                "repositories_indexed": 2,
                "chunks_stored": 138,
                "total_queries": 31,
                "avg_response_time_ms": 2197,
            }),
            patch("routers.stats.get_all_documents_metadata", return_value=[
                {"source": "repo/README.md"},
                {"source": "repo/app.py"},
            ]),
            patch("routers.stats.get_total_chunks", return_value=7),
        ):
            stats = asyncio.run(get_system_stats())

        self.assertEqual(stats.documents_indexed, 2)
        self.assertEqual(stats.chunks_stored, 7)


if __name__ == "__main__":
    unittest.main()
