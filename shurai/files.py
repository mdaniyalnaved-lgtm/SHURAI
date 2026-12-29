from __future__ import annotations
import os, hashlib, json, csv, shutil, uuid, itertools, zipfile, stat, sys
from pathlib import Path
from .policy import scoped, root_path, fingerprint, linklike, sensitive, Denied, check_cancel, TEXT_EXTS, redact
from collections import defaultdict

MAX_FILES=2500
MAX_SCAN_BYTES=32*1024*1024
MAX_MOVE_BYTES=128*1024*1024
MAX_PLAN_BYTES=256*1024*1024
CATEGORIES={
    "Documents":{".pdf",".docx",".doc",".txt",".md",".rtf",".pptx",".xlsx",".csv"},
    "Images":{".png",".jpg",".jpeg",".webp",".gif",".bmp",".svg"},
    "Media":{".mp4",".mov",".mkv",".mp3",".wav",".flac"},
    "Archives":{".zip",".7z",".rar",".tar",".gz"},
    "Code":{".py",".js",".ts",".c",".cpp",".html",".css",".json",".sql"},
}

def walk(root,stop,limit=MAX_FILES):
    base=root_path(root)
    count=0
    # Count directories as well as files, and bound directory enumeration.
    # os.walk could traverse an unlimited tree of empty directories.
    pending=[base]
    while pending and count<limit:
        check_cancel(stop)
        directory=pending.pop()
        try:
            with os.scandir(directory) as it:
                entries=[]
                for entry in it:
                    check_cancel(stop)
                    if count>=limit:break
                    count+=1
                    entries.append(entry.name)
            for name in sorted(entries,key=str.casefold):
                check_cancel(stop)
                try:
                    p=scoped(base,str((directory/name).relative_to(base)))
                    if p.is_dir():pending.append(p)
                    elif p.is_file():yield p
                except (OSError,Denied):continue
        except OSError:continue

def search(root,query,stop,content=False):
    base=root_path(root); found=[]; read_bytes=0
    terms=query.casefold().split()[:12]
    if not terms: raise ValueError("Search query is empty.")
    for p in walk(base,stop):
        rel=p.relative_to(base).as_posix()
        hit=all(t in rel.casefold() for t in terms)
        if not hit and content and p.suffix.lower() in TEXT_EXTS and read_bytes<MAX_SCAN_BYTES:
            try:
                if p.stat().st_size<=128_000:
                    with p.open("rb") as f:raw=f.read(min(128_000,MAX_SCAN_BYTES-read_bytes))
                    read_bytes+=len(raw)
                    hit=all(t in raw.decode("utf-8",errors="replace").casefold() for t in terms)
            except OSError: pass
        if hit:
            found.append({"path":redact(rel),"bytes":p.stat().st_size,"modified_epoch":p.stat().st_mtime})
            if len(found)>=30: break
    return {"matches":found,"note":"Bounded scan: up to 2500 entries; content search supports small UTF-8 text files."}

def read_text(path):
    if path.stat().st_size>4_000_000: raise Denied("File too large for this reader (4 MB limit).")
    ext=path.suffix.lower()
    if ext in (".docx",".pptx",".xlsx"):
        with zipfile.ZipFile(path) as archive:
            entries=archive.infolist()
            if len(entries)>2500 or sum(e.file_size for e in entries)>32_000_000:
                raise Denied("Document archive exceeds expanded size limit.")
    if ext in TEXT_EXTS:
        return path.read_text(encoding="utf-8",errors="replace")[:10000]
    if ext==".pdf":
        from pypdf import PdfReader
        reader=PdfReader(path)
        if reader.is_encrypted: raise Denied("Encrypted documents are not supported.")
        return "\n".join(f"[Page {i+1}] "+(p.extract_text() or "")[:5000] for i,p in enumerate(itertools.islice(reader.pages,8)))[:10000]
    if ext==".docx":
        from docx import Document
        return "\n".join(p.text for p in Document(path).paragraphs)[:10000]
    if ext==".pptx":
        from pptx import Presentation
        return "\n".join(f"[Slide {i+1}] "+ " ".join(s.text for s in slide.shapes if s.has_text_frame) for i,slide in enumerate(Presentation(path).slides))[:10000]
    if ext==".xlsx":
        from openpyxl import load_workbook
        wb=load_workbook(path,read_only=True,data_only=True,keep_links=False)
        try:
            lines=[]
            for sheet in wb.worksheets[:4]:
                lines.append(f"[Sheet {sheet.title}]")
                lines.extend(" | ".join(str(c or "")[:180] for c in row) for row in sheet.iter_rows(max_row=30,max_col=12,values_only=True))
            return "\n".join(lines)[:10000]
        finally: wb.close()
    raise Denied("Unsupported document format.")

