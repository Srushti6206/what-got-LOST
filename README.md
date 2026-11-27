# What Got Lost?

A small voice-first learning coach for engineering students. Explain a supported DBMS topic in Hindi or Hinglish, then in English, and compare which ideas carried across. The deterministic analyzer needs no API key, account, database, or external AI service.

## Supported topics

The prototype supports these two focused rubrics:

- **Database Normalization** — database normalization, organizing database data, reducing duplicate data/data redundancy, and preventing update anomalies.
- **ACID Properties** — atomicity, consistency, isolation, and durability in database transactions.

The topic picker presents a suggested question for each topic. Arbitrary academic questions and other subjects are not supported. The analyzer uses deterministic phrase and context rules, so it is a demo rubric rather than a general-purpose semantic model; unfamiliar wording may be classified as partial or absent. It does not claim Marathi speech recognition or analysis support. Browser microphone recognition is used where available (`hi-IN` for the first explanation and `en-IN` for English input and retry); editable text remains available when browser speech recognition is unsupported or unavailable.

## Run with Docker Compose

From this folder, run:

```sh
docker compose up --build
```

Open <http://localhost:5173>. The API health endpoint is <http://localhost:8000/health>. Stop the services with `Ctrl+C`; run `docker compose down` to remove the containers.

## Run locally without Docker

Start the API in one terminal:

```sh
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

For backend tests, install the FastAPI test client dependency if it is not already available (`python -m pip install httpx`), then run:

```sh
python -m unittest discover -s tests -v
```

Start the frontend in another terminal (Node.js 22 or newer):

```sh
cd frontend
npm install
npm run dev
```

Run the frontend regression tests and production build with:

```sh
npm test
npm run build
```

## API compatibility

`POST /analyze` accepts `hinglish`, `english`, and an optional `topic` (`normalization` or `acid_properties`). Omitting `topic` defaults to normalization, preserving older clients. It returns the existing `score`, `shared`, `missing`, and `feedback` fields plus all four topic-specific concepts and their classifications.

`POST /retry` accepts `concept_key`, `original_hinglish`, an optional `retry_answer`, and an optional `topic` with the same normalization default. A concept key must belong to the selected topic. Unsupported topics receive HTTP 422; mismatched topic/concept pairs receive HTTP 404.

Scores are based on coverage of the selected topic's four concepts (full credit for preserved or added-in-English concepts, half credit for partial communication). Recovery is limited to concepts surfaced by the comparison and does not replace the original results. Browser speech synthesis reads the summary and concept-level feedback where supported.
