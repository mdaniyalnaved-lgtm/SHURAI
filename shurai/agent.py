from __future__ import annotations
import json,re,uuid,time
from .policy import ApprovalBroker,check_cancel,Denied,Cancelled,redact,looks_secret,root_path
from .tools import Registry
from .provider import OpenAI,extract_text,ProviderError
from .ollama import Ollama
from . import system

# Match explicit action requests, not general questions or quoted examples.
ACTION = re.compile(r"^(?:please\s+|can you\s+|could you\s+|i (?:just )?want you to\s+)*(?:create|make|open|move|organize|organise|group|sort|preview|list|find|show|gimme|gime|give me|locate|rename|delete|write|generate|run|check)\b",re.I)

def requires_tool(prompt):
    return bool(ACTION.match(prompt.strip()) and re.search(r"\b(?:folder|folders|directory|directories|file|files|downloads|desktop|document|spreadsheet|tool|system|app|application|projects?|reminder)\b",prompt,re.I) and not re.match(r"^(?:show|give|tell) (?:me )?(?:how|why|what (?:is|are))\b",prompt,re.I))

def local_intent(text):
    t=text.strip()
    t=re.sub(r"^(?:hey\s+)?shurai[,:]?\s+","",t,flags=re.I)
    low=t.casefold().rstrip("?.!")
    # Explicit local intents bypass small-model tool hallucinations. Mutations
    # still use the registry, selected scope and exact UI approval.
    request = re.sub(r"^(?:please\s+|can you\s+|could you\s+|i (?:just )?(?:want|wnat) you to\s+)+","",low)
    if request in ("open file explorer","open file explorer for me","open explorer","launch file explorer"):
        return "open_application",{"app":"explorer"}
    if re.fullmatch(r"(?:gime|gimme|give me|show me|show|list|tell me) (?:what(?: is|'s) in|(?:all )?(?:the )?(?:files|folders|contents)(?: (?:in|of))?) (?:my |the )?downloads(?: folder)?",request):
        return "downloads_list_folder",{}
    if request in ("list folder","list files","list folders","show folder contents","what is in my folder"):
        return "list_folder",{}
    if re.match(r"^(?:preview|group|organize|organise|sort)\b",request) and re.search(r"\bprojects?\b",request):
        name="preview_projects" if request.startswith("preview") else "group_projects"
        return ("downloads_"+name if re.search(r"\bdownloads\b",request) else name),{}
    if re.fullmatch(r"(?:preview|organize|organise|sort)(?: (?:my|the|perfectly|perfcetly))* downloads(?: folder)?",request) or re.fullmatch(r"(?:perfectly|perfcetly) organi[sz]e my downloads folder",request):
        return ("downloads_preview" if request.startswith("preview") else "downloads_organize"),{}
    if request in ("move files to categories","sort files into categories"):
        return "organize_folder",{}
    m=re.fullmatch(r'(?:make|create) (?:a )?(?:new )?folder (?:called|named) (.+?)(?: (?:in|inside) (?:my |the )?downloads(?: folder)?)?',t,re.I)
    if m:
        path=m[1].strip().strip('"').strip("'")
        # A named folder is one component, not a model-invented absolute path.
        if any(c in path for c in '\\/:"<>|?*') or re.search(r'\b(?:in|inside|on)\s+(?:my |the )?(?:desktop|documents|[a-z]+ folder)\b',path,re.I):
            return "create_folder",{"path":""}
        return ("downloads_create_folder" if re.search(r" (?:in|inside) (?:my |the )?downloads(?: folder)?$",t,re.I) else "create_folder"),{"path":path}
    if low in ("test api","test openai","test api connection","check api connection","test local ai","test model","test ollama"):return "test_api",{}
    if re.fullmatch(r"open (?:my |the )?downloads(?: folder| directory)?",low):
        return "open_downloads",{}
    if re.fullmatch(r"open (?:my |the |selected |permitted )?(?:folder|workspace)",low):
        return "open_local_folder",{}
    # Natural local filename queries keep private filesystem data off the cloud.
    if re.search(r"\bpdfs?\b",low) and re.match(r"^(?:gimme|give me|show me|show|list|find|locate|get me|what)\b",low) and (re.search(r"\bdownloads\b",low) or re.fullmatch(r"(?:gimme|give me|show me|show|list|find|locate|get me) (?:all |the |my )*(?:pdfs?|pdf (?:files|folders))(?: in (?:my |the |selected )?(?:folder|workspace))?",low)):
        return ("downloads_pdfs" if re.search(r"\bdownloads\b",low) else "list_pdf_files"),{}
    if re.fullmatch(r"(?:find|check|show|list) (?:all )?duplicates?(?: files)? (?:in|from) (?:my |the )?downloads(?: folder)?",low):
        return "downloads_duplicates",{}
    if low in ("system status","diagnostics","check my system","how much ram do i have","how much storage do i have left","show system stats","system stats"):
        return "system_status",{}
    if low in ("top processes","what is consuming my ram","what's consuming all my ram","show memory usage"):
        return "top_memory_apps",{}
    if low in ("find duplicates","find duplicate files","check duplicates"):return "find_duplicates",{}
    if low=="preview downloads":return "downloads_preview",{}
    if low in ("preview organization","preview organize folder"):return "preview_organization",{}
    if low in ("organize my downloads","organize downloads"):return "downloads_organize",{}
    if low in ("organize folder","organize my folder"):return "organize_folder",{}
    m=re.fullmatch(r"undo(?: organization)?\s+([0-9a-f]{12})",low)
    if m:return "undo_organization",{"undo_id":m[1]}
    m=re.fullmatch(r"open\s+(notepad|calculator|explorer|paint|vs code|vscode)",low)
    if m:return "open_application",{"app":m[1].replace(" ","")}
    m=re.match(r"^(?:search files for|find files about|find files named)\s+(.+)$",t,re.I)
    if m:return "find_files",{"query":m[1],"search_content":"yes"}
    m=re.match(r"^(?:analyze dataset|inspect dataset)\s+(.+)$",t,re.I)
    if m:return "inspect_dataset",{"path":m[1].strip('"')}
    if low in ("recent files","show recent files"):return "find_recent_files",{"query":"*"}
    m=re.match(r"^read document\s+(.+)$",t,re.I)
    if m:return "read_document",{"path":m[1].strip('"')}
    m=re.match(r"^remember\s+(.+)$",t,re.I)
    if m:return "remember",{"text":m[1]}
    if low in ("recall","show memories","what do you remember"):return "recall",{}
    m=re.fullmatch(r"remind me in (\d+) (minute|minutes|hour|hours|day|days) to (.+)",t,re.I)
    if m:
        return "set_reminder",{"minutes":int(m[1])*(60 if m[2].lower().startswith("hour") else 1440 if m[2].lower().startswith("day") else 1),"text":m[3]}
    return None

