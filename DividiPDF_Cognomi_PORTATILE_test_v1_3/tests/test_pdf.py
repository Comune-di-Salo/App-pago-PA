import tempfile
import unittest
from pathlib import Path
import pymupdf
from motore_pdf import (Avviso, assegna_nomi_file, esporta_pdf, nome_file_sicuro)

class ExportTests(unittest.TestCase):
    def test_cognomi_ripetuti_e_composti(self):
        records = [
            Avviso(1, "Anna Dal Dosso", "Anna", "Dal Dosso"),
            Avviso(2, "Maria Rossi", "Maria", "Rossi"),
            Avviso(3, "Carla Rossi", "Carla", "Rossi"),
        ]
        assegna_nomi_file(records)
        self.assertEqual([x.file for x in records],
            ["Dal Dosso.pdf", "Rossi_Maria.pdf", "Rossi_Carla.pdf"])

    def test_sicurezza_nome_file(self):
        self.assertEqual(nome_file_sicuro("CON"), "_CON")
        self.assertEqual(nome_file_sicuro("Ross/i"), "Ross_i")

    def test_export_non_sovrascrive_originale(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "esempio.pdf"
            with pymupdf.open() as doc:
                doc.new_page().insert_text((30, 30), "pagina uno")
                doc.new_page().insert_text((30, 30), "pagina due")
                doc.save(source)
            original = source.read_bytes()
            records = [Avviso(1, "Mario Rossi", "Mario", "Rossi"),
                       Avviso(2, "Anna Bianchi", "Anna", "Bianchi")]
            folder, zip_file = esporta_pdf(source, records, root)
            self.assertTrue(zip_file.exists())
            self.assertEqual(len(list(folder.glob("*.pdf"))), 2)
            self.assertEqual(source.read_bytes(), original)
            folder2, _ = esporta_pdf(source, records, root)
            self.assertNotEqual(folder, folder2)

if __name__ == "__main__":
    unittest.main()
