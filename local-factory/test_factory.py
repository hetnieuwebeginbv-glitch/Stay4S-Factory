import tempfile
import unittest
from unittest.mock import patch
import factory as f


class Factory(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db = patch.object(f, "DB", f.Path(tmp.name) / "test.db")
        db.start()
        self.addCleanup(db.stop)
        f.init()

    def test_restart(self):
        f.submit("rapport", "INFO start\nERROR test")
        f.query("UPDATE jobs SET status='Bezig'")
        f.init()
        self.assertTrue(f.step())
        self.assertFalse(f.step())
        self.assertIn("Regel 2 | ERROR test", f.query("SELECT result FROM jobs")[0]['result'])

    def test_repair(self):
        f.submit('ai', 'Schrijf')
        with patch.object(f, 'ask', side_effect=[{},dict(plan='a',resultaat='b',controle='c')]):
            f.step()
        self.assertEqual(f.query("SELECT status FROM jobs")[0]['status'], 'Concept')

    def test_invalid(self):
        with self.assertRaises(ValueError):
            f.submit('ai',' ')
        f.submit('ai','Taak')
        with patch.object(f,'ask',return_value={}):
            f.step()
        self.assertEqual(f.query("SELECT status FROM jobs")[0]['status'], 'Fout')
