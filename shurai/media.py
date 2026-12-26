"""Explicit, local-only media controls. No always-on capture."""
from __future__ import annotations
import io, os, subprocess, time, threading
from pathlib import Path

def capture_desktop():
    from PIL import ImageGrab
    image=ImageGrab.grab(all_screens=True)
    if image.width*image.height>50_000_000:raise RuntimeError("Capture too large.")
    return image.convert("RGB")

def image_bytes(image):
    image=image.copy();image.thumbnail((1800,1400))
    buf=io.BytesIO();image.convert("RGB").save(buf,format="JPEG",quality=84)
    return buf.getvalue()

def powershell():
    if os.name!="nt": raise RuntimeError("Local speech is supported on Windows only.")
    p=Path(os.environ.get("WINDIR","C:/Windows"))/"System32/WindowsPowerShell/v1.0/powershell.exe"
    if not p.is_file():raise RuntimeError("Windows PowerShell not found.")
    return str(p)

SPEAK=r"""$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Rate=0; [Console]::InputEncoding=[System.Text.UTF8Encoding]::new($false); $t=[Console]::In.ReadToEnd(); $s.Speak($t); $s.Dispose()"""
LISTEN=r"""$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Speech; [Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false); $r=New-Object System.Speech.Recognition.SpeechRecognitionEngine; $r.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar)); $r.SetInputToDefaultAudioDevice(); $r.InitialSilenceTimeout=[TimeSpan]::FromSeconds(8); $r.BabbleTimeout=[TimeSpan]::FromSeconds(3); $r.EndSilenceTimeout=[TimeSpan]::FromMilliseconds(650); $r.EndSilenceTimeoutAmbiguous=[TimeSpan]::FromMilliseconds(900); $a=$r.Recognize([TimeSpan]::FromSeconds(12)); if($null -ne $a){[Console]::Write($a.Text)}; $r.Dispose()"""

def speech_process(script,stop,input_text="",timeout=25):
    # No caller-provided command/script: these two constants are the only choices.
    if script not in (SPEAK,LISTEN):raise ValueError("Unsupported speech operation.")
    p=subprocess.Popen([powershell(),"-NoLogo","-NoProfile","-NonInteractive","-Command",script],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
    end=time.monotonic()+timeout; sent=False
    try:
        while time.monotonic()<end and not stop.is_set():
            try:
                out,err=p.communicate(input_text.encode("utf-8") if not sent else None,timeout=.3)
                if p.returncode:raise RuntimeError("Windows speech engine failed. Check speech language packs and microphone permissions.")
                return out.decode("utf-8",errors="replace").strip()
            except subprocess.TimeoutExpired:sent=True
        raise RuntimeError("Speech cancelled or timed out.")
    finally:
        if p.poll() is None:p.kill();p.communicate()

def listen(stop):return speech_process(LISTEN,stop,timeout=18)
def speak(text,stop):
    return speech_process(SPEAK,stop,input_text=text[:2600],timeout=100)