def duplicates(root,stop):
    base=root_path(root); sizes=defaultdict(list); used=0; groups=defaultdict(list)
    for p in walk(base,stop):
        try:
            size=p.stat().st_size
            if 0<size<=32*1024*1024: sizes[size].append(p)
        except OSError: pass
    for size,paths in sizes.items():
        if len(paths)<2:continue
        for p in paths:
            check_cancel(stop)
            if used+size>128*1024*1024: break
            h=hashlib.sha256()
            try:
                with p.open("rb") as f:
                    actual=0
                    while chunk:=f.read(65536):
                        check_cancel(stop);actual+=len(chunk)
                        if actual>size or used+actual>128*1024*1024:break
                        h.update(chunk)
                used+=actual
                if actual!=size or p.stat().st_size!=size:continue
                groups[(size,h.hexdigest())].append(redact(p.relative_to(base).as_posix()))
            except OSError: pass
    return {"groups":[{"bytes_each":k[0],"files":v} for k,v in groups.items() if len(v)>1][:25],
            "note":"SHA-256, bounded scan; no files deleted."}

def organization_plan(root,stop):
    base=root_path(root); moves=[];used=0
    for p in itertools.islice(base.iterdir(),MAX_FILES):
        check_cancel(stop)
        try:
            p=scoped(base,p.name)
            if not p.is_file():continue
            cat=next((c for c,exts in CATEGORIES.items() if p.suffix.lower() in exts),None)
            if not cat:continue
            dest=scoped(base,cat+"/"+p.name,exists=False)
            if dest.exists() or (dest.parent.exists() and not dest.parent.is_dir()):continue
            fp=move_fingerprint(base,p,stop,MAX_PLAN_BYTES-used)
            used+=fingerprint_bytes(fp)
            moves.append({"from":p.name,"to":dest.relative_to(base).as_posix(),"fingerprint":fp})
            if len(moves)>=40 or used>=MAX_PLAN_BYTES:break
        except (OSError,Denied):continue
    return moves

def move_fingerprint(base, path, stop, max_bytes=None):
    """Existing file identity, or a bounded full tree digest for project directories."""
    cap=MAX_MOVE_BYTES if max_bytes is None else min(MAX_MOVE_BYTES,max_bytes)
    if path.is_file():
        before=fingerprint(path)
        if before[0]>cap:raise Denied("File exceeds safe verification size.")
        h=hashlib.sha256();size=0
        with path.open("rb") as f:
            while chunk:=f.read(65536):
                check_cancel(stop);size+=len(chunk)
                if size>cap:raise Denied("File exceeds safe verification size.")
                h.update(chunk)
        if size!=before[0] or fingerprint(path)!=before:raise Denied("File changed during verification.")
        return {"file":before,"sha256":h.hexdigest()}
    if not path.is_dir():
        raise Denied("Not a regular file or directory.")
    entries = []
    initial=fingerprint(path)
    count = total = 0
    def fail_walk(error):
        raise error
    for directory, dirs, names in os.walk(path, followlinks=False, onerror=fail_walk):
        check_cancel(stop)
        for name in sorted(dirs + names):
            check_cancel(stop)
            count += 1
            if count > MAX_FILES:
                raise Denied("Project exceeds safe entry limit.")
            p = scoped(base, str((Path(directory)/name).relative_to(base)))
            st = p.stat()
            if stat.S_ISDIR(st.st_mode):
                entries.append([p.relative_to(path).as_posix(), "directory", fingerprint(p)])
            elif stat.S_ISREG(st.st_mode):
                total += st.st_size
                if total > cap:
                    raise Denied("Project exceeds safe verification size.")
                h = hashlib.sha256()
                size=0
                with p.open("rb") as f:
                    while chunk := f.read(65536):
                        check_cancel(stop);size+=len(chunk)
                        if size>st.st_size:raise Denied("Project file changed during verification.")
                        h.update(chunk)
                if size!=st.st_size or fingerprint(p) != [st.st_size, st.st_mtime_ns, st.st_ino]:
                    raise Denied("Project file changed during verification.")
                entries.append([p.relative_to(path).as_posix(), fingerprint(p), h.hexdigest()])
            else:
                raise Denied("Project contains a non-regular entry.")
    if fingerprint(path)!=initial:raise Denied("Project directory changed during verification.")
    return {"directory": initial, "bytes":total, "tree": hashlib.sha256(json.dumps(sorted(entries), ensure_ascii=False).encode()).hexdigest()}


