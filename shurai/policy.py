from __future__ import annotations
import os, stat, hashlib, json, time, re
from pathlib import Path, PureWindowsPath

class Denied(RuntimeError): pass
class Cancelled(RuntimeError): pass
def check_cancel(event):
    if event.is_set(): raise Cancelled("Task stopped.")

# Treat this as defense in depth, not a full OS sandbox. Do not scope whole drives/home.
BLOCKED_PARTS = {".git",".ssh",".gnupg",".aws",".azure",".config",".venv","venv","node_modules",
                 "appdata","windows","program files","program files (x86)","programdata","system volume information",
                 "credentials","cookies","login data","recycle.bin","$recycle.bin","user data","profiles",
                 "site-packages","local settings","credential manager"}
BLOCKED_EXTS = {".env",".pem",".key",".pfx",".p12",".kdbx",".ost",".pst",".lnk",".url",".exe",".dll",".msi",".bat",".cmd",".ps1",".reg",".scr"}
TEXT_EXTS = {".txt",".md",".csv",".json",".py",".js",".ts",".html",".css",".c",".cpp",".h",".sql",".yaml",".yml",".log"}

def sensitive(name):
    n=name.casefold()
    return n.startswith(".") or n in BLOCKED_PARTS or any(w in n for w in ("password","credential","secret","token","api_key","apikey","authenticator","parental")) or Path(n).suffix in BLOCKED_EXTS

def linklike(p):
    s=p.lstat()
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s,"st_file_attributes",0)&0x400)

def root_path(p):
    if not p: raise Denied("Choose a specific project or Downloads folder in Settings first.")
    if os.name=="nt" and str(p).startswith(("\\\\","//")):raise Denied("Network shares are not supported.")
    p=Path(p)
    if not p.is_absolute():raise Denied("Choose an absolute folder in Settings; relative roots are not supported.")
    p=p.absolute()
    if p == Path(p.anchor) or p.resolve()==Path.home().resolve() or p.resolve() in Path.home().resolve().parents or not p.is_dir():
        raise Denied("Choose a specific existing folder, not an entire drive or home directory.")
    if (os.name=="nt" and len(p.parts)<=2) or any(sensitive(part) for part in p.parts[1:]):
        raise Denied("Protected or hidden folder.")
    for item in [p,*p.parents]:
        if linklike(item): raise Denied("Linked or redirected folders are not supported.")
    return p.resolve(strict=True)

def scoped(root, rel, *, exists=True):
    if not isinstance(rel,str) or len(rel)>400 or "\x00" in rel: raise Denied("Invalid relative path.")
    # Both path grammars are checked even when tests run on Linux.
    w=PureWindowsPath(rel)
    if w.drive or w.root or Path(rel).is_absolute(): raise Denied("Absolute paths are not allowed.")
    parts=rel.replace("\\","/").split("/")
    if rel in (".",""): parts=[]
    current=root_path(root)
    base=current
    for part in parts:
        if not part or part in (".","..") or sensitive(part) or part.endswith((" ",".")) or ":" in part or PureWindowsPath(part).is_reserved():
            raise Denied("Unsafe or protected path.")
        current=current / part
        if os.path.lexists(current):
            if linklike(current): raise Denied("Links/junctions are not allowed.")
            if current.is_file() and current.stat().st_nlink>1: raise Denied("Hard-linked files are not allowed.")
    if not current.resolve().is_relative_to(base): raise Denied("Path escapes scope.")
    if exists and not current.exists(): raise Denied("Path does not exist.")
    return current

def fingerprint(path):
    s=path.stat()
    return [s.st_size,s.st_mtime_ns,s.st_ino]

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

SECRET_RE=re.compile(r"(?i)(?:sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9_]{20,}|(?:api[_ -]?key|password|secret|token)\s*[:=]\s*[^\s,;]{5,})")
def redact(text): return SECRET_RE.sub("[redacted]",str(text))
def looks_secret(text): return bool(SECRET_RE.search(text))

class ApprovalBroker:
    """The callback is supplied exclusively by the local UI, never the model."""
    def __init__(self, ask, stop, mode="Assist", event=lambda *a:None, clock=time.monotonic):
        self.ask=ask; self.stop=stop; self.mode=mode; self.event=event; self.clock=clock
    def authorize(self,name,args,preview,level):
        check_cancel(self.stop)
        if self.mode=="Conversation": raise Denied("Conversation mode disables tools.")
        if level=="write" and self.mode=="Observe": raise Denied("Observe mode is read-only.")
        if self.mode=="Plan" and level=="write": raise Denied("Plan mode cannot execute changes.")
        if level!="public":
            snapshot=digest([name,args,preview])
            expiry=self.clock()+90
            self.event("approval",name)
            if not self.ask(name,preview,self.stop): raise Denied("Not approved.")
            check_cancel(self.stop)
            if self.clock()>expiry or digest([name,args,preview])!=snapshot: raise Denied("Approval expired or changed.")
        self.event("authorized",name)
