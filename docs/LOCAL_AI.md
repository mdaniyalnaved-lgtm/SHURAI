# Free local AI with Ollama

SHURAI v0.2.0 defaults to local inference. Ollama provides a local HTTP API at 127.0.0.1:11434. There is no API key, cloud usage fee, or provider message quota with these locally installed models. Your device's compute, memory, power and per-task limits still apply. The model needs a one-time download and can then work without internet. Local answers are not equal in quality to a large hosted model.

## Recommended for a Windows laptop with an RTX 4060 Laptop GPU (8 GB VRAM)
| Model | Approximate model download | Capabilities | Use |
|---|---:|---|---|
| qwen3-vl:4b-instruct | 3.3 GB | Text, vision, tool calling | Default; leaves more memory headroom |
| qwen3:4b | 2.5 GB | Text, tool calling | Faster/smaller text-only alternative |
| qwen3:8b | 5.2 GB | Text, tool calling | Larger text-only model |
| qwen3-vl:8b-instruct | 6.2 GB | Text, vision, tool calling | More demanding; may spill into system RAM |

The install itself and model runtime need additional disk space and RAM/VRAM. Close demanding apps during inference if needed. Larger models can be slower on the laptop; exact GPU utilization is not verified.

## Setup
1. Download or update the official Windows Ollama app at https://ollama.com/download/windows. Open it.
2. Run `ollama pull qwen3-vl:4b-instruct` in PowerShell. Alternatively run setup_local_ai.bat.
3. Open SHURAI, select ollama and your downloaded model in Settings, save, then type `test local AI`.
4. To see installed/running models, use `ollama list` or `ollama ps` in PowerShell.

If the local provider cannot connect, make sure Ollama is running in the Windows tray. If the model is missing, copy the displayed pull command. Do not expose the local API to the network. The app always uses a fixed loopback address and the four supported on-device tags; it does not send your cloud credentials or request cloud models. If you want to disable Ollama cloud features at the server level as well, use Ollama's official local-only settings in its FAQ.

## Privacy and controls
- All local AI requests and approved tool results go only to the Ollama service on the same machine.
- Model tool proposals still pass the existing registry, scope and approval broker. No arbitrary shell, credential access or remote control.
- Do not treat model answers as verified facts. The model can hallucinate or propose an invalid action. Never approve an unexpected file operation.
- Screen images are reviewed and cropped before processing; the selected provider is explicitly shown.
- Local chat supports streaming, tools, four recent context messages, a bounded 8,192-token context and 2,500-token generation cap, at most 6 reasoning rounds/8 tool calls. These task limits protect performance, not a daily quota.
- Research uses live cloud web search only when OpenAI is explicitly selected and the user approves that request. No local request auto-falls back to a paid provider.
- Offline mode blocks cloud reasoning but permits the local Ollama model. Choose commands in Settings to disable model inference entirely.
- Local server is not an OS security sandbox; keep Windows controls enabled and Ollama binding on loopback.

## Official references (checked during development)
- https://docs.ollama.com/windows
- https://docs.ollama.com/gpu
- https://docs.ollama.com/capabilities/tool-calling
- https://docs.ollama.com/capabilities/streaming
- https://docs.ollama.com/api/tags
- https://docs.ollama.com/faq
- https://ollama.com/library/qwen3
- https://ollama.com/library/qwen3-vl/tags
