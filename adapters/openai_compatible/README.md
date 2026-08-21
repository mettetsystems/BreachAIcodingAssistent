# openai_compatible adapter

Implements `ModelClient` over local OpenAI-compatible HTTP (`/v1/chat/completions`, `/v1/models`).

This is the coding-agent path. llama.cpp and vLLM speak the same protocol, so they do not need separate packages until they diverge. Tests use `httpx.MockTransport`. No official `openai` SDK.
