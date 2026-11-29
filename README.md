# What Got Lost? (WGL)

**Know what you know. Find what got lost.**

What Got Lost? is a voice-first learning coach designed for engineering students who understand technical concepts but may struggle to communicate the same ideas in English.

Students explain a supported academic topic in Hindi or Hinglish, explain it again in English, and receive a comparison showing which concepts were successfully communicated, partially expressed, or missed.

Rather than focusing on grammar or pronunciation, WGL focuses on **concept preservation across languages**.

The prototype uses a deterministic analysis engine and browser-based speech capabilities. It requires no API key, user account, database, or external AI service.

---

## Key Features

- **Two-stage explanation:** Explain a concept in Hindi or Hinglish, followed by an English explanation.
- **Concept-level comparison:** Identify which ideas carried across between the two explanations.
- **Coverage scoring:** Receive a score based on the selected topic's four predefined concepts.
- **Voice and text input:** Use browser microphone recognition where supported, or enter explanations manually.
- **Concept recovery:** Review concepts that were missed or partially communicated.
- **Retry and reassessment:** Practise explaining a concept again and receive an updated assessment.
- **Speech feedback:** Listen to the comparison summary and concept-level feedback using browser speech synthesis where supported.
- **No external AI dependency:** Analysis runs through deterministic phrase and context rules without requiring API credentials.

## Supported Topics

The current prototype supports two focused DBMS topics, each with a predefined four-concept rubric.

### 1. Database Normalization

Suggested question:

> Explain how database normalization organizes data and reduces redundancy.

Concepts evaluated:

1. Database normalization.
2. Organizing data in a database.
3. Reducing duplicate data (data redundancy).
4. Preventing update anomalies.

### 2. ACID Properties

Suggested question:

> Explain the four ACID properties and why they matter in database transactions.

Concepts evaluated:

1. Atomicity.
2. Consistency.
3. Isolation.
4. Durability.

**Scope limitation:** The topic picker presents suggested questions for these two topics. Arbitrary academic questions, additional DBMS concepts, and other subjects are not currently supported.

---

## How It Works

The application follows a four-stage learning workflow:

1. **Choose a topic:** Select Database Normalization or ACID Properties.
2. **Explain in Hindi or Hinglish:** Describe the concept naturally using text or microphone input.
3. **Explain in English:** Communicate the same concept again in English.
4. **Review and recover:** Examine the comparison, identify concepts that need attention, and retry explaining them.

### Concept Classification

The analyzer classifies concepts using the following statuses:

| Status | Meaning |
|---|---|
| Preserved | The concept was communicated in both explanations. |
| Missing | The concept appeared in the first explanation but was not communicated in English. |
| Partially preserved | Only part of the concept was communicated. |
| Not introduced | The concept was absent from both explanations. |
| Added in English | The concept appeared in English but not in the first explanation. |
| Distorted | The original meaning was changed in the English explanation. |

### Scoring

The score is calculated using the four concepts in the selected topic's rubric:

- Preserved: Full credit.
- Added in English: Full credit.
- Partially preserved: Half credit.
- Missing, not introduced, or distorted: No credit.

The score represents concept coverage within the predefined rubric, not overall language proficiency or academic knowledge.

### Recovery and Retry

After comparison, students can select concepts surfaced by the analysis, review a contextual refresher, and attempt another explanation.

The retry is assessed separately. The original comparison remains available, allowing students to review their initial performance alongside subsequent attempts.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Speech recognition | Browser SpeechRecognition API |
| Speech synthesis | Browser SpeechSynthesis API |
| Testing | Python unittest, frontend regression tests |
| Containerization | Docker, Docker Compose |

The application uses browser-native speech capabilities where available. Microphone recognition is configured for:

- `hi-IN` for the first Hindi/Hinglish explanation.
- `en-IN` for the English explanation and retry.

Editable text input remains available when browser speech recognition is unsupported or unavailable.

The prototype does not claim Marathi speech recognition or analysis support.

---

## Getting Started

### Prerequisites

For Docker-based execution:

- Docker Desktop or Docker Engine.
- Docker Compose.

For local execution without Docker:

- Python.
- Node.js 22 or newer.
- npm.

### Option 1: Run with Docker Compose (Recommended)

Clone the repository:

```bash
git clone https://github.com/Srushti6206/what-got-LOST.git
cd what-got-lost
```

