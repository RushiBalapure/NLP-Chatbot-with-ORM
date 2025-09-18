import os, json, re
from flask import Flask, request, jsonify
from flask_cors import CORS
from groq import Groq
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import sessionmaker, declarative_base
from pydantic import BaseModel, ValidationError
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv
# ---------- CONFIG ----------
load_dotenv()
DB_URL = os.environ.get("DATABASE_URL", "sqlite:///./chatbot_db.sqlite")
GROQ_KEY = os.environ.get("GROQ_API_KEY")
if not GROQ_KEY:
    raise RuntimeError("Set GROQ_API_KEY in the environment")

# --------- ORM -------------------
engine = create_engine(DB_URL, echo=False, connect_args={"check_same_thread": False} if "sqlite" in DB_URL else {})
SessionLocal =  sessionmaker(bind = engine)
Base = declarative_base()

class Employee(Base):
    __tablename__ = "employees"
    employee_id = Column(Integer, primary_key = True, index = True)
    name =  Column(String, nullable = False)
    department = Column(String, nullable = False)
    salary =  Column(Float, nullable = False)
    
Base.metadata.create_all(bind = engine)


#Seed small dataset ( only for first run)
def seed_if_empty():
    s = SessionLocal()
    if s.query(Employee).count() == 0:
        s.add_all([
            Employee(employee_id=1, name="Alice Johnson", department="Engineering", salary=90000.0),
            Employee(employee_id=2, name="Bob Singh", department="Sales", salary=60000.0),
            Employee(employee_id=3, name="Carol Lee", department="Engineering", salary=95000.0),
            Employee(employee_id=4, name="David Kumar", department="HR", salary=55000.0),
            Employee(employee_id=5, name="Eve Sharma", department="Sales", salary=62000.0),
        ])
        s.commit()
    s.close()
    
seed_if_empty()

# -------------- Allowlist ----------------------
ALLOWED_TABLES = {"employee": Employee}
ALLOWED_COLUMNS = {"employees": {"employee_id", "name", "department", "salary"}}
ALLOWED_ACTIONS = {"select"}

# ------------ Groq client ---------------------
client = Groq(api_key=GROQ_KEY)

# ---------- System prompt you send to Groq ----------
SYSTEM_PROMPT = """
You are a strict JSON-only translator for an 'employees' SQL database. 
When given a user's natural language request about the employees database, OUTPUT EXACTLY ONE JSON OBJECT and NOTHING ELSE (no explanation, no extra text).
The JSON must follow this schema (fields that aren't present may be omitted):

{
  "action": "select" | "unknown",
  "table": "employees",
  "columns": ["name","salary","department","employee_id"],
  "where": {"employee_id": 123, "name": "Bob Singh"},
  "limit": 1,
  "raw": "original user text (only if action is unknown)"
}

Rules:
- Only use these column names: employee_id, name, department, salary.
- If the user's request cannot be mapped exactly, return {"action":"unknown","raw":"<original user text>"}
- Do NOT produce SQL or any commentary. Output must be valid JSON.
"""

# ---------- Pydantic AST model ----------
class ASTModel(BaseModel):
    action: str
    table: Optional[str] = None
    columns: Optional[List[str]] = None
    where: Optional[Dict[str, Any]] = None
    limit: Optional[int] = None
    raw: Optional[str] = None
    
# ---------- Flask app ----------
app = Flask(__name__)
CORS(app)   # allow dev frontend; in prod restrict origins

def parse_groq_response_text(resp):
    try:
        content = None
        if hasattr(resp, "choices") and resp.choices:
            choice = resp.choices[0]
            if hasattr(choice, "message") and getattr(choice.message, "content", None):
                content = choice.message.content
        if content is None:
            content = json.dumps(resp) if isinstance(resp, dict) else str(resp)
    except Exception:
        content = str(resp)
    m = re.search(r"(\{[\s\S]*\})", content)
    if m:
        content = m.group(1)
    return content.strip()

@app.route("/api/chat", methods=["POST"])
def chat():
    payload = request.get_json() or {}
    prompt = payload.get("prompt", "")
    if not prompt:
        return jsonify({"error":"no prompt supplied"}), 400

    # 1) ask Groq to convert prompt -> JSON AST
    messages = [
        {"role":"system", "content": SYSTEM_PROMPT},
        {"role":"user", "content": prompt}
    ]
    try:
        completion = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=messages,
            temperature=1,
            max_completion_tokens=8192,
            top_p=1,
            reasoning_effort="medium",
            stream=True,
            stop=None
        )
    except Exception as e:
        return jsonify({"error":"groq call failed", "details": str(e)}), 500

    text = parse_groq_response_text(completion)

    # 2) parse JSON
    try:
        ast_obj = json.loads(text)
    except Exception:
        return jsonify({"error":"could not parse JSON from Groq", "model_text": text}), 400

    # 3) validate AST shape
    try:
        ast = ASTModel(**ast_obj)
    except ValidationError as ve:
        return jsonify({"error":"ast validation failed", "details": ve.errors(), "ast_raw": ast_obj}), 400

    # 4) Authorization / allowlist checks
    if ast.action not in ALLOWED_ACTIONS:
        return jsonify({"error":"action not allowed", "ast": ast.dict()}), 403
    if ast.table not in ALLOWED_TABLES:
        return jsonify({"error":"table not allowed", "ast": ast.dict()}), 403
    for c in (ast.columns or []):
        if c not in ALLOWED_COLUMNS[ast.table]:
            return jsonify({"error":f"column not allowed: {c}"}), 403

    # 5) Build safe ORM query (SQLAlchemy)
    db = SessionLocal()
    try:
        model = ALLOWED_TABLES[ast.table]
        query = db.query(model)
        # where clause
        if ast.where:
            for k,v in ast.where.items():
                if k not in ALLOWED_COLUMNS[ast.table]:
                    return jsonify({"error":f"where column not allowed: {k}"}), 403
                query = query.filter(getattr(model, k) == v)
        if ast.limit:
            query = query.limit(int(ast.limit))
        results = []
        if ast.columns:
            cols = [getattr(model, c) for c in ast.columns]
            rows = query.with_entities(*cols).all()
            for r in rows:
                # row may be tuple or single
                if len(ast.columns) == 1:
                    results.append({ast.columns[0]: r[0]})
                else:
                    results.append({ast.columns[i]: r[i] for i in range(len(ast.columns))})
        else:
            rows = query.all()
            for r in rows:
                results.append({c: getattr(r, c) for c in ALLOWED_COLUMNS[ast.table]})
    finally:
        db.close()

    return jsonify({"ast": ast.dict(), "results": results})


if __name__ == "__main__":
    app.run(debug = True)