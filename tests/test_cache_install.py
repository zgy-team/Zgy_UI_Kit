import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from tools.cache_install import install

class CacheTests(unittest.TestCase):
    def run_git(self,root,*args):
        return subprocess.check_output(["git","-C",str(root),*args],stderr=subprocess.STDOUT,text=True).strip()
    def test_pinned_cache_install_and_offline_reuse(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);repo=root/"repository";repo.mkdir()
            self.run_git(repo,"init","-b","main")
            self.run_git(repo,"config","user.email","fixture@example.invalid")
            self.run_git(repo,"config","user.name","fixture")
            package=repo/"zgy_ui";package.mkdir()
            (package/"__init__.py").write_text('__version__ = "1.1.0"\n',encoding="utf-8")
            self.run_git(repo,"add","zgy_ui")
            self.run_git(repo,"commit","-m","fixture");sha=self.run_git(repo,"rev-parse","HEAD")
            self.run_git(repo,"tag","v1.1.0")
            cache=root/"cache";uri=repo.as_uri()
            target=install(cache,"1.1.0",sha,uri)
            proof=json.loads((target/"SOURCE.json").read_text(encoding="utf-8"))
            self.assertEqual(proof["commit"],sha)
            self.assertEqual((target/"zgy_ui"/"__init__.py").read_text(),'__version__ = "1.1.0"\n')
            repo.rename(root/"offline-repository")
            self.assertEqual(install(cache,"1.1.0",sha,uri),target)
            with self.assertRaises(RuntimeError):install(cache,"1.1.0","0"*40,uri)
    def test_invalid_input_rejected_before_network(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):install(temp,"../bad")
            with self.assertRaises(ValueError):install(temp,"1.1.0","invalid")

if __name__=="__main__":unittest.main()
