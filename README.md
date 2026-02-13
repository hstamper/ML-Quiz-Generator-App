# 🧠 AI Quiz Generator — n8n Workflow + Streamlit UI

Automatically generate multiple-choice tests from PDFs using an n8n workflow with Google Drive, Claude AI, and a Streamlit frontend.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    n8n Workflow                          │
│                                                         │
│  Google Drive    Download    Extract    Claude API       │
│  Trigger ──────► PDF ──────► Text ────► Generate MCQs   │
│  (watches for                              │            │
│   new PDFs)                                ▼            │
│                                     Save Questions      │
│                                     to JSON store       │
│                                                         │
│  ┌──────────────── Webhook API ──────────────────┐      │
│  │ GET  /webhook/quiz-questions  → serve questions│      │
│  │ POST /webhook/quiz-results   → save results   │      │
│  │ GET  /webhook/quiz-results   → get results    │      │
│  └───────────────────────────────────────────────┘      │
└─────────────────────┬───────────────────────────────────┘
                      │ HTTP
                      ▼
┌─────────────────────────────────────────────────────────┐
│                 Streamlit UI                             │
│                                                         │
│  📊 Status    🧠 Take Test    📈 Results    📚 Bank     │
│                                                         │
│  • Shows workflow health        • Interactive quiz      │
│  • Setup checklist              • Score tracking        │
│  • Endpoint info                • Question browser      │
└─────────────────────────────────────────────────────────┘
```

## Setup Guide

### Step 1: Import the n8n Workflow

1. Open your n8n instance
2. Click **"..."** menu → **Import from File**
3. Select `PDF_Quiz_Generator_Google_Drive_to_Claude.json`
4. The workflow will appear with all nodes pre-configured

### Step 2: Configure Google Drive Credentials

1. Click the **Google Drive Trigger** node
2. Click **Create New Credential** → **Google Drive OAuth2**
3. Follow the OAuth flow to connect your Google account
4. Set the **Folder to Watch** to your target Google Drive folder ID
   - The folder ID is the last part of the folder URL:
     `https://drive.google.com/drive/folders/THIS_IS_THE_FOLDER_ID`
5. Do the same for the **Download PDF** node (use same credential)

### Step 3: Configure Anthropic API Key

1. Click the **Claude Generate MCQs** node
2. Click the credential dropdown → **Create New Credential**
3. Choose **Header Auth**
4. Set:
   - **Name**: `x-api-key`
   - **Value**: your Anthropic API key (`sk-ant-...`)

### Step 4: Activate the Workflow

1. Toggle the workflow to **Active** (top right switch)
2. The Google Drive trigger will now poll every minute for new PDFs

### Step 5: Start the Streamlit UI

```bash
pip install -r requirements_streamlit.txt
streamlit run streamlit_app.py
```

Then update the n8n URL in the sidebar to match your n8n instance (default: `http://localhost:5678`).

## n8n Workflow Nodes Explained

| Node | Purpose |
|------|---------|
| **Google Drive Trigger** | Polls a folder every minute for new PDF files |
| **Download PDF** | Downloads the PDF binary from Google Drive |
| **Extract PDF Text** | Extracts text content from the PDF |
| **Prepare Text for Claude** | Cleans text, truncates to 30k chars, packages metadata |
| **Claude Generate MCQs** | Sends text to Claude API, receives structured MCQ JSON |
| **Parse Claude Response** | Parses JSON, adds IDs, source tracking, timestamps |
| **Generation Successful?** | Routes to save (success) or error handling (failure) |
| **Save Questions to JSON** | Appends to cumulative question bank, deduplicates |
| **Build Summary** | Creates processing summary for logging |
| **Handle Error** | Formats error info when generation fails |
| **Webhook: Get Questions** | `GET /webhook/quiz-questions` — serves questions to Streamlit |
| **Webhook: Save Results** | `POST /webhook/quiz-results` — saves test results |
| **Webhook: Get Results** | `GET /webhook/quiz-results` — serves test history |

## Webhook API

### GET /webhook/quiz-questions

Returns all questions. Supports query parameters:

| Param | Description | Example |
|-------|-------------|---------|
| `source` | Filter by PDF source name | `?source=chapter1.pdf` |
| `difficulty` | Filter by difficulty level | `?difficulty=hard` |
| `limit` | Random sample of N questions | `?limit=10` |

**Response:**
```json
{
  "total": 50,
  "filtered": 10,
  "sources": ["chapter1.pdf", "chapter2.pdf"],
  "questions": [...]
}
```

### POST /webhook/quiz-results

Save a test result. Send JSON body:

```json
{
  "date": "2025-01-15T10:30:00",
  "score": 8,
  "total": 10,
  "percentage": 80,
  "details": [...],
  "sources": ["chapter1.pdf"]
}
```

### GET /webhook/quiz-results

Returns all test results and aggregate stats.

## Customization

### Change number of questions per PDF

Edit the **Claude Generate MCQs** node → change `generate exactly 10` in the prompt to your desired number.

### Add email notifications

Add an **Email** or **Slack** node after **Build Summary** to get notified when new questions are generated.

### Use a database instead of JSON

Replace the **Save Questions to JSON** node with a **Postgres/MySQL/MongoDB** node to use a proper database.

### Add more webhook endpoints

Create additional webhook nodes for features like deleting questions, resetting the bank, or getting stats.

## Troubleshooting

**"Cannot reach n8n webhooks"**
- Make sure your n8n instance is running
- Make sure the workflow is **activated** (not just saved)
- Check the webhook URL matches your n8n instance

**"No text extracted from PDF"**
- The PDF might be image-based (scanned). The built-in extractor works with text PDFs.
- For scanned PDFs, add an OCR step (e.g., using Tesseract or a cloud OCR API)

**"Claude API error"**
- Verify your Anthropic API key is correct
- Check you have sufficient API credits
- The timeout is set to 120s — very long PDFs may need more

**Questions not appearing in Streamlit**
- Test the webhook directly: `curl http://localhost:5678/webhook/quiz-questions`
- Check the n8n execution log for errors
- The Streamlit app falls back to local files if n8n is unreachable