Build and start the application:

```bash
docker compose up --build
```

Open the following URLs:

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend health check | http://localhost:8000/health |

To stop the services, press `Ctrl+C`.

To remove the containers, run:

```bash
docker compose down
```

### Option 2: Run Locally Without Docker

You will need two terminal windows: one for the backend and another for the frontend.

**Step 1: Start the backend**

Navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it.

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the FastAPI server:

```bash
uvicorn main:app --reload
```

The backend runs at:

http://localhost:8000

**Step 2: Start the frontend**

Open a second terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Open:

http://localhost:5173

---

## Running Tests

### Backend Tests

From the backend directory, install the test client dependency if it is not already installed:

```bash
python -m pip install httpx
```

Run the test suite:

```bash
python -m unittest discover -s tests -v
```

### Frontend Tests

From the frontend directory:

```bash
npm test
```

Run the production build:

```bash
npm run build
```

---

## API Reference

The backend exposes two primary endpoints for comparison and recovery.

### `POST /analyze`

Compares the initial Hindi/Hinglish explanation with the English explanation.

**Request fields:**

| Field | Description |
|---|---|
| `hinglish` | First explanation in Hindi or Hinglish. |
| `english` | Second explanation in English. |
| `topic` | Optional topic identifier: `normalization` or `acid_properties`. |

The `topic` field is optional and defaults to `normalization` for compatibility with older clients.

**Response:**

Returns the existing `score`, `shared`, `missing`, and `feedback` fields, along with the four topic-specific concepts and their classifications.

### `POST /retry`

Assesses a student's subsequent attempt to explain a selected concept.

**Request fields:**

| Field | Description |
|---|---|
| `concept_key` | Identifier of the concept being practised. |
| `original_hinglish` | Student's original Hindi/Hinglish explanation. |
| `retry_answer` | Optional retry explanation. |
| `topic` | Optional topic identifier, defaulting to `normalization`. |

The concept key must belong to the selected topic.

**Validation behaviour:**

- Unsupported topics return HTTP `422`.
- Mismatched topic and concept combinations return HTTP `404`.

Recovery is limited to concepts surfaced by the comparison. It does not replace the original analysis results.

---

## Current Limitations

What Got Lost? is an experimental learning prototype, not a general-purpose semantic analysis system.

- **Limited topic coverage:** Only Database Normalization and ACID Properties are supported.
- **Deterministic analysis:** The analyzer relies on predefined phrase and context rules rather than an unrestricted language model.
- **Vocabulary sensitivity:** Unfamiliar wording, paraphrases, or unexpected explanations may be classified as partial or absent.
- **Language support:** The first explanation supports Hindi/Hinglish input; Marathi speech recognition and analysis are not claimed.
- **Browser compatibility:** Microphone recognition and speech synthesis depend on browser support and permissions.
- **No persistent storage:** Practice sessions and results are not stored in a database.

The comparison score should be interpreted as coverage of the selected topic's predefined concepts, not a comprehensive assessment of a student's understanding.

---

## Project Structure

```text
what-got-LOST/
│
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   └── tests/
│       └── test_analysis.py
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── style.css
│   │   ├── topics.ts
│   │   └── speech.ts
│   │
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   └── topics.test.mjs
│
├── .gitignore
├── docker-compose.yml
└── README.md
```

**Directory overview:**

- `backend/` — FastAPI application, deterministic concept analysis, recovery and retry endpoints, and backend tests.
- `frontend/` — React and TypeScript application, UI styling, topic definitions, browser speech functionality, and frontend tests.
- `docker-compose.yml` — Configuration for running the frontend and backend together.
- `.gitignore` — Excludes local environments, dependencies, build outputs and other files that should not be committed.

## Project Vision

Students can understand a technical concept in one language yet struggle to express the same knowledge in another.

What Got Lost? explores this gap by helping students identify which ideas survive the transition from Hindi/Hinglish to English, understand what needs improvement, and practise communicating those ideas with confidence.

**The goal isn't to make students sound different. It's to help them communicate what they already know.**

## 🔗 Project Links

| Resource | Link |
|---|---|
| **Live Application** | https://what-got-lost.vercel.app/ |
| **Demo Video** | https://www.youtube.com/watch?v=mGr4ufXSv_k |
| **GitHub Repository** | https://github.com/Srushti6206/what-got-LOST |


