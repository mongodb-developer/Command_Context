"""Create a local development .env using masked prompts (no key printing)."""
from getpass import getpass
from pathlib import Path
import os

path=Path(__file__).resolve().parent/".env"
if path.exists():
    raise SystemExit("Existing runtime .env was not overwritten. Edit it privately or remove it explicitly.")
print("Agent Engine local dev requires a private .env on disk.")
print("Use only a demo Atlas database/user and non-production keys.")
if input("Create local .env (mode 0600)? [y/N] ").strip().lower()!="y":
    raise SystemExit("Cancelled.")
def secret(label):
    value=getpass(label).strip()
    if not value or any(c in value for c in ("\n","\r","'","$")):
        raise SystemExit("Empty or unsupported value; percent-encode URI credentials, and configure other special values privately.")
    return value

uri=secret("Atlas URI (mongodb+srv://…): ")
if not uri.startswith(("mongodb+srv://","mongodb://")):
    raise SystemExit("Expected a MongoDB connection URI.")
llm=secret("OpenAI API key: ")
voyage=secret("Voyage API key (native memory): ")
model=input("OpenAI model [gpt-5.4-mini]: ").strip() or "gpt-5.4-mini"
if not all(c.isalnum() or c in "-._:" for c in model):
    raise SystemExit("Invalid model ID.")
values={"MONGODB_URI":uri,"CONTEXT_ATLAS_URI":uri,"LLM_API_KEY":llm,
        "LLM_MODEL":model,"VOYAGE_API_KEY":voyage}
fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,"w") as f:
    for k,v in values.items():
        f.write(f"{k}='{v}'\n")
print("Created private runtime .env. It is ignored by Git. Do not share generated runtime env files.")
