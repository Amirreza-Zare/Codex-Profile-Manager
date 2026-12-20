"""Windows-only non-destructive self-process API smoke test (never trims or opens Codex)."""
import ctypes
from ctypes import wintypes
import os
import sys
import unittest
from engine import memory, windows

@unittest.skipUnless(os.name=='nt','Windows API smoke test')
class Win32Smoke(unittest.TestCase):
    def test_current_process_metadata_and_counters(self):
        k=memory._kernel()
        handle=k.OpenProcess(0x1000,False,os.getpid())
        self.assertTrue(handle)
        try: creation=windows._creation_timestamp(k,handle)
        finally: k.CloseHandle(handle)
        self.assertTrue(windows._same_owner(os.getpid(),creation))
        self.assertIsNotNone(memory._session(k,os.getpid()))
        m=memory.Member(os.getpid(),creation,False,False,sys.executable)
        values=memory._read_member(k,m)
        self.assertGreater(values['working'],0)
        self.assertGreater(values['private'],0)
        self.assertGreater(memory._system(k)['total'],0)

if __name__=='__main__': unittest.main()
