"""Opt-in real model probe. Not part of the offline unittest suite."""
import sys, tempfile, threading, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image
from shurai.agent import Agent
from shurai.config import Settings,DEFAULT_LOCAL_MODEL
from shurai.ollama import Ollama
from shurai.provider import extract_text
from shurai.storage import Store
from shurai.media import image_bytes

def main():
    with tempfile.TemporaryDirectory(prefix="shurai-test-",dir=Path(__file__).resolve().parents[1]) as tmp:
        base=Path(tmp);scope=base/"workspace";scope.mkdir()
        store=Store(base/"journal.db");stop=threading.Event()
        settings=Settings(scope=str(scope),local_model=DEFAULT_LOCAL_MODEL,streaming=False)
        approved=[]
        def ask(name,preview,_):
            approved.append(name)
            if name=="create_folder":return preview["details"]["path"]==str(scope/"LiveProbe")
            if name=="list_folder":return True
            return False
        def status(kind,value):
            if kind=="status":print(value,flush=True)
        agent=Agent(store,settings,"",ask,stop,status)
        # Exact same default model used by the user's RTX laptop; live CPU backend.
        def check(label,condition,result):
            print(label+": "+("PASS" if condition else "FAIL")+" — "+str(result)[:500],flush=True)
            if not condition:raise RuntimeError(label+" failed")
        text=agent.run("test local AI")
        check("Live connection", "connection test succeeded" in text,text)
        # This phrasing does not match a deterministic local command;
        # it must result in a genuine native tool call and actual filesystem change.
        text=agent.run("Please use the create_folder tool to add a directory named LiveProbe within the selected workspace. Emit one tool call with path LiveProbe.")
        check("Live native write tool",(scope/"LiveProbe").is_dir() and "Created and verified" in text and approved==["create_folder"],text)
        text=agent.run("Please inspect the top-level entries of the selected workspace by calling list_folder without arguments.")
        check("Live native read tool","LiveProbe" in text and approved[-1:]==["list_folder"],text)
        text=agent.run("What solid color is this image? Answer in one word.",image=image_bytes(Image.new("RGB",(256,256),"blue")))
        check("Live vision","blue" in text.casefold(),text)
        check("No API charges",store.spent()==0,store.spent())
        print("LIVE_OLLAMA_PROBE_PASS",flush=True)
if __name__=="__main__":main()
