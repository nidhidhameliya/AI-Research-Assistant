import unittest
from unittest.mock import patch

from db.chroma import delete_indexed_source


class FakeCollection:
    def __init__(self, rows: dict[str, dict]):
        self.rows = rows
        self.deleted: list[str] = []

    def get(self, where: dict, include: list[str]) -> dict:
        matches = [
            (item_id, metadata)
            for item_id, metadata in self.rows.items()
            if metadata.get("source") == where["source"]
        ]
        return {
            "ids": [item_id for item_id, _ in matches],
            "metadatas": [metadata for _, metadata in matches],
        }

    def delete(self, ids: list[str]) -> None:
        self.deleted.extend(ids)
        for item_id in ids:
            self.rows.pop(item_id, None)


class DeleteIndexedSourceTests(unittest.TestCase):
    def test_deletes_all_chunks_for_an_uploaded_source(self) -> None:
        collection = FakeCollection({
            "upload-1": {"source": "notes.txt", "source_type": "upload"},
            "upload-2": {"source": "notes.txt", "source_type": "upload"},
            "other": {"source": "other.txt", "source_type": "upload"},
        })

        with patch("db.chroma.get_collection", return_value=collection):
            deleted, source_type = delete_indexed_source("notes.txt")

        self.assertEqual(deleted, 2)
        self.assertEqual(source_type, "upload")
        self.assertEqual(collection.deleted, ["upload-1", "upload-2"])
        self.assertIn("other", collection.rows)

    def test_allows_legacy_uploads_without_source_type(self) -> None:
        collection = FakeCollection({
            "legacy": {"source": "legacy.pdf"},
        })

        with patch("db.chroma.get_collection", return_value=collection):
            deleted, source_type = delete_indexed_source("legacy.pdf")

        self.assertEqual(deleted, 1)
        self.assertEqual(source_type, "upload")

    def test_deletes_only_the_exact_github_file(self) -> None:
        collection = FakeCollection({
            "readme": {
                "source": "org/repo/README.md",
                "source_type": "github",
                "repo": "org/repo",
            },
            "app": {
                "source": "org/repo/app.py",
                "source_type": "github",
                "repo": "org/repo",
            },
        })

        with patch("db.chroma.get_collection", return_value=collection):
            deleted, source_type = delete_indexed_source("org/repo/README.md")

        self.assertEqual(deleted, 1)
        self.assertEqual(source_type, "github")
        self.assertEqual(collection.deleted, ["readme"])
        self.assertNotIn("readme", collection.rows)
        self.assertIn("app", collection.rows)

    def test_returns_zero_when_source_is_missing(self) -> None:
        collection = FakeCollection({})

        with patch("db.chroma.get_collection", return_value=collection):
            deleted, source_type = delete_indexed_source("missing.txt")

        self.assertEqual(deleted, 0)
        self.assertEqual(source_type, "unknown")


if __name__ == "__main__":
    unittest.main()