def fingerprint_bytes(fp):
    return fp.get("bytes",fp.get("file",[0])[0])

def move_no_overwrite(src,dst):
    if dst.exists() or os.path.lexists(dst): raise Denied("Destination already exists.")
    if not dst.parent.exists(): dst.parent.mkdir(parents=True)
    directory = src.is_dir()
    if os.name=="nt":
        os.rename(src,dst) # Windows rename fails rather than replacing destination.
    elif sys.platform.startswith("linux"):
        # Linux atomic no-replace rename for files AND directories.
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        rename = getattr(libc, "renameat2", None)
        if rename is None:
            raise Denied("Safe directory rename is unavailable on this filesystem.")
        if rename(-100, os.fsencode(src), -100, os.fsencode(dst), 1):
            raise OSError(ctypes.get_errno(), "Safe directory rename failed.")
    else:
        raise Denied("Safe no-overwrite rename is unavailable on this OS.")
    if src.exists() or (not dst.is_dir() if directory else not dst.is_file()): raise RuntimeError("Move verification failed.")

def matches_fingerprint(base,path,expected,stop):
    # Compatibility for v0.2.2 and older existing journals, which recorded
    # metadata-only fingerprints for single files. New plans always hash bytes.
    if isinstance(expected,list):
        return path.is_file() and fingerprint(path)==expected
    actual=move_fingerprint(base,path,stop)
    if "directory" in expected and "bytes" not in expected:actual.pop("bytes",None)
    return actual==expected

def check_move(base,item,stop,reverse=False):
    check_cancel(stop)
    src=scoped(base,item["to" if reverse else "from"])
    dst=scoped(base,item["from" if reverse else "to"],exists=False)
    if os.path.lexists(dst) or not matches_fingerprint(base,src,item["fingerprint"],stop):
        raise Denied("Source changed or destination occupied since preview.")
    return src,dst

def execute_plan(root,moves,store,stop):
    from .policy import Cancelled
    base=root_path(root); token=uuid.uuid4().hex[:12]; done=[]
    payload={"planned":moves,"completed":done}
    store.save_undo(token,str(base),payload,"in_progress")
    try:
        for item in moves:check_move(base,item,stop)
        for item in moves:
            src,dst=check_move(base,item,stop)
            move_no_overwrite(src,dst)
            done.append(item)
            store.save_undo(token,str(base),payload,"in_progress")
            if not matches_fingerprint(base,dst,item["fingerprint"],stop):
                raise Denied("Destination verification failed.")
    except Exception as exc:
        # Never silently discard an interrupted or partially completed journal.
        store.save_undo(token,str(base),payload,"ready" if done else "failed")
        message=f"Stopped after {len(done)} moves. Recovery journal: {token}. {exc}"
        if isinstance(exc,Cancelled):raise Cancelled(message) from exc
        raise RuntimeError(message) from exc
    store.save_undo(token,str(base),payload,"ready")
    return {"moved":len(done),"undo_id":token,"verified":True,"files":done}

