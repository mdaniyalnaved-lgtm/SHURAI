from __future__ import annotations
import json, os, platform
from dataclasses import dataclass, asdict
from pathlib import Path

MODELS = {"gpt-6-luna": (0.10, 0.50), "gpt-6.1-terra": (1.0, 5.0),
          "gpt-6.2-sol": (2.0, 10.0)}
MODES = ("Assist", "Conversation", "Observe", "Plan", "Offline")
PROVIDERS = ("ollama", "openai", "commands")
# Fixed local registry tags; never accept cloud tags, remote endpoints or arbitrary model paths.
LOCAL_MODELS = {
    "qwen3-vl:4b-instruct": {"vision": True, "size_gb": 3.3},
    "qwen3:4b": {"vision": False, "size_gb": 2.5},
    "qwen3:8b": {"vision": False, "size_gb": 5.2},
    "qwen3-vl:8b-instruct": {"vision": True, "size_gb": 6.2},
}
DEFAULT_LOCAL_MODEL = "qwen3-vl:4b-instruct"

def data_dir():
    return Path(os.getenv("LOCALAPPDATA", str(Path.home() / ".local/share"))) / "SHURAI"

@dataclass
class Settings:
    model: str = "gpt-6.1-terra"
    monthly_usd: float = 3.0
    scope: str = ""
    mode: str = "Assist"
    speak: bool = False
    memory: bool = True
    streaming: bool = True
    provider: str = "ollama"
    local_model: str = DEFAULT_LOCAL_MODEL

    @classmethod
    def load(cls, path: Path):
        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(obj, dict): return cls()
            s = cls(**{k:v for k,v in obj.items() if k in cls.__dataclass_fields__})
            s.validate()
            return s
        except (OSError, ValueError, TypeError):
            return cls()

    def validate(self):
        if self.provider not in PROVIDERS or self.local_model not in LOCAL_MODELS:
            raise ValueError("Unsupported provider or local model.")
        if self.model not in MODELS or self.mode not in MODES:
            raise ValueError("Unsupported model or mode")
        if type(self.monthly_usd) not in (int, float) or not 0 <= self.monthly_usd <= 100:
            raise ValueError("Budget must be between $0 and $100.")
        if type(self.scope) is not str or type(self.speak) is not bool or type(self.memory) is not bool or type(self.streaming) is not bool:
            raise ValueError("Invalid settings.")

    @property
    def active_model(self):
        return self.local_model if self.provider=="ollama" else self.model if self.provider=="openai" else "Local commands only"

    def can_reason(self,key=""):
        return self.provider=="ollama" or (self.provider=="openai" and self.mode!="Offline" and bool(key))

    def save(self, path):
        self.validate()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        tmp.replace(path)

class Secrets:
    """Use Windows Credential Manager explicitly, never a plaintext fallback."""
    def __init__(self):
        self._session = os.getenv("OPENAI_API_KEY", "")
        self._vault = None
        if platform.system() == "Windows":
            try:
                from keyring.backends.Windows import WinVaultKeyring
                self._vault = WinVaultKeyring()
            except ImportError:
                pass

    def get(self):
        if self._session: return self._session
        if self._vault:
            try:
                return self._vault.get_password("SHURAI", "openai") or ""
            except Exception:
                return ""
        return ""

    def set(self, key, persist=False):
        key = key.strip()
        if persist:
            if not self._vault:
                raise RuntimeError("Credential Manager unavailable; use session-only.")
            self._vault.set_password("SHURAI", "openai", key)
        self._session = key

    def clear(self):
        self._session = ""
        if self._vault:
            try:
                self._vault.delete_password("SHURAI", "openai")
            except Exception:
                if self._vault.get_password("SHURAI", "openai"):
                    raise RuntimeError("Could not remove saved credential.")
