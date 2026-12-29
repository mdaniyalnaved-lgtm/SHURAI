"""Adversarial regression tests for the v0.2.3 release audit."""
import json, os, threading, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import httpx
from shurai import files, documents, analysis_tools, projects, workflows, media
from shurai.agent import Agent, local_intent
from shurai.config import Settings, DEFAULT_LOCAL_MODEL
from shurai.ollama import Ollama, ORIGIN
from shurai.policy import ApprovalBroker, Denied, Cancelled, scoped, root_path
from shurai.storage import Store
from shurai.tools import Registry

class Audit(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="shurai-test-", dir=Path(__file__).resolve().parents[1])
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name); self.root=self.base/"workspace";self.root.mkdir()
        self.store=Store(self.base/"journal.db");self.stop=threading.Event();self.approvals=[];self.requests=[]
    def approve(self,name,context,stop):
        self.approvals.append((name,context));return True
    def reg(self,ask=None,**kwargs):
        return Registry(str(self.root),self.store,ApprovalBroker(ask or self.approve,self.stop),self.stop,**kwargs)
    def fake_agent(self,replies,settings=None,ask=None):
        def handle(req):
            self.assertEqual(str(req.url).split("/api/")[0],ORIGIN)
            if req.url.path=="/api/tags":return httpx.Response(200,json={"models":[{"name":DEFAULT_LOCAL_MODEL}]})
            self.requests.append(json.loads(req.content))
            return httpx.Response(200,json=replies.pop(0))
        client=httpx.Client(transport=httpx.MockTransport(handle));self.addCleanup(client.close)
        return Agent(self.store,settings or Settings(scope=str(self.root)),"",ask or self.approve,self.stop,lambda *a:None,provider_factory=lambda k,s,st,x:Ollama(k,s,st,x,client))
    def response(self,*calls,text=""):
        return {"done":True,"done_reason":"stop","message":{"role":"assistant","content":text,"tool_calls":[{"function":{"name":name,"arguments":args}} for name,args in calls]}}
    def file(self,name="note.txt",content="abcd"):
        p=self.root/name;p.write_text(content);return p
    def test_same_size_same_mtime_modification_refuses_undo(self):
        p=self.file();r=self.reg();m=r.execute("organize_folder",{})
        dst=self.root/"Documents"/p.name;st=dst.stat();dst.write_text("wxyz")
        os.utime(dst,ns=(st.st_atime_ns,st.st_mtime_ns))
        with self.assertRaises(Denied):r.execute("undo_organization",{"undo_id":m["undo_id"]})
        self.assertEqual(dst.read_text(),"wxyz")
    def test_all_moves_preflight_prevents_partial_mutation(self):
        a=self.file("a.txt");b=self.file("b.txt")
        def mutate(*args):
            b.write_text("wxyz");return True
        with self.assertRaises(RuntimeError):self.reg(mutate).execute("organize_folder",{})
        self.assertTrue(a.exists());self.assertTrue(b.exists())
        self.assertFalse((self.root/"Documents").exists())
    def test_interrupted_move_recovers_verified_file(self):
        p=self.file();plan=files.organization_plan(self.root,self.stop)
        self.store.save_undo("abcdef123456",str(self.root),{"planned":plan,"completed":[]},"in_progress")
        dst=self.root/plan[0]["to"];files.move_no_overwrite(p,dst)
        out=self.reg().execute("undo_organization",{"undo_id":"abcdef123456"})
        self.assertEqual(out["restored"],1);self.assertEqual(p.read_text(),"abcd")
    def test_interrupted_move_ambiguity_refused(self):
        p=self.file();plan=files.organization_plan(self.root,self.stop)
        self.store.save_undo("abcdef123456",str(self.root),{"planned":plan,"completed":[]},"in_progress")
        dst=self.root/plan[0]["to"];dst.parent.mkdir();dst.write_text("abcd")
        with self.assertRaises(Denied):self.reg().execute("undo_organization",{"undo_id":"abcdef123456"})
        self.assertTrue(p.exists());self.assertTrue(dst.exists())
    def test_interrupted_undo_recovers_remaining(self):
        self.file("a.txt");self.file("b.txt")
        plan=files.organization_plan(self.root,self.stop);out=files.execute_plan(self.root,plan,self.store,self.stop)
        self.store.save_undo(out["undo_id"],str(self.root),{"planned":plan,"completed":plan},"undo_in_progress")
        item=plan[-1];files.move_no_overwrite(self.root/item["to"],self.root/item["from"])
        result=self.reg().execute("undo_organization",{"undo_id":out["undo_id"]})
        self.assertEqual(result["restored"],1);self.assertTrue((self.root/"a.txt").exists());self.assertTrue((self.root/"b.txt").exists())
    def test_legacy_journal_compatible(self):
        p=self.file();from shurai.policy import fingerprint
        item={"from":p.name,"to":"Documents/"+p.name,"fingerprint":fingerprint(p)}
        result=files.execute_plan(self.root,[item],self.store,self.stop)
        self.assertEqual(self.reg().execute("undo_organization",{"undo_id":result["undo_id"]})["restored"],1)
    def test_cancel_after_completed_write_retains_receipt(self):
        r=self.reg();tool=r.tools["set_reminder"];original=tool.run
        def run(args):
            val=original(args);self.stop.set();return val
        tool.run=run
        self.assertIn("reminder_id",r.execute("set_reminder",{"minutes":1,"text":"Study"}))
        self.assertEqual(len(self.store.reminders()),1)
    def test_invalid_paths_cross_platform(self):
        for name in ("CON","NUL.txt","bad?name","bad\x01name","a/../b","C:relative","a. ","a/COM1"):
            with self.subTest(name=name),self.assertRaises(Denied):scoped(self.root,name,exists=False)
    def test_fifo_not_accepted(self):
        if not hasattr(os,"mkfifo"):self.skipTest("POSIX FIFO only")
        os.mkfifo(self.root/"pipe.txt")
        with self.assertRaises(Denied):scoped(self.root,"pipe.txt")
    def test_scope_identity_after_approval(self):
        def swap(*args):
            self.root.rename(self.base/"old");self.root.mkdir();return True
        with self.assertRaises(Denied):self.reg(swap).execute("create_folder",{"path":"new"})
        self.assertFalse((self.root/"new").exists());self.assertFalse((self.base/"old"/"new").exists())
    def test_directory_scan_bound_includes_empty_dirs(self):
        for i in range(8):(self.root/f"d{i}").mkdir()
        self.file("x.txt")
        with patch("shurai.files.scoped",wraps=scoped) as calls:
            list(files.walk(self.root,self.stop,limit=4))
            self.assertLessEqual(calls.call_count,4)
    def test_workbook_real_row_count(self):
        p=self.root/"small.xlsx";documents.create(self.root,p.name,"Name,Score\nAda,10\nBob,20")
        r=analysis_tools.inspect_dataset(p,self.stop)
        self.assertEqual(r["rows_analyzed"],2);self.assertEqual(r["columns"][1]["mean"],15)
    def test_ragged_csv_extra_field_refused(self):
        p=self.file("bad.csv","a,b\n1,2,3")
        with self.assertRaises(ValueError):analysis_tools.inspect_dataset(p,self.stop)
    def test_all_read_tools_real(self):
        self.file("a.txt","recursion");self.file("b.txt","recursion");self.file("facts.pdf","not parsed")
        r=self.reg()
        for name,args in (("system_status",{}),("top_memory_apps",{}),("list_folder",{}),("list_pdf_files",{}),("find_files",{"query":"recursion","search_content":"yes"}),("read_document",{"path":"a.txt"}),("find_recent_files",{"query":"*"}),("find_duplicates",{}),("preview_organization",{}),("preview_projects",{}),("recall",{})):
            with self.subTest(tool=name):self.assertIsNotNone(r.execute(name,args))
    def test_document_roundtrip_formats(self):
        for i,ext in enumerate(("txt","md","csv","json","docx","xlsx","pptx","pdf","py","js","ts","html","css","c","cpp","sql")):
            body='{"value": 1}' if ext=="json" else "Name,Score\nAda,10" if ext in ("csv","xlsx") else "# Sample\nHello"
            with self.subTest(ext=ext):
                out=self.reg().execute("create_document",{"path":f"sample{i}.{ext}","body":body})
                self.assertTrue(out["verified"]);self.assertTrue(Path(out["path"]).is_file())
    def test_model_batch_prevalidated_before_action(self):
        a=self.fake_agent([self.response(("create_folder",{"path":"a"}),("unknown",{})),self.response(text="Created a")])
        result=a.run("Make a directory for me")
        self.assertIn("No verified tool executed",result);self.assertFalse((self.root/"a").exists());self.assertFalse(self.approvals)
    def test_model_multiple_mutations_refused(self):
        a=self.fake_agent([self.response(("create_folder",{"path":"a"}),("create_folder",{"path":"b"})),self.response(("create_folder",{"path":"a"}),("create_folder",{"path":"b"}))])
        self.assertIn("No verified tool executed",a.run("Create two directories"))
        self.assertFalse(self.approvals)
    def test_named_downloads_model_cannot_write_wrong_scope(self):
        downloads=self.base/"Downloads";downloads.mkdir()
        a=self.fake_agent([self.response(("create_folder",{"path":"new"})),self.response(text="Done")])
        with patch("shurai.system.downloads_folder",return_value=downloads):
            out=a.run("Make a directory for worksheets inside my Downloads")
        self.assertIn("No verified tool executed",out);self.assertFalse((downloads/"new").exists());self.assertFalse((self.root/"new").exists())
        self.assertNotIn("create_folder",[t["function"]["name"] for t in self.requests[0]["tools"]])
    def test_last_verified_location_does_not_need_model(self):
        a=Agent(self.store,Settings(scope=str(self.root),provider="commands"),"",self.approve,self.stop,lambda *a:None)
        a.run("create a folder called FolderA")
        self.assertIn(str(self.root/"FolderA"),a.run("gimme the path to it"))
        self.assertTrue(a.used_tools)
    def test_general_question_not_project_action(self):
        self.assertIsNone(local_intent("organize project ideas for my essay"))
    def test_educational_chat_has_no_tools(self):
        a=self.fake_agent([self.response(text="A tree is a data structure.")])
        self.assertEqual(a.run("Explain a binary tree"),"A tree is a data structure.")
        self.assertNotIn("tools",self.requests[0]);self.assertFalse(a.used_tools)
    def test_scope_no_remote_or_relative(self):
        with self.assertRaises(Denied):root_path("workspace")
    def test_screen_image_roundtrip(self):
        from PIL import Image
        import io
        im=Image.new("RGB",(2200,1600),"blue")
        with Image.open(io.BytesIO(media.image_bytes(im))) as decoded:
            self.assertLessEqual(decoded.width,1800);self.assertLessEqual(decoded.height,1400)
    def test_forbidden_speech_script(self):
        with self.assertRaises(ValueError):media.speech_process("arbitrary script",self.stop)
    def test_workflow_stops_after_rejected_step(self):
        def ask(name,preview,stop):return name=="workflow"
        out=workflows.run_workflow("Synthetic",[{"tool":"set_reminder","args":{"minutes":1,"text":"Study"}}],Settings(scope=str(self.root)),self.store,self.stop,ask,lambda *a:None)
        self.assertIn("stopped after 0",out);self.assertEqual(self.store.reminders(),[])