def format_local(name,result):
    if name=="system_status":
        return f"CPU: {result['cpu_percent']}%\nRAM: {result['ram_used_gb']} / {result['ram_total_gb']} GB ({result['ram_percent']}%)\nFree storage: {result['disk_free_gb']} GB\nBattery: {result['battery_percent']}%\nGPU: {result['gpu']}"
    if name=="top_memory_apps":return "\n".join(f"{r['name']}: {r['ram_mb']} MB" for r in result)
    if name=="list_pdf_files":
        total=result["total_found"]
        if not total:return "No PDF files found in the scanned folder. "+result["note"]
        grouped="\n".join(f"• {r['path']} ({r['count']} PDF{'s' if r['count']!=1 else ''})" for r in result["folders"])
        paths="\n".join("• "+p for p in result["matches"])
        return f"Found {total} PDF file(s) in {result['folder_count']} folder(s).\n\nFolders containing PDFs:\n{grouped}\n\nPDF files:\n{paths}\n\n"+result["note"]
    if name=="open_local_folder":return f"Requested File Explorer to open {result['folder']}. {result['status']}"
    if name=="find_files":return ("\n".join(f"• {r['path']} ({r['bytes']} bytes)" for r in result["matches"]) or "No matches found.")+"\n"+result["note"]
    if name in ("organize_folder","group_projects"):
        return f"Moved {result['moved']} items."+(f" Undo using: undo {result['undo_id']}" if "undo_id" in result else "")+"\n"+json.dumps(result,indent=2,ensure_ascii=False)
    if name in ("preview_organization","preview_projects"):
        return ("\n".join(f"{r['from']} → {r['to']}" for r in result["moves"]) or "Nothing to organize.")+("\n"+json.dumps({"skipped":result["skipped"],"note":result["note"]},ensure_ascii=False,indent=2) if "skipped" in result else "")+"\nPreview only — nothing moved."
    if name=="create_folder":return "Created and verified folder: "+result["path"]
    if name=="create_document":return "Created "+result["file"]+" ("+str(result["bytes"])+" bytes; verified)."
    if name=="list_folder":return "Folder: "+result["folder"]+"\n"+"\n".join(f"• [{r['kind']}] {r['name']}" for r in result["entries"])+"\n"+result["note"]
    if name=="read_document":return result["untrusted_document_excerpt"]
    return json.dumps(result,indent=2,ensure_ascii=False)

