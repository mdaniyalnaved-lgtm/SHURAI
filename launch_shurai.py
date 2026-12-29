"""Entry point for both launcher and the portable PyInstaller build."""
import contextlib
import io
import sys
import os
import json
import traceback

def self_test():
    """No network, real credentials or user files. Exercise the frozen application."""
    from shurai.doctor import main as doctor
    from shurai.ui import App
    import tkinter as tk
    import tempfile, threading, time, re
    from pathlib import Path
    from shurai.config import Settings
    from shurai.storage import Store
    from shurai.tools import Registry
    from shurai.policy import ApprovalBroker
    from PIL import Image

    stages=[]
    def check(condition,message):
        if not condition:raise RuntimeError(message)
    def report(status,error=""):
        path=os.environ.get("SHURAI_SELF_TEST_REPORT")
        if path:Path(path).write_text(json.dumps({"status":status,"checks":stages,"error":error},indent=2),encoding="utf-8")
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            check(doctor()==0,"Dependency check failed")
        stages.append("Packaged dependency imports and system diagnostics")
        with tempfile.TemporaryDirectory(prefix="shurai-test-",dir=Path.cwd()) as tmp:
            base=Path(tmp);scope=base/"workspace";scope.mkdir();data=base/"data";data.mkdir()
            settings=Settings(scope=str(scope),provider="commands")
            settings.save(data/"settings.json")
            root=tk.Tk();callbacks=[]
            root.report_callback_exception=lambda typ,val,tb:callbacks.append(str(val))
            try:
                app=App(root,data=data);root.update()
                for page in ("Assistant","Tasks","System","Memory","Workflows","Reminders","Settings"):
                    app.show(page);root.update()
                    check(app.view==page and bool(app.body.winfo_children()),"Page failed: "+page)
                    if page=="System":
                        end=time.monotonic()+10
                        while len(app.system_panel.winfo_children())<2 and time.monotonic()<end:
                            root.update();time.sleep(.05)
                        check(len(app.system_panel.winfo_children())>=2,"System page did not populate")
                    stages.append("Rendered "+page+" page")
                app.show("Assistant")
                def submit(prompt,approve=True):
                    check(app.submit(prompt),"UI refused request: "+prompt)
                    deadline=time.monotonic()+15;approvals=0
                    while app.running and time.monotonic()<deadline:
                        root.update()
                        if app.approval:
                            approvals+=1;app.resolve_approval(approve)
                        time.sleep(.025)
                    root.update()
                    check(not app.running,"UI request timed out: "+prompt)
                    check(not callbacks,"Tk callback error: "+str(callbacks))
                    return app.transcript[-1][1],approvals
                answer,n=submit("create a folder called SmokeTest-v1.0.0")
                p=scope/"SmokeTest-v1.0.0"
                check(p.is_dir() and "Created and verified" in answer and n==1,"Approved creation failed")
                check(str(p) in submit("gimme the path to it")[0],"Last verified path failed")
                answer,n=submit("create a folder called DeniedFolder",False)
                check(not (scope/"DeniedFolder").exists() and n==1 and "Not approved" in answer,"Denied operation executed")
                app.mode.set("Observe");app.change_mode()
                answer,n=submit("create a folder called ObserveFolder")
                check(not (scope/"ObserveFolder").exists() and n==0,"Observe mode allowed write")
                app.mode.set("Assist");app.change_mode()
                stages.append("GUI approval, denial, read-only mode, verified path follow-up")
                (p/"pyproject.toml").write_text("[project]")
                answer,n=submit("preview projects")
                check("SmokeTest-v1.0.0" in answer and p.is_dir() and n==1,"Preview failed")
                answer,n=submit("group projects")
                destination=scope/"Projects"/"SmokeTest"/p.name
                check(not p.exists() and (destination/"pyproject.toml").is_file() and n==1,"Grouping failed")
                token=re.search(r"Undo using: undo ([0-9a-f]{12})",answer)
                check(token is not None,"Undo ID absent")
                answer,n=submit("undo "+token[1])
                check((p/"pyproject.toml").is_file() and not destination.exists() and n==1,"Undo failed")
                stages.append("GUI project preview, approved move, journal and undo")
                mixed={"sort-report.pdf":"PDF/sort-report.pdf","notes.docx":"DOCX/notes.docx","photo.png":"PNG/photo.png","clip.mp4":"MP4/clip.mp4","archive.zip":"ZIP/archive.zip","Documents/old.pdf":"PDF/old.pdf"}
                for source in mixed:
                    sample=scope/source;sample.parent.mkdir(parents=True,exist_ok=True);sample.write_bytes(source.encode())
                answer,n=submit("preview organization")
                check(n==1 and "Preview only" in answer and all(target in answer for target in mixed.values()) and all((scope/source).is_file() for source in mixed),"Format preview failed")
                answer,n=submit("sort them into folders")
                check(n==1 and all((scope/target).read_bytes()==source.encode() for source,target in mixed.items()),"Format sorting failed")
                token=re.search(r"Undo using: undo ([0-9a-f]{12})",answer)
                check(token is not None,"Format undo ID absent")
                answer,n=submit("undo "+token[1])
                check(n==1 and all((scope/source).read_bytes()==source.encode() for source in mixed),"Format undo failed")
                stages.append("GUI exact-extension preview, legacy category migration, approved sort and undo")
                # Synthetic preview only; no physical screen capture, mic or cloud.
                app.capture_busy=True;app.preview_screen(Image.new("RGB",(320,220),"blue"),"Synthetic preview")
                root.update();check(app.screen_preview is not None,"Image preview failed")
                app.emergency();root.update();check(not app.capture_busy and app.screen_preview is None,"STOP failed")
                stages.append("Synthetic screen preview, cancellation and no network")
                check(not callbacks,"Tk callback error: "+str(callbacks))
            finally:
                root.destroy()
            stop=threading.Event();r=Registry(str(scope),Store(base/"test.db"),ApprovalBroker(lambda *args:True,stop),stop)
            for name,body in (("report.docx","# SHURAI\nSynthetic report"),("table.xlsx","Name,Score\nAda,10"),("slides.pptx","Topic\n- Point"),("report.pdf","# Report\nSynthetic"),("table.csv","Name,Score\nAda,10")):
                output=r.execute("create_document",{"path":name,"body":body})
                check(output["verified"] and Path(output["path"]).is_file(),"Frozen document output failed")
                check(r.execute("read_document",{"path":name})["untrusted_document_excerpt"],"Frozen document read failed")
                stages.append("Frozen create/read "+Path(name).suffix)
            stats=r.execute("inspect_dataset",{"path":"table.xlsx"})
            check(stats["rows_analyzed"]==1,"Frozen workbook analysis failed")
            r.execute("set_reminder",{"minutes":5,"text":"Synthetic reminder"})
            r.execute("remember",{"text":"Synthetic preference"})
            check(r.execute("recall",{})["memories"]==["Synthetic preference"],"Frozen memory failed")
            stages.append("Frozen workbook analysis, reminder and preference storage")
        report("passed")
        return 0
    except Exception:
        report("failed",traceback.format_exc())
        return 1

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        raise SystemExit(self_test())
    from shurai.ui import main
    main()
