"""Regression coverage derived from dialogue failures, with synthetic data only."""
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from shurai.agent import Agent
from shurai.config import Settings
from shurai.policy import ApprovalBroker, Denied
from shurai.storage import Store
from shurai.tools import Registry

class ProjectTests(unittest.TestCase):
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
    def reg(self,approve=None,mode="Assist"):
        return Registry(str(self.root),self.store,ApprovalBroker(approve or self.approve,self.stop,mode),self.stop)
    def agent(self,scope=None,mode="Assist",approve=None):
        return Agent(self.store,Settings(scope=str(self.root) if scope is None else scope,mode=mode),"",approve or self.approve,self.stop,lambda *a:None,provider_factory=lambda *a:self.fail("Explicit commands must not call model"))
    def sample(self,name):
        p=self.root/name;p.mkdir();(p/"src").mkdir();(p/"src"/"main.py").write_text("print('hello')");(p/"pyproject.toml").write_text("[project]");return p
    def test_group_versions_preview_and_undo(self):
        p=self.sample("FalconFitness-v1.0.0")
        q=self.sample("FalconFitness-v1.1.0")
        archive=self.root/"FalconFitness-v1.2.0.zip";archive.write_bytes(b"archive")
        (self.root/"unrelated").mkdir();(self.root/"notes.txt").write_text("notes")
        reg=self.reg()
        preview=reg.execute("preview_projects",{})
        self.assertEqual(len(preview["moves"]),3)
        self.assertFalse((self.root/"Projects").exists())
        result=reg.execute("group_projects",{})
        self.assertEqual(result["moved"],3)
        self.assertEqual(self.approvals[-1][1]["details"]["moves"],preview["moves"])
        for item in (p,q,archive):
            self.assertFalse(item.exists())
            self.assertTrue((self.root/"Projects"/"FalconFitness"/item.name).exists())
        self.assertTrue((self.root/"notes.txt").exists())
        self.assertTrue((self.root/"unrelated").exists())
        restored=reg.execute("undo_organization",{"undo_id":result["undo_id"]})
        self.assertEqual(restored["restored"],3)
        for item in (p,q,archive):self.assertTrue(item.exists())
    def test_protected_subtree_skipped_whole(self):
        p=self.sample("Site-v1.0.0");(p/".env").write_text("private")
        q=self.sample("Other-v1.0.0")
        preview=self.reg().execute("preview_projects",{})
        self.assertEqual([x["from"] for x in preview["moves"]],[q.name])
        self.assertTrue(preview["skipped"]);self.assertTrue(p.exists())
    def test_changed_tree_after_approval_stops(self):
        p=self.sample("Site-v1.0.0")
        def alter(*args):
            (p/"src"/"main.py").write_text("changed")
            return True
        with self.assertRaises(RuntimeError):self.reg(alter).execute("group_projects",{})
        self.assertTrue(p.exists())
    def test_undo_modified_tree_refused(self):
        p=self.sample("Site-v1.0.0")
        reg=self.reg();out=reg.execute("group_projects",{})
        (self.root/"Projects"/"Site"/p.name/"src"/"main.py").write_text("changed")
        with self.assertRaises(Denied):reg.execute("undo_organization",{"undo_id":out["undo_id"]})
    def test_collision_preserves_both(self):
        p=self.sample("Site-v1.0.0")
        target=self.root/"Projects"/"Site"/p.name;target.mkdir(parents=True)
        out=self.reg().execute("group_projects",{})
        self.assertEqual(out["moved"],0);self.assertTrue(p.exists());self.assertTrue(target.exists())
    def test_denied_group_no_mutation(self):
        p=self.sample("Site-v1.0.0")
        with self.assertRaises(Denied):self.reg(lambda *a:False).execute("group_projects",{})
        self.assertTrue(p.exists());self.assertFalse((self.root/"Projects").exists())
    def test_modes_block_group_and_create(self):
        for mode in ("Conversation","Observe","Plan"):
            for name,args in (("group_projects",{}),("create_folder",{"path":"new"})):
                with self.subTest(mode=mode,name=name),self.assertRaises(Denied):self.reg(mode=mode).execute(name,args)
        self.assertFalse((self.root/"new").exists())
    def test_paths_refuse_absolute_relative_escape_and_overwrite(self):
        reg=self.reg()
        for name in ("../escape","C:/Users/Public/Downloads/no",".git","folder:stream"):
            with self.subTest(name=name),self.assertRaises(Denied):reg.execute("create_folder",{"path":name})
        (self.root/"already").mkdir()
        with self.assertRaises(Denied):reg.execute("create_folder",{"path":"already"})
    def test_downloads_scope_and_logged_intent(self):
        self.sample("Falcon-v1.0.0");self.sample("Falcon-v1.1.0")
        prompt="organise my downloads folder all the project folders place them in a folder called projects"
        with patch("shurai.system.downloads_folder",return_value=self.root):
            self.assertIn("Select Downloads",self.agent(scope="").run(prompt))
            self.assertFalse((self.root/"Projects").exists())
            result=self.agent().run(prompt)
            self.assertIn("Moved 2 items",result);self.assertIn(str(self.root),result)
    def test_folder_creation_never_guesses_scope(self):
        result=self.agent(scope="").run("create a folder called danifolder")
        self.assertIn("Choose a specific",result);self.assertFalse((self.root/"danifolder").exists())
    def test_linked_subtree_is_skipped(self):
        p=self.sample("Site-v1.0.0")
        try:(p/"link").symlink_to(self.base,target_is_directory=True)
        except OSError:self.skipTest("Symlinks unavailable on runner")
        self.assertEqual(self.reg().execute("preview_projects",{})["moves"],[])
    def test_undo_collision(self):
        p=self.sample("Site-v1.0.0")
        reg=self.reg();out=reg.execute("group_projects",{})
        p.mkdir()
        with self.assertRaises(Denied):reg.execute("undo_organization",{"undo_id":out["undo_id"]})