def undo_preview(root,store,token,stop=None):
    if stop is None:
        from threading import Event
        stop=Event()
    base=root_path(root); row=store.undo_row(token)
    if not row or row["state"] not in ("ready","in_progress","undo_in_progress") or row["root"]!=str(base):
        raise Denied("No matching recoverable move journal.")
    payload=json.loads(row["payload"]);data=payload["completed"]
    # After a crash, an atomic rename may have occurred before the database
    # update. Infer only a uniquely identifiable, hash-verified new move.
    if row["state"]=="in_progress":
        data=[]
        for item in payload["planned"]:
            check_cancel(stop)
            src=scoped(base,item["from"],exists=False);dst=scoped(base,item["to"],exists=False)
            if src.exists() and not dst.exists():continue
            if not src.exists() and dst.exists() and (isinstance(item["fingerprint"],dict) or item in payload["completed"]):
                if matches_fingerprint(base,dst,item["fingerprint"],stop):
                    data.append(item);continue
            raise Denied("Interrupted journal has ambiguous or changed paths; no automatic undo.")
    elif row["state"]=="undo_in_progress":
        remaining=[]
        for item in data:
            src=scoped(base,item["to"],exists=False);dst=scoped(base,item["from"],exists=False)
            if src.exists() and not dst.exists():remaining.append(item)
            elif not src.exists() and dst.exists() and isinstance(item["fingerprint"],dict) and matches_fingerprint(base,dst,item["fingerprint"],stop):continue
            else:raise Denied("Interrupted undo has ambiguous or changed paths.")
        data=remaining
    if not data:raise Denied("No completed moves remain to undo.")
    for item in data:check_move(base,item,stop,reverse=True)
    return data

def undo(root,store,token,plan,stop):
    from .policy import Cancelled
    base=root_path(root); remaining=list(plan)
    try:
        # Recheck the approved recovery plan and all paths before mutation.
        if undo_preview(base,store,token,stop)!=plan:raise Denied("Recovery journal changed after approval.")
        store.save_undo(token,str(base),{"planned":plan,"completed":remaining},"undo_in_progress")
        for item in reversed(plan):
            src,dst=check_move(base,item,stop,reverse=True)
            move_no_overwrite(src,dst)
            if not matches_fingerprint(base,dst,item["fingerprint"],stop):raise Denied("Restore verification failed.")
            remaining.pop()
            store.save_undo(token,str(base),{"planned":plan,"completed":remaining},"undo_in_progress" if remaining else "undone")
    except Exception as exc:
        message=f"Undo stopped; remaining journal: {token}. {exc}"
        if isinstance(exc,Cancelled):raise Cancelled(message) from exc
        raise RuntimeError(message) from exc
    return {"restored":len(plan),"verified":True}

def recent(root,query,stop):
    base=root_path(root);result=[]
    for p in walk(base,stop):
        if query.casefold() not in p.name.casefold() and query!="*":continue
        try:
            stat=p.stat()
            result.append({"path":redact(p.relative_to(base).as_posix()),"modified_epoch":stat.st_mtime,"bytes":stat.st_size})
        except OSError:pass
    return {"files":sorted(result,key=lambda r:r["modified_epoch"],reverse=True)[:20]}


def list_pdf_files(root,stop):
    """Read filenames only; do not extract or upload document content."""
    base=root_path(root)
    matches=[]; folders={}; count=0
    for p in walk(base,stop):
        if p.suffix.casefold()!=".pdf":continue
        rel=p.relative_to(base)
        folder=redact(rel.parent.as_posix())
        folders[folder]=folders.get(folder,0)+1
        count+=1
        if len(matches)<250:
            matches.append(redact(rel.as_posix()))
    return {"matches":sorted(matches,key=str.casefold),"total_found":count,
            "folders":[{"path":k,"count":v} for k,v in sorted(folders.items(),key=lambda kv:kv[0].casefold())][:250],
            "folder_count":len(folders),"note":"Local scan of up to 2,500 entries; protected paths and links excluded. At most 250 files/folders displayed."}

def list_folder(root, stop):
    base=root_path(root); entries=[]
    for p in sorted(itertools.islice(base.iterdir(), MAX_FILES), key=lambda p:p.name.casefold()):
        check_cancel(stop)
        try:
            p=scoped(base,p.name)
            entries.append({"name":redact(p.name),"kind":"folder" if p.is_dir() else "file"})
        except (OSError,Denied):continue
        if len(entries)>=250:break
    return {"folder":str(base),"entries":entries,"note":"Up to 250 eligible top-level entries; protected paths and links excluded."}
