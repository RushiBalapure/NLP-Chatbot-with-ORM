# 🧑‍💻 NLP Chatbot with Safe SQL (Groq + Flask + React)

This is a basic **NLP-powered chatbot** that connects to a SQL database.  
The chatbot uses the **Groq API** for natural language processing, with a **Flask backend** that securely translates user prompts into SQL queries.  
A **React frontend** provides a simple chat interface.  

---

## 🔑 Key Takeaway: ORM as a Safety Layer

Instead of directly converting a user prompt into an SQL query—which leaves the system highly vulnerable to **SQL injection attacks**—this project introduces an extra layer of security.

1. **Prompt → AST**  
   The user’s natural language prompt is first converted into an **AST (Abstract Syntax Tree)**.  
   The AST follows a fixed grammar, which acts as a controlled representation of the intended query.

2. **AST → ORM Query**  
   The AST is then translated into a safe query using an **ORM (Object-Relational Mapper)**.  
   Since the ORM enforces strict rules, only **verified and allowed operations** are executed.

---

## ✅ Example

- **Allowed Query:**  
  _“Get all employees from the comp department.”_  
  → Recognized as a valid **SELECT** query on the `employee` table → safely executed.

- **Blocked Query:**  
  _“DROP TABLE employee;”_  
  → Recognized as a **DROP** action → **not allowed** and **not executed**.

---

This extra validation step ensures that only safe, meaningful queries are run, while blocking malicious attempts.


# 🚀 Project Setup

## 1. Backend (Flask + SQLite + Groq)

### Step 1: Navigate to the backend folder
```bash
cd backend
```

###  Step 2: Create a virtual environment and activate it
```bash
# Linux / macOS
python3 -m venv venv
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### Step 3: Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Set your Groq API key
```bash
# Linux / macOS
export GROQ_API_KEY="your_api_key_here"

# Windows cmd
setx GROQ_API_KEY "your_api_key_here"

# Windows PowerShell
$env:GROQ_API_KEY="your_api_key_here"
```

### Step 5: Run the backend
```bash
python3 app.py
```
Backend will be available at: http://127.0.0.1:5000

## 2. Frontend (React UI)

### Step 1: Navigate to the frontend folder
```bash
cd ../frontend
```

### Step 2: Install dependencies
```bash
npm install
```

### Step 3: Start the React development server
```bash
npm start
```
Frontend will be available at: http://localhost:3000
