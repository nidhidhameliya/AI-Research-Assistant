import unittest
from unittest.mock import patch

from db.chroma import delete_uploaded_source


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


class DeleteUploadedSourceTests(unittest.TestCase):
    def test_deletes_all_chunks_for_an_uploaded_source(self) -> None:
        collection = FakeCollection({
            "upload-1": {"source": "notes.txt", "source_type": "upload"},
            "upload-2": {"source": "notes.txt", "source_type": "upload"},
            "other": {"source": "other.txt", "source_type": "upload"},
        })

        with patch("db.chroma.get_collection", return_value=collection):
            deleted = delete_uploaded_source("notes.txt")

        self.assertEqual(deleted, 2)
        self.assertEqual(collection.deleted, ["upload-1", "upload-2"])
        self.assertIn("other", collection.rows)

    def test_allows_legacy_uploads_without_source_type(self) -> None:
        collection = FakeCollection({
            "legacy": {"source": "legacy.pdf"},
        })

        with patch("db.chroma.get_collection", return_value=collection):
            deleted = delete_uploaded_source("legacy.pdf")

        self.assertEqual(deleted, 1)

    def test_refuses_to_delete_github_sources(self) -> None:
        collection = FakeCollection({
            "github": {
                "source": "org/repo/README.md",
                "source_type": "github",
                "repo": "org/repo",
            },
        })

        with patch("db.chroma.get_collection", return_value=collection):
            with self.assertRaisesRegex(ValueError, "Only manually uploaded sources"):
                delete_uploaded_source("org/repo/README.md")

        self.assertEqual(collection.deleted, [])
        self.assertIn("github", collection.rows)

    def test_returns_zero_when_source_is_missing(self) -> None:
        collection = FakeCollection({})

        with patch("db.chroma.get_collection", return_value=collection):
            deleted = delete_uploaded_source("missing.txt")

        self.assertEqual(deleted, 0)


if __name__ == "__main__":
    unittest.main()
