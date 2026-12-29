"""Budget-free local inference over the official native Ollama API.

Only the fixed loopback origin and explicitly supported on-disk model tags
are accepted. No credential, paid service, remote endpoint, or auto-fallback.
The agent receives the same normalized function calls as the cloud adapter.
"""
from __future__ import annotations
import base64, json, time, uuid, re
import httpx
from .config import LOCAL_MODELS
from .policy import check_cancel, redact
from .provider import SYSTEM, ProviderError

ORIGIN = "http://127.0.0.1:11434"
LOCAL_SYSTEM = SYSTEM + """
You use a local model. Do not imply that you accessed the internet.
Only call the tools actually supplied in this request, with the exact argument schema.
Keep actions small and prefer read-only checks first. If you need a private file,
ask permission through the available tool. If tools are absent, just answer in text.
"""

def _assistant_text(item):
    return "\n".join(str(c.get("text",c.get("refusal","")))
                     for c in item.get("content",[]) if isinstance(c,dict) and c.get("type") in ("output_text","refusal"))

def native_messages(items):
    """Translate the agent's provider-neutral history into Ollama messages."""
    messages=[{"role":"system","content":LOCAL_SYSTEM}]
    calls={}
    pending=None
    def flush():
        nonlocal pending
        if pending is not None:
            messages.append(pending);pending=None
    for item in items:
        kind=item.get("type")
        if kind=="message":
            flush()
            pending={"role":"assistant","content":_assistant_text(item)}
        elif kind=="function_call":
            if pending is None:pending={"role":"assistant","content":""}
            args=json.loads(item["arguments"])
            if not isinstance(args,dict):raise ProviderError("Invalid tool history.")
            name=item["name"];call_id=item["call_id"]
            calls[call_id]=name
            pending.setdefault("tool_calls",[]).append(
                {"type":"function","function":{"index":len(pending.get("tool_calls",[])),"name":name,"arguments":args}})
        elif kind=="function_call_output":
            flush()
            name=calls.pop(item.get("call_id"),None)
            if not name:raise ProviderError("Unexpected tool result in local conversation.")
            messages.append({"role":"tool","tool_name":name,"content":item["output"]})
        elif item.get("role") in ("user","assistant") and isinstance(item.get("content"),str):
            flush()
            messages.append({"role":item["role"],"content":item["content"]})
    flush()
    if calls:raise ProviderError("Missing tool results in local conversation.")
    return messages

def native_tools(tools):
    return [{"type":"function","function":{"name":s["name"],"description":s["description"],"parameters":s["parameters"]}}
            for s in tools if s.get("type")=="function"]

