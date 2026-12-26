from __future__ import annotations
import json, uuid
from .tools import Registry
from .policy import ApprovalBroker,check_cancel,Denied,Cancelled,redact

# Editable data, not executable code. Only these existing scoped tools may run.
ALLOWED={"system_status","top_memory_apps","find_files","find_recent_files","find_duplicates","preview_organization","set_reminder","open_application","inspect_dataset"}

def validate_steps(steps,registry):
    if not isinstance(steps,list) or not 1<=len(steps)<=10:raise ValueError("Workflow must contain 1–10 steps.")
    for step in steps:
        if not isinstance(step,dict) or set(step)!={"tool","args"} or step["tool"] not in ALLOWED:
            raise Denied("Unsupported workflow step.")
        registry.tools[step["tool"]].validate(step["args"])

def run_workflow(name,steps,settings,store,stop,ask,emit):
    id=uuid.uuid4().hex[:12];store.task(id,"Local workflow")
    def event(kind,tool):
        store.event(id,kind,tool);store.status(id,"approval" if kind=="approval" else "running")
        emit("status",f"{kind.title()} · {tool}")
    broker=ApprovalBroker(ask,stop,settings.mode,event)
    reg=Registry(settings.scope,store,broker,stop,False,settings.memory)
    out=[]
    try:
        validate_steps(steps,reg)
        broker.authorize("workflow",{"name":name},{"steps":steps,"note":"Each sensitive step is approved again."},"write")
        for step in steps:
            check_cancel(stop);tool=step["tool"];event("tool",tool)
            result=reg.execute(tool,step["args"]);event("verified",tool)
            out.append(tool+"\n"+redact(json.dumps(result,ensure_ascii=False,indent=2))[:3000])
        store.status(id,"completed");emit("status","Workflow completed")
        return "\n\n".join(out)
    except (Denied,Cancelled,ValueError,OSError,RuntimeError,ImportError) as e:
        store.status(id,"cancelled" if stop.is_set() else "failed")
        return f"Workflow stopped after {len(out)} of {len(steps)} steps: {redact(e)}\n\n"+"\n\n".join(out)

def save_workflow(store,name,steps):
    if not name.strip() or len(name)>80:raise ValueError("Name must be 1–80 characters.")
    with store.db() as db:
        db.execute("INSERT OR REPLACE INTO workflows(name,steps) VALUES(?,?)",(name,json.dumps(steps,ensure_ascii=False)))

def list_workflows(store):
    return [{"name":r["name"],"steps":json.loads(r["steps"])} for r in store.query("SELECT * FROM workflows ORDER BY name")]

def delete_workflow(store,name):
    with store.db() as db:db.execute("DELETE FROM workflows WHERE name=?",(name,))
