import json
import requests
import yaml

# -----------------------------
# CONFIG
# -----------------------------
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "mistral"

INPUT_FILE = "apigee_input.json"
OUTPUT_FILE = "kong_output.yaml"


# -----------------------------
# LOAD APIGEE INPUT
# -----------------------------
with open(INPUT_FILE, "r") as f:
    apigee_json = json.load(f)


# -----------------------------
# PROMPT TEMPLATE
# -----------------------------
def build_prompt(apigee_data):
    return f"""
You are an API gateway migration expert.

Convert the given Apigee configuration JSON into a Kong declarative YAML config.

Mapping rules:
- VerifyAPIKey → key-auth plugin
- SpikeArrest → rate-limiting plugin (convert rate like 10ps → second=10)
- AssignMessage → request-transformer (add headers)

Instructions:
- Create ONE service
- Add route using basePath
- Attach plugins at service level
- Output ONLY valid YAML (no explanation)

Apigee Input:
{json.dumps(apigee_data, indent=2)}
"""


# -----------------------------
# CALL OLLAMA
# -----------------------------
def call_ollama(prompt):
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False
        }
    )
    response.raise_for_status()
    return response.json()["response"]


# -----------------------------
# MAIN EXECUTION
# -----------------------------
prompt = build_prompt(apigee_json)

print("Calling Ollama...")

kong_yaml_text = call_ollama(prompt)

# -----------------------------
# CLEAN + VALIDATE YAML
# -----------------------------
def clean_yaml(text):
    # remove accidental markdown blocks if model adds them
    text = text.replace("```yaml", "").replace("```", "").strip()
    return text

kong_yaml_text = clean_yaml(kong_yaml_text)

# Validate YAML
try:
    kong_yaml = yaml.safe_load(kong_yaml_text)
except yaml.YAMLError as e:
    print("YAML parsing failed:", e)
    print("Raw output:\n", kong_yaml_text)
    exit(1)

# -----------------------------
# SAVE OUTPUT
# -----------------------------
with open(OUTPUT_FILE, "w") as f:
    yaml.dump(kong_yaml, f, sort_keys=False)

print(f"✅ Kong config generated: {OUTPUT_FILE}")