class Ollama:
    def __init__(self,key,settings,store,stop,client=None):
        # A cloud credential is never used by this adapter.
        self.settings=settings;self.stop=stop;self.model=settings.local_model
        if self.model not in LOCAL_MODELS:raise ProviderError("Select a supported local model in Settings.")
        self.client=client or httpx.Client(timeout=httpx.Timeout(120,connect=4),trust_env=False,follow_redirects=False)
        self.owned=client is None;self.checked=False
    def close(self):
        if self.owned:self.client.close()
    def ensure_installed(self):
        check_cancel(self.stop)
        if self.checked:return
        try:
            resp=self.client.get(ORIGIN+"/api/tags",timeout=8)
            if resp.status_code!=200:raise ProviderError("The Ollama local server did not return its installed-model list. Restart Ollama.")
            body=resp.json()
            if not isinstance(body,dict) or not isinstance(body.get("models"),list):
                raise ProviderError("Invalid Ollama model list. Update Ollama.")
        except (httpx.HTTPError,ValueError) as e:
            raise ProviderError("Cannot connect to Ollama at 127.0.0.1:11434. Install/open the Ollama Windows app, then try again.") from None
        models={str(m.get("model") or m.get("name")) for m in body["models"] if isinstance(m,dict)}
        if self.model not in models:
            raise ProviderError(f"Local model is not installed. Run in PowerShell: ollama pull {self.model}")
        self.checked=True
    def request(self,items,tools=(),on_delta=lambda s:None,research=False,image=None,streaming=None):
        check_cancel(self.stop)
        if research:raise ProviderError("Live web research is not available in free local mode. Normal chat, tools and supported vision stay local.")
        if image and not LOCAL_MODELS[self.model]["vision"]:raise ProviderError("Select a qwen3-vl vision model in Settings to analyze screenshots.")
        self.ensure_installed()
        if streaming is None:streaming=self.settings.streaming
        # Native tool decisions must be complete before any action or text is shown.
        if tools:streaming=False
        msgs=native_messages(items)
        schema=native_tools(tools)
        # Context and generation are deliberately capped for laptop GPUs. No usage/billing records.
        if len(json.dumps([msgs,schema],ensure_ascii=False).encode("utf-8"))>32_000:
            raise ProviderError("Local context is too long. Clear the conversation or ask a narrower question.")
        if image:
            if len(image)>5_000_000:raise ProviderError("Image exceeds the local size limit. Crop the screenshot.")
            msgs[-1]["images"]=[base64.b64encode(image).decode("ascii")]
        data={"model":self.model,"messages":msgs,"stream":bool(streaming),
              "options":{"num_ctx":8192,"num_predict":2500,"temperature":0.2},"keep_alive":"3m"}
        if schema:
            data["tools"]=schema
            data["options"]["temperature"]=0
            if not any(t["function"]["name"]=="create_document" for t in schema):data["options"]["num_predict"]=768
        # The plain text Qwen3 variants support disabling thinking; VL instruct tags do not need it.
        if self.model.startswith("qwen3:"):data["think"]=False
        content=[];raw_calls=[];done=False;total_chars=0;reason=None
        deadline=time.monotonic()+150
        def consume(chunk):
            nonlocal done,total_chars,reason
            check_cancel(self.stop)
            if time.monotonic()>deadline:raise ProviderError("Local model time limit reached. Try the 4B model or a shorter task.")
            if not isinstance(chunk,dict):raise ProviderError("Unexpected Ollama response.")
            if chunk.get("error"):
                raise ProviderError("Ollama: "+redact(str(chunk["error"]))[:300])
            msg=chunk.get("message") or {}
            if not isinstance(msg,dict):raise ProviderError("Unexpected Ollama message.")
            text=msg.get("content") or ""
            if not isinstance(text,str):raise ProviderError("Invalid local model content.")
            total_chars+=len(text)
            if total_chars>30_000:raise ProviderError("Local response exceeded the character limit.")
            if text:
                content.append(text)
                if streaming:on_delta(text)
            # The server may emit thinking fields; never expose or persist them.
            tc=msg.get("tool_calls") or []
            if not isinstance(tc,list):raise ProviderError("Invalid local tool call list.")
            if len(raw_calls)+len(tc)>8:raise ProviderError("Local tool call limit reached.")
            raw_calls.extend(tc)
            done=chunk.get("done") is True
            if done:reason=chunk.get("done_reason")
        try:
            with self.client.stream("POST",ORIGIN+"/api/chat",json=data) as resp:
                if resp.status_code!=200:
                    resp.read()
                    try:detail=resp.json()
                    except ValueError:detail={}
                    msg=detail.get("error","") if isinstance(detail,dict) else ""
                    raise ProviderError(f"Ollama request failed (HTTP {resp.status_code}). "+redact(msg)[:300])
                if streaming:
                    for line in resp.iter_lines():
                        check_cancel(self.stop)
                        if not line.strip():continue
                        if len(line)>1_000_000:raise ProviderError("Oversized local model response.")
                        try:chunk=json.loads(line)
                        except ValueError:raise ProviderError("Invalid local streaming response.") from None
                        consume(chunk)
                        if done:break
                else:
                    body=bytearray()
                    for part in resp.iter_bytes():
                        check_cancel(self.stop)
                        if time.monotonic()>deadline or len(body)+len(part)>1_000_000:raise ProviderError("Local response exceeded time or size limit.")
                        body.extend(part)
                    try:chunk=json.loads(body)
                    except ValueError:raise ProviderError("Invalid local model response.") from None
                    consume(chunk)
        except httpx.HTTPError:
            raise ProviderError("Ollama disconnected or timed out. Ensure it is running and try a smaller model or shorter prompt.") from None
        check_cancel(self.stop)
        if not done:raise ProviderError("Ollama response ended before completion. No proposed actions were executed.")
        if reason=="length":raise ProviderError("The local model reached its output limit. Ask a smaller question; no incomplete tool call was executed.")
        if raw_calls and not schema:raise ProviderError("The local model proposed a tool when tools were disabled. Nothing was executed.")
        output=[{"type":"message","content":[{"type":"output_text","text":"".join(content)}]}]
        for call in raw_calls:
            if not isinstance(call,dict) or not isinstance(call.get("function"),dict):
                raise ProviderError("Malformed local tool call; nothing was executed.")
            fn=call["function"]
            name=fn.get("name");args=fn.get("arguments")
            if isinstance(args,str):
                try:args=json.loads(args)
                except ValueError:raise ProviderError("Malformed local tool arguments; nothing was executed.") from None
            if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_]{1,64}",name) or not isinstance(args,dict):
                raise ProviderError("Malformed local tool arguments; nothing was executed.")
            encoded=json.dumps(args,ensure_ascii=False)
            if len(encoded)>28_000:raise ProviderError("Local tool arguments exceeded the limit.")
            output.append({"type":"function_call","name":name,"arguments":encoded,"call_id":"local_"+uuid.uuid4().hex})
        return {"status":"completed","output":output}
