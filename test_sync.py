import os
import shutil
import tempfile
import unittest
from sync_core import SyncEngine

class TestSyncEngine(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.source = os.path.join(self.test_dir, "source")
        self.dest = os.path.join(self.test_dir, "dest")
        os.makedirs(self.source)
        
        # Create some dummy files
        with open(os.path.join(self.source, "file1.txt"), "w") as f:
            f.write("content1")
        
        os.makedirs(os.path.join(self.source, "subdir"))
        with open(os.path.join(self.source, "subdir", "file2.txt"), "w") as f:
            f.write("content2_longer")

        self.engine = SyncEngine()

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_scan_source(self):
        count, size = self.engine.scan_source(self.source)
        self.assertEqual(count, 2)
        # content1 (8) + content2_longer (15) = 23 bytes
        self.assertEqual(size, 23)

    def test_copy_files(self):
        self.engine.copy_files(self.source, self.dest)
        
        # Now expects files to be in dest/source_basename ("source")
        target_dir = os.path.join(self.dest, "source")
        self.assertTrue(os.path.exists(target_dir))
        self.assertTrue(os.path.exists(os.path.join(target_dir, "file1.txt")))
        self.assertTrue(os.path.exists(os.path.join(target_dir, "subdir", "file2.txt")))
        
        with open(os.path.join(target_dir, "file1.txt"), "r") as f:
            self.assertEqual(f.read(), "content1")

if __name__ == "__main__":
    unittest.main()
