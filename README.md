# 📄 Contract Intelligence Assignment

This project is a **smart contract analyzer powered by AI/LLM**, built using **FastAPI (backend)**, **Streamlit (frontend)**, and **Perplexity AI** for automated clause **Q&A**, **field extraction**, and **risk auditing**.

---

## 🚀 Features

- 📑 **PDF/TXT contract ingestion** (upload and parsing)
- 🧠 **LLM-powered field extraction** (parties, terms, effective dates, etc.)
- 💬 **Interactive Q&A** – ask any question about your contract
- 🕵️ **Automated clause auditing** (liability, indemnity, renewal, etc.)
- 🗂️ **SQLite database logging** (time, activity, responses)
- ⚙️ **Error-handling and validation**
- 🧩 **Modular prompt system** – easily customize AI instructions

---

## 🧑‍💻 Installation & Setup

### 1️⃣ Install Dependencies
```bash
cd app
pip install -r requirements.txt
```
2️⃣ Get Perplexity API Key

Create a .env file in your project root:
```
PPLX_API_KEY=your-key-here
```

3️⃣ Prompt Files

Create a prompts/ folder containing:

ask.txt

extract_fields.txt

audit.txt

4️⃣ Start Backend (FastAPI)
```
uvicorn main:app --reload
```


5️⃣ Start Frontend (Streamlit)
```
streamlit run app.py
```
📝 Prompt Files (LLM Control)

All prompts are stored inside /prompts/.

ask.txt
```
You are an expert contract analyst.

Context:
{context}

Question:
{question}

Respond concisely based only on this context.
```
extract_fields.txt
```
Extract all key fields from this contract. Respond only in valid JSON.

Contract:
{contract}

Format:
{
  "party_a": "",
  "party_b": "",
  "effective_date": "",
  "termination_date": "",
  "governing_law": "",
  ...
}
```
audit.txt
```
Review contract and identify risky clauses. Respond in JSON format "findings" list.

Contract:
{contract}

Format:
{
  "findings": [
    {
      "finding": "",
      "severity": "",
      "evidence_span": ""
    }
  ]
}
```

## Database Structure

Each uploaded contract stores:

- Unique document_id

- File name & contract text

- Extracted fields (JSON)

- Audit findings (JSON)

- User prompts & responses

- Timestamp & response duration