"""Format-by-format organization regressions; synthetic test content only."""
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from shurai.agent import Agent, local_intent
from shurai.config import Settings
from shurai.policy import ApprovalBroker, Denied
from shurai.storage import Store
from shurai.tools import Registry

class SortingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="shurai-test-",dir=Path(__file__).resolve().parents[1])
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.root=self.base/"downloads";self.root.mkdir()
        self.store=Store(self.base/"journal.db")
        self.stop=threading.Event()
        self.approvals=[]
    def approve(self,name,context,stop):
        self.approvals.append((name,context))
        return True
    def reg(self,approve=None,mode="Assist",file_writes=True):
        return Registry(str(self.root),self.store,ApprovalBroker(approve or self.approve,self.stop,mode),self.stop,file_writes=file_writes)
    def agent(self,scope=None,approve=None):
        return Agent(self.store,Settings(scope=str(self.root) if scope is None else scope),"",approve or self.approve,self.stop,lambda *a:None,provider_factory=lambda *a:self.fail("Sort must not call AI"))
    def file(self,rel,content=None):
        p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(content or rel.encode());return p
    def test_format_preview_approve_verified_undo(self):
        names=["report.PDF","paper.docx","table.xlsx","slides.pptx","photo.jpeg","image.jpg","image.png","clip.mp4","song.mp3","notes.txt","ordinary.zip","data.csv","script.py"]
        expected={name:f"{Path(name).suffix[1:].upper()}/{name}" for name in names}
        expected["SHURAI-v0.2.1.zip"]="Projects/SHURAI/SHURAI-v0.2.1.zip"
        for name in expected:self.file(name)
        self.file("private.env");self.file("app.exe");self.file("unknown");self.file("unusual.xyz")
        r=self.reg();p=r.execute("preview_sort_formats",{})
        self.assertEqual({m["from"]:m["to"] for m in p["moves"]},expected)
        self.assertTrue(all((self.root/name).is_file() for name in expected))
        result=r.execute("sort_formats",{})
        self.assertTrue(result["verified"]);self.assertEqual(result["moved"],len(expected))
        self.assertEqual(self.approvals[-1][1]["details"]["moves"],p["moves"])
        for name,target in expected.items():
            self.assertFalse((self.root/name).exists());self.assertEqual((self.root/target).read_bytes(),name.encode())
        for name in ("private.env","app.exe","unknown","unusual.xyz"):self.assertTrue((self.root/name).exists())
        self.assertEqual(r.execute("sort_formats",{})["moved"],0)
        undo=r.execute("undo_organization",{"undo_id":result["undo_id"]})
        self.assertEqual(undo["restored"],len(expected))
        self.assertTrue(all((self.root/name).read_bytes()==name.encode() for name in expected))
    def test_legacy_folders_not_flattened(self):
        expected={"Documents/report.pdf":"PDF/report.pdf","Documents/paper.docx":"DOCX/paper.docx","Images/cover.png":"PNG/cover.png","PDFs/old.pdf":"PDF/old.pdf","Archives/Tool-v1.0.0.zip":"Projects/Tool/Tool-v1.0.0.zip"}
        for name in expected:self.file(name)
        untouched=["Documents/nested/keep.pdf","Documents/wrong.png","PDF/already.pdf","Projects/Existing/Existing-v1.0.0.zip","Other/leave.pdf","Code/package.json","Code/src/main.js","Code/index.html"]
        for name in untouched:self.file(name)
        r=self.reg();preview=r.execute("preview_sort_formats",{})
        self.assertEqual({m["from"]:m["to"] for m in preview["moves"]},expected)
        result=r.execute("sort_formats",{})
        self.assertTrue(all((self.root/name).is_file() for name in untouched))
        self.assertTrue((self.root/"Documents").is_dir())
        self.assertEqual(r.execute("undo_organization",{"undo_id":result["undo_id"]})["restored"],len(expected))
    def test_collisions_never_overwrite(self):
        self.file("report.pdf",b"root");self.file("Documents/report.pdf",b"legacy")
        self.file("PDF/occupied.pdf",b"existing");self.file("occupied.pdf",b"new")
        self.file("PNG",b"not a folder");self.file("picture.png")
        r=self.reg();result=r.execute("sort_formats",{})
        self.assertEqual(result["moved"],1)
        self.assertEqual((self.root/"PDF/report.pdf").read_bytes(),b"root")
        self.assertEqual((self.root/"Documents/report.pdf").read_bytes(),b"legacy")
        self.assertEqual((self.root/"PDF/occupied.pdf").read_bytes(),b"existing")
        self.assertEqual((self.root/"occupied.pdf").read_bytes(),b"new")
        self.assertTrue((self.root/"picture.png").is_file())
    def test_projects_together_and_protected_trees_untouched(self):
        self.file("Example-v1.0.0/pyproject.toml");self.file("Example-v1.0.0/src/main.py")
        self.file("Example-v1.1.0.zip");self.file("Protected-v1.0.0/pyproject.toml")
        self.file("Protected-v1.0.0/.env");self.file("report.pdf")
        r=self.reg();result=r.execute("sort_formats",{})
        self.assertEqual(result["moved"],3)
        self.assertTrue((self.root/"Projects/Example/Example-v1.0.0/src/main.py").is_file())
        self.assertTrue((self.root/"Projects/Example/Example-v1.1.0.zip").is_file())
        self.assertTrue((self.root/"Protected-v1.0.0/.env").is_file())
        self.assertEqual(r.execute("undo_organization",{"undo_id":result["undo_id"]})["restored"],3)
    def test_denial_modes_and_scope(self):
        p=self.file("report.pdf")
        with self.assertRaises(Denied):self.reg(lambda *a:False).execute("sort_formats",{})
        for mode in ("Plan","Observe","Conversation"):
            with self.assertRaises(Denied):self.reg(mode=mode).execute("sort_formats",{})
        with self.assertRaises(Denied):self.reg(file_writes=False).execute("sort_formats",{})
        self.assertTrue(p.is_file());self.assertFalse((self.root/"PDF").exists())
    def test_logged_prompt_and_short_follow_up(self):
        self.file("report.pdf");self.file("SHURAI-v0.2.1.zip")
        prompt="Organize my Downloads folder into a clean, logical folder structure.\n\n- Projects: Group software projects by project name.\n- Documents: PDF, Word.\n- Images: Photos.\nRules: Show proposed changes before executing them."
        self.assertEqual(local_intent(prompt),("downloads_sort_formats",{}))
        self.assertEqual(local_intent("sort them into folders"),("sort_formats",{}))
        self.assertEqual(local_intent("group projects in downloads"),("downloads_group_projects",{}))
        self.assertIsNone(local_intent("How do I sort my downloads?"))
        with patch("shurai.system.downloads_folder",return_value=self.root):
            self.assertIn("Select Downloads",self.agent(scope="").run(prompt))
            self.assertIn("Preview only",self.agent().run("preview downloads"))
            self.assertTrue((self.root/"report.pdf").exists())
            out=self.agent().run(prompt);self.assertIn("Moved 2 items",out)
            self.assertTrue((self.root/"PDF/report.pdf").exists())
        self.file("other.png")
        self.assertIn("Moved 1 items",self.agent().run("sort them into folders"))
    def test_batch_limit_and_repeat(self):
        for i in range(43):self.file(f"report-{i:02}.pdf")
        r=self.reg();first=r.execute("sort_formats",{})
        self.assertEqual(first["moved"],40);self.assertIn("Batch limit",first["note"])
        self.assertEqual(r.execute("sort_formats",{})["moved"],3)
    def test_file_changes_after_approval_stop_batch(self):
        p=self.file("report.pdf")
        def alter(*args):
            p.write_bytes(b"changed");return True
        with self.assertRaises(RuntimeError):self.reg(alter).execute("sort_formats",{})
        self.assertEqual(p.read_bytes(),b"changed")
        self.assertFalse((self.root/"PDF").exists())
