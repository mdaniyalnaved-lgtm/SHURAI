from __future__ import annotations
import os, hashlib, json, csv, shutil, uuid, itertools, zipfile, stat, sys
from pathlib import Path
from .policy import scoped, root_path, fingerprint, linklike, sensitive, Denied, check_cancel, TEXT_EXTS, redact
from collections import defaultdict

MAX_FILES=2500
MAX_SCAN_BYTES=32*1024*1024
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
    for directory,dirs,files in os.walk(base,followlinks=False):
        check_cancel(stop)
        dirs[:]=[d for d in sorted(dirs) if not sensitive(d) and not linklike(Path(directory)/d)]
        for name in sorted(files):
            check_cancel(stop)
            count+=1
            if count>limit: return
            try:
                p=scoped(base,str((Path(directory)/name).relative_to(base)))
                if p.is_file(): yield p
            except (OSError,Denied): continue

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
                    raw=p.read_bytes()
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
                    while chunk:=f.read(65536):
                        check_cancel(stop); h.update(chunk)
                used+=size
                groups[(size,h.hexdigest())].append(redact(p.relative_to(base).as_posix()))
            except OSError: pass
    return {"groups":[{"bytes_each":k[0],"files":v} for k,v in groups.items() if len(v)>1][:25],
            "note":"SHA-256, bounded scan; no files deleted."}

def organization_plan(root,stop):
    base=root_path(root); moves=[]
    for p in itertools.islice(base.iterdir(),MAX_FILES):
        check_cancel(stop)
        try:
            p=scoped(base,p.name)
            if not p.is_file():continue
            cat=next((c for c,exts in CATEGORIES.items() if p.suffix.lower() in exts),None)
            if not cat:continue
            dest=scoped(base,cat+"/"+p.name,exists=False)
            if dest.exists() or (dest.parent.exists() and not dest.parent.is_dir()):continue
            moves.append({"from":p.name,"to":dest.relative_to(base).as_posix(),"fingerprint":fingerprint(p)})
            if len(moves)>=40:break
        except (OSError,Denied):continue
    return moves

def move_fingerprint(base, path, stop):
    """Existing file identity, or a bounded full tree digest for project directories."""
    if path.is_file():
        return fingerprint(path)
    if not path.is_dir():
        raise Denied("Not a regular file or directory.")
    entries = []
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
                if total > 128*1024*1024:
                    raise Denied("Project exceeds safe verification size.")
                h = hashlib.sha256()
                with p.open("rb") as f:
                    while chunk := f.read(65536):
                        check_cancel(stop)
                        h.update(chunk)
                if fingerprint(p) != [st.st_size, st.st_mtime_ns, st.st_ino]:
                    raise Denied("Project file changed during verification.")
                entries.append([p.relative_to(path).as_posix(), fingerprint(p), h.hexdigest()])
            else:
                raise Denied("Project contains a non-regular entry.")
    return {"directory": fingerprint(path), "tree": hashlib.sha256(json.dumps(sorted(entries), ensure_ascii=False).encode()).hexdigest()}


def move_no_overwrite(src,dst):
    if dst.exists() or os.path.lexists(dst): raise Denied("Destination already exists.")
    if not dst.parent.exists(): dst.parent.mkdir(parents=True)
    directory = src.is_dir()
    if os.name=="nt":
        os.rename(src,dst) # Windows rename fails rather than replacing destination.
    elif directory:
        # Linux atomic no-replace rename; never use an overwriting fallback.
        if not sys.platform.startswith("linux"):
            raise Denied("Safe directory rename is unavailable on this OS.")
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        rename = getattr(libc, "renameat2", None)
        if rename is None:
            raise Denied("Safe directory rename is unavailable on this filesystem.")
        if rename(-100, os.fsencode(src), -100, os.fsencode(dst), 1):
            raise OSError(ctypes.get_errno(), "Safe directory rename failed.")
    else:
        os.link(src,dst)
        try: src.unlink()
        except OSError:
            dst.unlink()
            raise
    if src.exists() or (not dst.is_dir() if directory else not dst.is_file()): raise RuntimeError("Move verification failed.")

def execute_plan(root,moves,store,stop):
    base=root_path(root); token=uuid.uuid4().hex[:12]; done=[]
    # Record planned paths before mutation for manual recovery after a crash.
    store.save_undo(token,str(base),{"planned":moves,"completed":done},"in_progress")
    try:
        for item in moves:
            check_cancel(stop)
            src=scoped(base,item["from"])
            dst=scoped(base,item["to"],exists=False)
            if move_fingerprint(base,src,stop)!=item["fingerprint"]: raise Denied("Source changed since preview.")
            move_no_overwrite(src,dst)
            done.append({**item,"fingerprint":item["fingerprint"]})
            store.save_undo(token,str(base),{"planned":moves,"completed":done},"in_progress")
            if move_fingerprint(base,dst,stop)!=item["fingerprint"]: raise Denied("Destination verification failed.")
    except Exception:
        store.save_undo(token,str(base),{"planned":moves,"completed":done},"ready" if done else "failed")
        raise RuntimeError(f"Stopped after {len(done)} moves. Recovery journal: {token}.")
    store.save_undo(token,str(base),{"planned":moves,"completed":done},"ready")
    return {"moved":len(done),"undo_id":token,"verified":True,"files":done}

def undo_preview(root,store,token,stop=None):
    if stop is None:
        from threading import Event
        stop=Event()
    base=root_path(root); row=store.undo_row(token)
    if not row or row["state"]!="ready" or row["root"]!=str(base): raise Denied("No matching recoverable move journal.")
    data=json.loads(row["payload"])["completed"]
    for item in data:
        src=scoped(base,item["to"])
        dst=scoped(base,item["from"],exists=False)
        if dst.exists() or move_fingerprint(base,src,stop)!=item["fingerprint"]: raise Denied("File changed or original path occupied.")
    return data

def undo(root,store,token,plan,stop):
    base=root_path(root); remaining=list(plan)
    try:
        for item in reversed(plan):
            check_cancel(stop)
            src=scoped(base,item["to"]); dst=scoped(base,item["from"],exists=False)
            if move_fingerprint(base,src,stop)!=item["fingerprint"]: raise Denied("File changed after preview.")
            move_no_overwrite(src,dst)
            remaining.pop()
            store.save_undo(token,str(base),{"planned":plan,"completed":remaining},"ready" if remaining else "undone")
    except Exception:
        raise RuntimeError(f"Undo stopped; remaining journal: {token}.")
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
