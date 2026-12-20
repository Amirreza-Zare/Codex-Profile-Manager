from pathlib import Path
import sys
import unittest
root=Path(__file__).resolve().parent
if sys.version_info<(3,13):
    raise SystemExit('Python 3.13 or newer required.')
sys.path.insert(0,str(root))
suite=unittest.defaultTestLoader.discover(str(root/'tests'))
result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.wasSuccessful() else 1)
