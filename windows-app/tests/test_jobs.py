import tempfile
import unittest
from pathlib import Path
from adha_pro.core.jobs import Jobs

class JobTests(unittest.TestCase):
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"jobs.sqlite"
            jobs=Jobs(path)
            id=jobs.enqueue("/phone/a","/local/a")
            jobs.set(id,"running")
            jobs=Jobs(path)
            self.assertEqual(jobs.recent()[0]["state"],"interrupted")
            self.assertEqual(jobs.enqueue("/phone/a","/local/a"),id)
            with self.assertRaises(ValueError):
                jobs.enqueue("/phone/b","/local/a")
            jobs.set(id,"completed")
            self.assertEqual(Jobs(path).recent()[0]["state"],"completed")
