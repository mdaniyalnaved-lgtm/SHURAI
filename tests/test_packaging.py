"""Static package integrity checks; no Windows execution is claimed."""
import struct
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class NativeLauncherTests(unittest.TestCase):
    def test_windows_x64_gui_launcher(self):
        data=(ROOT/"SHURAI.exe").read_bytes()
        self.assertEqual(data[:2],b"MZ")
        pe=struct.unpack_from("<I",data,0x3c)[0]
        self.assertEqual(data[pe:pe+4],b"PE\0\0")
        machine,sections=struct.unpack_from("<HH",data,pe+4)
        self.assertEqual(machine,0x8664)
        self.assertGreaterEqual(sections,4)
        opt=pe+24
        self.assertEqual(struct.unpack_from("<H",data,opt)[0],0x20b)
        self.assertEqual(struct.unpack_from("<H",data,opt+68)[0],2) # GUI
        self.assertEqual(struct.unpack_from("<H",data,opt+70)[0]&0x140,0x140) # ASLR/NX
        self.assertIn("run_shurai.bat\0".encode("utf-16le"),data)
        for x in (b"KERNEL32.dll\0",b"SHELL32.dll\0",b"USER32.dll\0",b"ShellExecuteW\0"):
            self.assertIn(x,data)

    def test_required_distribution_files(self):
        for file in ("run_shurai.bat","packaging/bootstrap.bat","launch_shurai.py",
                     "build.bat","requirements-build.txt","packaging/launcher.c",
                     "packaging/build_launcher.py",".github/workflows/windows-exe.yml",
                     "START_HERE.txt","docs/PACKAGING.md"):
            self.assertTrue((ROOT/file).is_file(),file)
        self.assertIn("--onefile",(ROOT/"packaging/build_app.bat").read_text())
        self.assertIn("--self-test",(ROOT/"packaging/build_app.bat").read_text())
