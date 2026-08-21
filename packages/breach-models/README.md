# breach-models

Normalized generation port (`ModelClient`). Business logic talks to roles, not llama.cpp, vLLM, or a provider SDK.

`MockModelClient` runs the CPU workflow without a GPU or model download. HTTP adapters live in `adapters/openai_compatible`. Coding roles must use that direct local endpoint path, never Switchyard.
