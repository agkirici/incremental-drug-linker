import unittest

from linker import Linker, pairs_from

DRUGS = {"D1": ["aspirin", "acetylsalicylic acid"], "D2": ["interleukin 2", "aldesleukin"], "D3": ["interleukin"]}
TEXTS = {"1": "Low-dose interleukin-2 and aspirin.", "2": "Aldesleukin was given.", "3": "No drug here."}


def found(linker):
    return [(pmid, name) for pmid, _, name, _ in linker.results()]


class LinkerTest(unittest.TestCase):
    def setUp(self):
        self.linker = Linker()
        self.linker.update_dictionary(pairs_from({"D1": DRUGS["D1"]}))
        self.linker.add_documents(TEXTS)

    def test_update_touches_only_affected_documents(self):
        self.assertEqual(self.linker.update_dictionary(pairs_from(DRUGS)), 2)
        self.assertEqual(found(self.linker), [("1", "interleukin 2"), ("1", "aspirin"), ("2", "aldesleukin")])

    def test_incremental_equals_full_rebuild_after_removal(self):
        self.linker.update_dictionary(pairs_from(DRUGS))
        smaller = pairs_from({"D1": DRUGS["D1"], "D3": DRUGS["D3"]})
        self.linker.update_dictionary(smaller)
        fresh = Linker()
        fresh.update_dictionary(smaller)
        fresh.add_documents(TEXTS)
        self.assertEqual(self.linker.results(), fresh.results())

    def test_unchanged_documents_are_skipped(self):
        self.assertEqual(self.linker.add_documents(TEXTS), 0)
        self.assertEqual(self.linker.add_documents({"3": "Aspirin after all."}), 1)


if __name__ == "__main__":
    unittest.main()
