"""Standalone script to sanity-check Azure OpenAI using the OpenAI-compatible
v1 API surface exposed by Azure AI Foundry (client.responses.create).

Loads credentials directly from backend/.env via dotenv_values() (not
load_dotenv()+os.getenv()) so it always reflects what's actually written in
the file, regardless of any same-named variable already set elsewhere in the
environment.

Run from the backend/ directory:
    venv/Scripts/python.exe check_azure_openai.py
"""

from dotenv import dotenv_values
from openai import OpenAI

env = dotenv_values(".env")

endpoint = env.get("LLM_API_BASE_URL", "").rstrip("/") + "/openai/v1"
deployment_name = env.get("LLM_MODEL_NAME", "")
api_key = env.get("LLM_API_KEY", "")

print("endpoint:       ", endpoint)
print("deployment_name:", deployment_name)
masked = f"{api_key[:6]}...{api_key[-6:]}" if api_key else "(empty)"
print("api_key:        ", masked, f"(len={len(api_key)})")
print()

client = OpenAI(base_url=endpoint, api_key=api_key)

response = client.responses.create(
  model=deployment_name,
  input="What is the capital of France?",
)

print(f"answer: {response.output[0]}")