class Agent:
    def __init__(self,store,settings,key,ask,stop,emit,provider_factory=None):
        self.store=store;self.settings=settings;self.key=key;self.ask=ask;self.stop=stop;self.emit=emit;self.provider_factory=provider_factory or (Ollama if settings.provider=="ollama" else OpenAI)
    def run(self,prompt,history=(),research=False,image=None):
        id=uuid.uuid4().hex[:12]
        # Store task category, not sensitive prompt or tool results.
        self.store.task(id,"Screen analysis" if image else "Web research" if research else "Assistant request")
        def event(kind,name):
            self.store.event(id,kind,name)
            self.store.status(id,"approval" if kind=="approval" else "running")
            self.emit("status",f"{kind.replace('_',' ').title()} · {name.replace('_',' ')}")
        broker=ApprovalBroker(self.ask,self.stop,self.settings.mode,event)
        provider=None; status="failed"
        try:
            if looks_secret(prompt):raise Denied("Possible secret detected. Remove it from your request.")
            if len(prompt)>16000:raise Denied("Request too long; limit is 16,000 characters.")
            local=local_intent(prompt) if not research and not image else None
            if self.settings.mode=="Conversation" and local and local[0]!="test_api":local=None
            use_local_model=self.settings.provider=="ollama"
            can_reason=self.settings.can_reason(self.key)
            if research and use_local_model:
                raise Denied("Live web search is not available with local Ollama. Normal chat and desktop tools have no per-request charges. No paid fallback was used.")
            if local and local[0]=="test_api":
                if not can_reason:
                    raise Denied("Select Ollama in Settings, or configure the optional OpenAI provider in a non-Offline mode.")
                provider=self.provider_factory("" if use_local_model else self.key,self.settings,self.store,self.stop)
                self.emit("status","Testing "+("local Ollama" if use_local_model else "API")+" without tools or history")
                response=provider.request([{"role":"user","content":"Reply with CONNECTION_OK."}],[],streaming=False)
                reply=("Local AI connection test succeeded (no API charges). Model: " if use_local_model else "API connection test succeeded (non-streaming). Model: ")+self.settings.active_model+"\n"+(extract_text(response) or "Response received.")
            elif local:
                name,args=local
                scope=self.settings.scope
                if name=="open_downloads" or name.startswith("downloads_") or (name=="find_duplicates" and not scope):
                    download_scope=str(system.downloads_folder())
                    if name in ("downloads_organize","downloads_group_projects","downloads_create_folder") and (not scope or root_path(scope)!=root_path(download_scope)):
                        raise Denied("Select Downloads as your permitted folder in Settings before organizing it.")
                    scope=download_scope
                    name={"open_downloads":"open_local_folder","downloads_pdfs":"list_pdf_files","downloads_duplicates":"find_duplicates","downloads_preview":"preview_organization","downloads_organize":"organize_folder","downloads_list_folder":"list_folder","downloads_group_projects":"group_projects","downloads_preview_projects":"preview_projects","downloads_create_folder":"create_folder"}.get(name,name)
                if name=="create_folder" and not args.get("path"):raise Denied("Use a single folder name within the selected scope; choose its location in Settings.")
                reg=Registry(scope,self.store,broker,self.stop,False,self.settings.memory)
                event("tool",name)
                value=reg.open_local_folder() if name=="open_local_folder" else reg.execute(name,args)
                reply=format_local(name,value);event("verified",name)
                if name in ("preview_projects","group_projects","preview_organization","organize_folder"):reply="Folder: "+str(root_path(scope))+"\n"+reply
            elif not can_reason:
                if research or image:raise Denied("Choose a compatible reasoning provider in Settings.")
                if prompt.strip().casefold().rstrip("!.") in ("hello","hi","hey","good morning","good evening"):
                    reply="Hello. Local tools are ready. Try opening Downloads or checking your system."
                else:reply="Offline commands: open downloads folder; list folder; create folder called Notes; preview projects in downloads; group projects in downloads; list PDFs in downloads; find duplicates in downloads; system status; top processes; find files about recursion; find duplicates; preview organization; organize folder; open notepad; remember a preference; recall; remind me in 10 minutes to take a break. Select Ollama in Settings for free local natural-language reasoning."
            else:
                reg=Registry(self.settings.scope,self.store,broker,self.stop,not use_local_model,self.settings.memory)
                provider=self.provider_factory("" if use_local_model else self.key,self.settings,self.store,self.stop)
                # Research and vision are isolated from private tools and prior conversations.
                items=[] if research or image else [{"role":r,"content":redact(t)[:(2000 if use_local_model else 5000)]} for r,t in history[-(4 if use_local_model else 8):] if r in ("user","assistant")]
                items.append({"role":"user","content":prompt})
                if use_local_model and not research and not image and self.settings.mode!="Conversation":
                    reply, status=self.run_local_tools(provider,reg,items,prompt,event)
                    return reply
                deadline=time.monotonic()+(300 if use_local_model else 180); total_calls=0; seen=set()
                for _ in range(6):
                    check_cancel(self.stop)
                    if time.monotonic()>deadline:raise ProviderError("Task time budget reached.")
                    self.emit("status","Reasoning with "+self.settings.active_model)
                    response=provider.request(items,[] if research or image else reg.schemas(),
                          on_delta=lambda delta:self.emit("delta",delta),research=research,image=image)
                    calls=[x for x in response.get("output",[]) if x.get("type")=="function_call"]
                    if not calls:
                        reply=extract_text(response) or "The model returned no final text.";break
                    if research or image or self.settings.mode=="Conversation":raise Denied("Unexpected function call when tools are disabled.")
                    items.extend(response["output"])
                    for call in calls:
                        total_calls+=1
                        if total_calls>8:raise ProviderError("Task tool-call limit reached.")
                        check_cancel(self.stop)
                        name=call.get("name","");args={}
                        try:
                            args=json.loads(call.get("arguments",""))
                            signature=json.dumps([name,args],sort_keys=True)
                            if signature in seen:raise Denied("Repeated action blocked.")
                            seen.add(signature);event("tool",name if name in reg.tools else "unknown")
                            value=reg.execute(name,args)
                            event("verified",name)
                            payload={"ok":True,"result":value}
                        except Cancelled:raise
                        except (Denied,ValueError,RuntimeError,OSError,ImportError) as e:
                            event("blocked_or_failed",name if name in reg.tools else "unknown")
                            payload={"ok":False,"error":redact(str(e))[:400]}
                        encoded=redact(json.dumps(payload,ensure_ascii=False))
                        if len(encoded)>(12000 if use_local_model else 20000):
                            encoded=json.dumps({"ok":False,"error":"Tool result exceeded the context limit. Narrow the query."})
                        items.append({"type":"function_call_output","call_id":call["call_id"],"output":encoded})
                else:raise ProviderError("Task exceeded reasoning-step limit.")
            status="completed";return reply
        except Cancelled:
            status="cancelled";return "Stopped. Already completed actions are not automatically reversed."
        except (Denied,ProviderError,ValueError,RuntimeError,OSError,ImportError) as e:
            status="blocked" if isinstance(e,Denied) else "failed";return "SHURAI: "+redact(str(e))[:600]
        finally:
            if provider:provider.close()
            self.store.status(id,status)
            self.emit("status",status.title())


    def run_local_tools(self,provider,reg,items,prompt,event):
        """Model proposes; registry authorizes; only receipts describe execution."""
        schemas=reg.schemas()
        seen=set(); receipts=[]; errors=[]; total=0
        deadline=time.monotonic()+300
        # At most three requests, one corrective round when no action was
        # authorized. Do not reattempt rejected or failed filesystem writes.
        correction_used=False
        for _ in range(3):
            check_cancel(self.stop)
            if time.monotonic()>deadline:break
            self.emit("status","Reasoning with "+self.settings.active_model)
            response=provider.request(items,schemas,streaming=False)
            calls=[x for x in response.get("output",[]) if x.get("type")=="function_call"]
            if not calls:
                if receipts or errors or correction_used:break
                if requires_tool(prompt) and not correction_used:
                    correction_used=True
                    items.append({"role":"user","content":"Your previous response executed no tool. If this is a supported action, emit an actual tool call with the exact schema; otherwise do not claim execution."})
                    continue
                if requires_tool(prompt):
                    return "SHURAI: No verified tool executed. Try a supported command or choose the permitted folder in Settings.","failed"
                # Mark plain model output as conversation, not execution.
                answer=extract_text(response) or "The model returned no text."
                if re.search(r"\b(?:created|moved|opened|executed|organized|organised)\b",answer,re.I):
                    answer="No desktop action was executed. The model produced text rather than an actual tool call."
                return answer,"completed"
            items.extend(response["output"])
            for call in calls:
                total+=1
                if total>8:break
                name=call.get("name","")
                try:
                    args=json.loads(call.get("arguments",""))
                    tool=reg.tools.get(name)
                    if not tool or name not in {x["name"] for x in schemas}:raise Denied("Unknown tool or disabled tool.")
                    tool.validate(args)
                    signature=json.dumps([name,args],sort_keys=True)
                    if signature in seen:raise Denied("Repeated action blocked.")
                except (Denied,ValueError,TypeError) as exc:
                    error=redact(str(exc))[:400]
                    event("blocked_or_failed",name if name in reg.tools else "unknown")
                    errors.append(error)
                    items.append({"type":"function_call_output","call_id":call["call_id"],"output":json.dumps({"ok":False,"error":error})})
                    break
                seen.add(signature)
                event("tool",name)
                try:
                    value=reg.execute(name,args)
                    event("verified",name)
                    receipts.append(format_local(name,value))
                    payload={"ok":True,"result":value}
                except Cancelled:raise
                except (Denied,ValueError,RuntimeError,OSError,ImportError) as exc:
                    event("blocked_or_failed",name)
                    error=redact(str(exc))[:400]
                    errors.append(error)
                    # A rejection, runtime failure or partial move must never be retried automatically.
                    return "\n".join(receipts+["SHURAI: "+error]),"blocked" if isinstance(exc,Denied) else "failed"
                # A verified write is terminal; no extra model call can invent
                # actions or turn a completed write into another write.
                if tool.level=="write":
                    return "\n".join(receipts+["Not executed: "+e for e in errors]),"completed"
                encoded=redact(json.dumps(payload,ensure_ascii=False))
                if len(encoded)>12000:encoded=json.dumps({"ok":False,"error":"Result too large for model context; actual output is displayed directly."})
                items.append({"type":"function_call_output","call_id":call["call_id"],"output":encoded})
            if errors:
                if receipts or correction_used:break
                correction_used=True
                # Keep only the original user request and a trusted correction,
                # not malformed assistant call history.
                items=[{"role":"user","content":prompt},{"role":"user","content":"Tool validation failed: "+errors[-1]+". Use an exact supplied schema. No action was executed."}]
                errors=[]
            elif receipts:
                # Read receipts are complete and authoritative. Do not allow a
                # model to turn untrusted file content into another action.
                break
        if receipts:return "\n".join(receipts+["Not executed: "+e for e in errors]),"completed"
        return "SHURAI: No verified tool executed. "+("; ".join(errors) or "Retry limit reached."),"failed"
