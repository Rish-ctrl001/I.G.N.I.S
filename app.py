import os, json
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
BASE = os.path.dirname(os.path.abspath(__file__))
MODEL = "llama-3.3-70b-versatile"
ACCESS_CODE = os.getenv("ACCESS_CODE", "")   # set this on the host so strangers can't use your Groq key
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
app = Flask(__name__, static_folder=os.path.join(BASE, "static"))
CORS(app)


@app.before_request
def guard():
    if request.method == "OPTIONS" or request.path in ("/", "/health") or request.path.startswith("/static"):
        return None
    if ACCESS_CODE and request.headers.get("X-Access-Code", "") != ACCESS_CODE:
        return jsonify(error="Access code required"), 401


def clean_facts(raw):
    if not isinstance(raw, list):
        return []
    return [x.strip()[:300] for x in raw if isinstance(x, str) and x.strip()][-100:]


def build_system(facts):
    with open(os.path.join(BASE, "memory.txt"), "r", encoding="utf-8") as f:
        base = f.read()
    learned = "\n".join("- " + x for x in facts) or "(nothing yet)"
    return f"""{base}

====================================================
## LEARNED FROM PAST CHATS (auto-updated; Rishit's latest message wins if they conflict)
====================================================
{learned}

Use what you know about Rishit only when it is relevant. Do not force personal references into unrelated answers. Keep responses focused and avoid unnecessary closing remarks."""


EXTRACT_PROMPT = """You maintain a memory of durable facts about Rishit.
Read the exchange and list NEW durable facts that Rishit himself stated: projects, decisions, constraints, preferences, goals, status changes (for example "IMU fixed", "dropped the solar tracker").
Rules: only facts from Rishit's own message, never the assistant's advice; skip questions, small talk and anything already known; one short sentence each, at most 3; never store passwords, API keys, ID numbers, or health or financial details.
Return JSON only: {"facts": ["..."]} with an empty list if there is nothing new."""


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/health")
def health():
    return jsonify(ok=True)


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify(error="Empty message"), 400
    history = [
        {"role": h["role"], "content": h["content"]}
        for h in (data.get("history") or [])[-20:]
        if isinstance(h, dict) and h.get("role") in ("user", "assistant") and isinstance(h.get("content"), str)
    ]
    try:
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": build_system(clean_facts(data.get("facts")))}]
            + history + [{"role": "user", "content": message}],
        )
        return jsonify(reply=resp.choices[0].message.content)
    except Exception as e:
        return jsonify(error=str(e)), 500


@app.route("/extract", methods=["POST"])
def extract():
    data = request.get_json(silent=True) or {}
    known = clean_facts(data.get("known"))
    try:
        r = client.chat.completions.create(
            model=MODEL, temperature=0, response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": EXTRACT_PROMPT},
                {"role": "user", "content": "Already known:\n" + ("\n".join("- " + k for k in known) or "(none)")
                 + "\n\nRishit said: " + str(data.get("message", ""))[:2000]
                 + "\n\nAssistant replied: " + str(data.get("reply", ""))[:2000]},
            ],
        )
        have = {k.lower() for k in known}
        new = [t.strip() for t in json.loads(r.choices[0].message.content).get("facts", [])
               if isinstance(t, str) and t.strip() and t.strip().lower() not in have]
        return jsonify(facts=new[:3])
    except Exception as e:
        return jsonify(facts=[], error=str(e))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
