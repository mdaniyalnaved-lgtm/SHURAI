import tempfile, json, threading, unittest, io
from pathlib import Path
from unittest.mock import patch
import httpx
from shurai.config import Settings, DEFAULT_LOCAL_MODEL, LOCAL_MODELS
from shurai.storage import Store
from shurai.ollama import Ollama, ORIGIN, native_messages
from shurai.provider import extract_text, ProviderError
from shurai.agent import Agent
from shurai.policy import Cancelled

def reply(text="",calls=None,reason="stop"):
    message={"role":"assistant","content":text}
    if calls:message["tool_calls"]=calls
    return {"message":message,"done":True,"done_reason":reason}

def call(name,args):
    return {"type":"function","function":{"name":name,"arguments":args}}

class LocalTests(unittest.TestCase):
    def setUp(self):
        # Use a dedicated folder in the checkout. Windows TEMP commonly lives
        # under protected AppData; do not weaken application scope policy for tests.
        self.tmp=tempfile.TemporaryDirectory(prefix="shurai-test-",dir=Path(__file__).resolve().parents[1])
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.scope=self.base/"workspace";self.scope.mkdir()
        self.store=Store(self.base/"local.db")
        self.stop=threading.Event()
        self.approvals=[];self.requests=[];self.chats=[]
    def settings(self,**kwargs):
        return Settings(scope=str(self.scope),**kwargs)
    def transport(self,responder,installed=True):
        def handle(req):
            self.assertEqual(str(req.url).split("/api/")[0],ORIGIN)
            self.assertNotIn("authorization",req.headers)
            self.requests.append(req.url.path)
            if req.url.path=="/api/tags":
                return httpx.Response(200,json={"models":[{"name":DEFAULT_LOCAL_MODEL},{"name":"qwen3:4b"}] if installed else []})
            self.assertEqual(req.url.path,"/api/chat")
            body=json.loads(req.content);self.chats.append(body)
            return responder(body)
        client=httpx.Client(transport=httpx.MockTransport(handle))
        self.addCleanup(client.close);return client
    def model(self,responder,settings=None,installed=True):
        return Ollama("never-send-cloud-key",settings or self.settings(),self.store,self.stop,self.transport(responder,installed))
    def agent(self,responder,settings=None,approve=True,installed=True):
        client=self.transport(responder,installed)
        def permission(name,preview,stop):
            self.approvals.append((name,preview));return approve
        return Agent(self.store,settings or self.settings(), "unused-cloud-secret",permission,self.stop,lambda *a:None,
                     provider_factory=lambda key,s,st,stop:Ollama(key,s,st,stop,client))
    def test_default_migrates_paid_to_local(self):
        f=self.base/"settings.json";f.write_text(json.dumps({"model":"gpt-6.1-terra","mode":"Assist","scope":str(self.scope)}))
        s=Settings.load(f)
        self.assertEqual(s.provider,"ollama");self.assertEqual(s.active_model,DEFAULT_LOCAL_MODEL)
        self.assertTrue(s.can_reason());self.assertEqual(s.scope,str(self.scope))
    def test_nonstream_chat_no_key_no_cost(self):
        p=self.model(lambda body:httpx.Response(200,json=reply("hello")),self.settings(streaming=False))
        r=p.request([{"role":"user","content":"Hi"}])
        self.assertEqual(extract_text(r),"hello")
        self.assertFalse(self.chats[0]["stream"]);self.assertEqual(self.chats[0]["model"],DEFAULT_LOCAL_MODEL)
        self.assertEqual(self.requests,["/api/tags","/api/chat"]);self.assertEqual(self.store.spent(),0)
    def test_streaming_accumulates_content_not_thinking(self):
        chunks=[{"message":{"thinking":"private thought","content":"Hello "},"done":False},reply("there")]
        p=self.model(lambda body:httpx.Response(200,text="\n".join(json.dumps(x) for x in chunks)))
        deltas=[];r=p.request([{"role":"user","content":"Hi"}],on_delta=deltas.append)
        self.assertEqual(deltas,["Hello ","there"]);self.assertEqual(extract_text(r),"Hello there")
        self.assertNotIn("private thought",json.dumps(r))
    def test_local_tools_and_exact_approval(self):
        def respond(body):
            if len(self.chats)==1:
                self.assertTrue(any(x["function"]["name"]=="create_document" for x in body["tools"]))
                self.assertNotIn("strict",body["tools"][0]["function"])
                return httpx.Response(200,json=reply(calls=[call("create_document",{"path":"notes.md","body":"# Study notes"})]))
            msg=body["messages"][-1]
            self.assertEqual(msg["role"],"tool");self.assertEqual(msg["tool_name"],"create_document")
            self.assertTrue(json.loads(msg["content"])["ok"])
            self.assertEqual(body["messages"][-2]["tool_calls"][0]["function"]["name"],"create_document")
            return httpx.Response(200,json=reply("Created notes.md."))
        result=self.agent(respond,self.settings(streaming=False)).run("Write a study notes document")
        self.assertIn("Created notes.md",result)
        self.assertEqual((self.scope/"notes.md").read_text(),"# Study notes")
        self.assertEqual(len(self.chats),1)
        self.assertEqual(len(self.approvals),1);self.assertEqual(self.approvals[0][0],"create_document")
        self.assertNotIn("Selected results will be sent to OpenAI",str(self.approvals))
        self.assertEqual(self.store.spent(),0)
    def test_denied_local_tool_cannot_write(self):
        def respond(body):
            if len(self.chats)==1:return httpx.Response(200,json=reply(calls=[call("create_document",{"path":"notes.md","body":"private"})]))
            self.assertFalse(json.loads(body["messages"][-1]["content"])["ok"])
            return httpx.Response(200,json=reply("Action denied."))
        result=self.agent(respond,self.settings(streaming=False),approve=False).run("Create a file")
        self.assertIn("Not approved",result);self.assertEqual(len(self.chats),1);self.assertFalse((self.scope/"notes.md").exists())
    def test_unknown_tool_rejected(self):
        def respond(body):
            if len(self.chats)==1:return httpx.Response(200,json=reply(calls=[call("shell",{"command":"echo unsafe"})]))
            self.assertIn("Unknown tool",body["messages"][-1]["content"])
            return httpx.Response(200,json=reply("Unavailable."))
        self.assertIn("No verified tool executed",self.agent(respond,self.settings(streaming=False)).run("Run an unknown tool"))
        self.assertEqual(len(self.chats),2)
        self.assertFalse(self.approvals)
    def test_conversation_cannot_call_tools(self):
        def respond(body):
            self.assertNotIn("tools",body)
            return httpx.Response(200,json=reply(calls=[call("create_document",{"path":"a.txt","body":"no"})]))
        r=self.agent(respond,self.settings(streaming=False,mode="Conversation")).run("Write a file")
        self.assertIn("tools were disabled",r);self.assertFalse((self.scope/"a.txt").exists())
    def test_missing_model_no_automatic_download_or_paid_fallback(self):
        r=self.agent(lambda body:self.fail("No chat should occur"),installed=False).run("Explain something")
        self.assertIn("ollama pull "+DEFAULT_LOCAL_MODEL,r);self.assertEqual(self.requests,["/api/tags"])
        self.assertEqual(self.store.spent(),0)
    def test_network_refusal(self):
        def handle(req):raise httpx.ConnectError("not running",request=req)
        client=httpx.Client(transport=httpx.MockTransport(handle));self.addCleanup(client.close)
        p=Ollama("",self.settings(),self.store,self.stop,client)
        with self.assertRaisesRegex(ProviderError,"Cannot connect"):p.request([{"role":"user","content":"Hi"}])
    def test_offline_with_local_reasoning(self):
        r=self.agent(lambda b:httpx.Response(200,json=reply("offline answer")),self.settings(mode="Offline",streaming=False)).run("Explain a binary tree")
        self.assertEqual(r,"offline answer")
    def test_research_does_not_call_paid_cloud(self):
        result=self.agent(lambda b:self.fail("No network"),self.settings()).run("Find recent news",research=True)
        self.assertIn("No paid fallback",result);self.assertEqual(self.requests,[])
    def test_vision_uses_local_image(self):
        def respond(body):
            self.assertNotIn("tools",body)
            self.assertEqual(body["messages"][-1]["images"],["YWJj"])
            return httpx.Response(200,json=reply("Visible screen contents."))
        result=self.agent(respond,self.settings(streaming=False)).run("What is visible?",image=b"abc")
        self.assertIn("Visible screen",result);self.assertEqual(self.store.spent(),0)
    def test_text_model_blocks_vision(self):
        result=self.agent(lambda b:self.fail("No network"),self.settings(local_model="qwen3:4b")).run("See image",image=b"abc")
        self.assertIn("vision model",result);self.assertEqual(self.requests,[])
    def test_local_test_connection(self):
        result=self.agent(lambda b:httpx.Response(200,json=reply("CONNECTION_OK")),self.settings()).run("test local AI",history=[("user","private history")])
        self.assertIn("no API charges",result)
        self.assertFalse(self.chats[0]["stream"]);self.assertNotIn("tools",self.chats[0])
        self.assertNotIn("private history",json.dumps(self.chats[0]))
    def test_commands_provider_no_model(self):
        r=Agent(self.store,self.settings(provider="commands"),"unused-paid-key",lambda *a:False,self.stop,lambda *a:None,provider_factory=lambda *a:self.fail("No provider")).run("Explain a graph")
        self.assertIn("Offline commands",r);self.assertEqual(self.store.spent(),0)
    def test_cancel_before_request(self):
        self.stop.set()
        p=self.model(lambda b:self.fail("No request"))
        with self.assertRaises(Cancelled):p.request([{"role":"user","content":"Hi"}])
        self.assertFalse(self.requests)
    def test_stream_incomplete_no_tool_execution(self):
        chunks=[{"message":{"tool_calls":[call("create_document",{"path":"a.txt","body":"no"})]},"done":False}]
        r=self.agent(lambda b:httpx.Response(200,text=json.dumps(chunks[0]))).run("Create a file")
        self.assertIn("before completion",r);self.assertFalse(self.approvals);self.assertFalse((self.scope/"a.txt").exists())
    def test_bad_tool_argument_fails_closed(self):
        r=self.agent(lambda b:httpx.Response(200,json=reply(calls=[call("create_document","not-an-object")])),self.settings(streaming=False)).run("Create a file")
        self.assertIn("Malformed",r);self.assertFalse(self.approvals)
    def test_text_only_action_claim_never_counts_as_execution(self):
        r=self.agent(lambda b:httpx.Response(200,json=reply("Created a folder at C:/Users/Public/Downloads/fake."))).run("Create a folder for me")
        self.assertIn("No verified tool executed",r)
        self.assertNotIn("Public",r)
        self.assertEqual(len(self.chats),2)
        self.assertFalse(self.approvals)
        self.assertEqual(self.store.tasks()[0]["status"],"failed")
    def test_schema_correction_then_real_tool(self):
        def respond(body):
            if len(self.chats)==1:
                return httpx.Response(200,json=reply(calls=[call("preview_organization",{"path":"C:/Users/Public/Downloads"})]))
            self.assertIn("Tool validation failed",body["messages"][-1]["content"])
            return httpx.Response(200,json=reply(calls=[call("preview_organization",{})]))
        (self.scope/"sample.pdf").write_bytes(b"pdf")
        result=self.agent(respond).run("Show how my stuff could be sorted")
        self.assertIn("sample.pdf",result)
        self.assertIn("Preview only",result)
        self.assertEqual(len(self.chats),2)
        self.assertTrue((self.scope/"sample.pdf").exists())
    def test_json_string_arguments_and_no_model_success_claim(self):
        result=self.agent(lambda b:httpx.Response(200,json=reply("I moved everything too!",[call("create_folder",json.dumps({"path":"new folder"}))]))).run("Make me a directory")
        self.assertIn(str(self.scope/"new folder"),result)
        self.assertNotIn("moved everything",result)
        self.assertTrue((self.scope/"new folder").is_dir())
        self.assertFalse(self.chats[0]["stream"])
        self.assertEqual(len(self.chats),1)
    def test_direct_folder_create_and_list_without_ollama(self):
        a=self.agent(lambda b:self.fail("Should not call model"))
        r=a.run('make a new folder called "danifolders"')
        self.assertIn(str(self.scope/"danifolders"),r)
        self.assertTrue((self.scope/"danifolders").is_dir())
        with patch("shurai.system.downloads_folder",return_value=self.scope):
            self.assertIn("danifolders",a.run("gime what is in my downloads folder"))
        self.assertEqual(self.requests,[])
    def test_local_model_rejects_cloud_tag(self):
        with self.assertRaises(ValueError):Settings(local_model="qwen3-vl:235b-cloud").validate()
    def test_token_limit_no_partial_tool(self):
        r=self.agent(lambda b:httpx.Response(200,json=reply(calls=[call("create_document",{"path":"a.txt","body":"no"})],reason="length")),self.settings(streaming=False)).run("Create a file")
        self.assertIn("output limit",r);self.assertFalse(self.approvals)

if __name__=="__main__":unittest.main()
