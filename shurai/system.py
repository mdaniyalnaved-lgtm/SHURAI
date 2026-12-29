import os, platform, shutil, subprocess, time
from pathlib import Path

def diagnostics():
    import psutil
    v=psutil.virtual_memory(); disk=psutil.disk_usage(str(Path.home()))
    try: bat=psutil.sensors_battery()
    except (OSError,AttributeError):bat=None
    try: net=psutil.net_io_counters()
    except (OSError,AttributeError):net=None
    result={"os":platform.platform(),"cpu_percent":psutil.cpu_percent(interval=.15),"cpu_threads":psutil.cpu_count(),
            "ram_percent":v.percent,"ram_used_gb":round(v.used/2**30,2),"ram_total_gb":round(v.total/2**30,2),
            "disk_percent":disk.percent,"disk_free_gb":round(disk.free/2**30,2),
            "battery_percent":bat.percent if bat else None,"plugged_in":bat.power_plugged if bat else None,
            "network_sent_mb":round(net.bytes_sent/2**20,1) if net else None,"network_received_mb":round(net.bytes_recv/2**20,1) if net else None}
    try:
        if os.name=="nt":
            paths=[Path(os.environ.get("WINDIR","C:/Windows"))/"System32/nvidia-smi.exe",Path(os.environ.get("ProgramFiles","C:/Program Files"))/"NVIDIA Corporation/NVSMI/nvidia-smi.exe"]
            exe=next((str(p) for p in paths if p.is_file()),None)
        else:exe=shutil.which("nvidia-smi")
        if exe:
            r=subprocess.run([exe,"--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu","--format=csv,noheader,nounits"],
                    capture_output=True,text=True,timeout=3,creationflags=0x08000000 if os.name=="nt" else 0)
            if r.returncode==0:result["gpu"]=r.stdout.strip()[:500]
    except (OSError,subprocess.TimeoutExpired):pass
    result.setdefault("gpu","Unavailable (NVIDIA driver or nvidia-smi missing)")
    return result

def top_processes():
    import psutil
    procs=[]
    for p in psutil.process_iter(["name","memory_info"]):
        try:procs.append({"name":p.info["name"],"ram_mb":round(p.info["memory_info"].rss/2**20,1)})
        except (AttributeError,psutil.Error):continue
    return sorted(procs,key=lambda p:p["ram_mb"],reverse=True)[:12]

def application(name):
    if os.name!="nt": raise RuntimeError("App launch is Windows-only.")
    win=Path(os.environ.get("WINDIR","C:/Windows"))
    pf=Path(os.environ.get("ProgramFiles","C:/Program Files"))
    local=Path(os.environ.get("LOCALAPPDATA","C:/not-installed"))
    choices={
      "notepad":[win/"System32/notepad.exe"],"calculator":[win/"System32/calc.exe"],
      "explorer":[win/"explorer.exe"],"paint":[win/"System32/mspaint.exe"],
      "vscode":[pf/"Microsoft VS Code/Code.exe",local/"Programs/Microsoft VS Code/Code.exe"],
    }
    if name not in choices:raise ValueError("Unknown app alias.")
    path=next((p for p in choices[name] if p.is_file()),None)
    if not path:raise RuntimeError("Application not found in its expected installation path.")
    return path

def launch(name):
    path=application(name)
    p=subprocess.Popen([str(path)],cwd=str(path.parent),shell=False)
    time.sleep(.25)
    rc=p.poll()
    if rc not in (None,0):raise RuntimeError("Application returned a nonzero exit code.")
    return {"application":name,"pid":p.pid,"status":"Launch accepted by OS; window visibility is not verified."}


def downloads_folder():
    """Resolve the OS Downloads known folder rather than guessing a username."""
    from .policy import root_path
    candidate=Path.home()/"Downloads"
    if os.name=="nt":
        import ctypes
        import uuid
        from ctypes import wintypes
        class GUID(ctypes.Structure):
            _fields_=[("Data1",wintypes.DWORD),("Data2",wintypes.WORD),
                      ("Data3",wintypes.WORD),("Data4",ctypes.c_ubyte*8)]
        folder_id=GUID.from_buffer_copy(uuid.UUID("374de290-123f-4565-9164-39c4925e467b").bytes_le)
        result=ctypes.c_wchar_p()
        getter=ctypes.windll.shell32.SHGetKnownFolderPath
        getter.argtypes=[ctypes.POINTER(GUID),wintypes.DWORD,wintypes.HANDLE,ctypes.POINTER(ctypes.c_wchar_p)]
        getter.restype=ctypes.c_long
        try:
            if getter(ctypes.byref(folder_id),0,None,ctypes.byref(result))!=0 or not result.value:
                raise RuntimeError("Windows could not resolve Downloads. Choose a specific folder in Settings.")
            candidate=Path(result.value)
        finally:
            if result:
                free=ctypes.windll.ole32.CoTaskMemFree
                free.argtypes=[ctypes.c_void_p];free.restype=None
                free(ctypes.cast(result,ctypes.c_void_p))
    try:return root_path(candidate)
    except (OSError,RuntimeError) as e:
        raise RuntimeError("Downloads folder is missing, redirected or protected. Choose a specific permitted folder in Settings.") from e

def open_folder(root):
    from .policy import root_path
    path=root_path(root)
    if os.name!="nt":raise RuntimeError("File Explorer launch is Windows-only.")
    # Pass the validated directory as a path to an OS handler, not shell code.
    os.startfile(str(path),"open")
    return {"folder":str(path),"status":"Open request passed to Windows File Explorer. Window visibility is not verified."}
