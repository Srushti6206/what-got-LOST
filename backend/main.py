"""Deterministic concept-level comparison for the What Got Lost? MVP.

This deliberately small rule engine groups equivalent English and Hinglish
phrasing into ideas. Its concept catalogue can later be replaced by an LLM
adapter while keeping the /analyze response contract stable.
"""
import os
import re
import unicodedata
from dataclasses import dataclass

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="What Got Lost? API", version="0.2.0")
default_frontend_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
]
frontend_origins = [
    origin.strip()
    for origin in os.getenv("FRONTEND_ORIGINS", "").split(",")
    if origin.strip()
]
if not frontend_origins:
    frontend_origins = default_frontend_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class ExplanationPair(BaseModel):
    hinglish: str = Field(min_length=1, max_length=5000)
    english: str = Field(min_length=1, max_length=5000)
    topic: str = Field(default="normalization", max_length=40)


class RetryRequest(BaseModel):
    concept_key: str = Field(min_length=1, max_length=80)
    original_hinglish: str = Field(min_length=1, max_length=5000)
    retry_answer: str | None = Field(default=None, max_length=5000)
    topic: str = Field(default="normalization", max_length=40)


@dataclass(frozen=True)
class Concept:
    key: str
    name: str
    # A concept is complete when its defining phrase is stated. `related`
    # captures a recognizable fragment so the result can be called partial.
    complete: tuple[str, ...]
    related: tuple[str, ...] = ()
    contradictory: tuple[str, ...] = ()
    explanation: str = ""


CONCEPTS = (
    Concept(
        key="normalization",
        name="Database normalization",
        complete=(r"\bnormal(?:is|iz)(?:ation|e|ed|ing)\b",),
        explanation="Name normalization as the process being explained."
    ),
    Concept(
        key="database_organization",
        name="Organising data in a database",
        complete=(
            r"\b(?:organis|organiz)(?:e|es|ed|ing|ation)\w*\b.{0,45}\b(?:data|tables?)\b",
            r"\b(?:data|tables?)\b.{0,45}\b(?:organis|organiz)(?:e|es|ed|ing|ation)\w*\b",
            r"\b(?:structur\w*|arrang(?:e|es|ed|ing))\b.{0,40}\b(?:data|tables?)\b",
            r"\b(?:data|tables?)\b.{0,40}\b(?:structur\w*|arrang(?:e|es|ed|ing))\b",
            r"\b(?:database|db)\s+(?:organisation|organization)\b",
        ),
        related=(r"\b(?:organis|organiz|structur)\w*\b",),
        explanation="Describe how normalization organises or structures database data or tables."
    ),
    Concept(
        key="data_redundancy",
        name="Reducing duplicate data (data redundancy)",
        complete=(
            r"\b(?:data\s+)?redundan(?:cy|t)\b",
            r"\b(?:reduc|minimi[sz]|eliminat|remov)\w*.{0,35}\b(?:duplicat|repeat|repetit|redundan)\w*\b",
            r"\b(?:duplicat|repeat|repetit|same|identical)\w*.{0,35}\b(?:data|information|records?)\b",
            r"\b(?:data|information|records?)\b.{0,35}\b(?:duplicat|repeat|repetit|same|identical)\w*\b",
            r"\b(?:same|identical)\s+(?:information|data|record)s?\b.{0,35}\b(?:multiple|many|different)\s+(?:places|locations|tables?)\b",
            r"\b(?:multiple|many|different)\s+(?:copies|instances)\b.{0,35}\b(?:data|information|record)s?\b",
            r"\b(?:same|identical)\b.{0,40}\b(?:data|information|records?)\b.{0,40}\b(?:baar\s+baar|multiple|many|different)\b",
            r"\b(?:baar\s+baar|repeatedly)\b.{0,40}\b(?:data|information|records?)\b",
        ),
        related=(
            r"\b(?:duplicat|repeat|repetit|redundan)\w*\b",
            r"\b(?:same|identical)\s+(?:information|data|record)s?\b",
        ),
        contradictory=(
            r"\b(?:increas|add|introduc|creat)\w*.{0,35}\b(?:duplicat|repetit|redundan)\w*\b",
            r"\b(?:duplicat|repetit|redundan)\w*.{0,25}\b(?:increas|add|introduc|creat)\w*\b",
            r"\b(?:does not|doesn't|do not|don't|cannot|can't|will not|won't)\b.{0,35}\b(?:reduc|minimi[sz]|eliminat|remov)\w*.{0,30}\b(?:duplicat|repetit|redundan)\w*\b",
        ),
        explanation="Explain that normalization reduces repeated copies of the same data, also called data redundancy."
    ),
    Concept(
        key="update_anomalies",
        name="Preventing update anomalies",
        complete=(
            r"\bupdate\s+anomal(?:y|ies)\b",
            r"\b(?:anomal(?:y|ies)|inconsisten\w*)\b.{0,50}\b(?:updat|chang)\w*\b",
            r"\b(?:updat|chang)\w*.{0,50}\b(?:same|repeated|duplicat)\s+(?:data|information|record)s?\b",
        ),
        related=(
            r"\bupdate\s+anomal(?:y|ies)\b",
            r"\b(?:anomal(?:y|ies)|inconsisten\w*)\b",
            r"\b(?:updat|chang|edit)\w*.{0,50}\b(?:same|repeated|duplicat|multiple)\b",
            r"\b(?:same|repeated|duplicat)\s+(?:data|information|record)s?\b.{0,50}\b(?:updat|chang|edit)\w*\b",
            r"\b(?:updat|chang)\w*.{0,50}\b(?:same|repeated|duplicat)\s+(?:data|information|record)s?\b",
            r"\b(?:repeated|duplicat)\s+(?:data|information|record)s?\b.{0,60}\b(?:inconsisten|difficult|problem|troubl)\w*\b",
        ),
        explanation="Connect repeated copies of information with the risk of inconsistent or repeated updates."
    ),
)


# Kept separate so the established normalization catalogue and matching rules
# remain unchanged. Complete ACID matches describe transaction behavior rather
# than simply repeating a property name.
ACID_CONCEPTS = (
    Concept(
        key="atomicity",
        name="Atomicity",
        complete=(
            r"\btransactions?\b.{0,70}\b(?:all[- ]or[- ]nothing|either\s+all|fully\s+(?:commits?|rolls?\s+back))\b",
            r"\b(?:all[- ]or[- ]nothing|either\s+all)\b.{0,70}\btransactions?\b",
            r"\b(?:all\s+operations?|every\s+operation)\b.{0,45}\b(?:commit|succeed)\w*.{0,35}\b(?:or\s+none|roll\s+back|fail)\w*",
            r"\b(?:commit|succeed)\w*.{0,35}\b(?:all\s+operations?|every\s+operation)\b.{0,35}\b(?:or\s+none|roll\s+back|fail)\w*",
            r"\btransactions?\b.{0,80}\b(?:all|every)\s+(?:its\s+)?operations?\b.{0,45}\b(?:succeed|commit)\w*.{0,45}\b(?:otherwise|or)\b.{0,30}\b(?:none|roll\s+back|fail)\w*",
            r"\btransactions?\b.{0,55}\b(?:either\s+)?(?:complete|completes|commit|commits)\b.{0,30}\ball\s+(?:its\s+)?operations?\b.{0,45}\b(?:or|otherwise)\b.{0,35}\b(?:rolls?\s+them?\s+(?:all\s+)?back|none|fail)\b",
            r"\btransactions?\b.{0,60}\b(?:any|one)\s+operation\b.{0,25}\bfail\w*.{0,45}\b(?:no\s+changes?|nothing)\b.{0,25}\b(?:apply|take\s+effect|commit)\w*",
            r"\btransactions?\b.{0,60}\b(?:no\s+changes?|nothing)\b.{0,25}\b(?:apply|take\s+effect|commit)\w*.{0,45}\b(?:any|one)\s+operation\b.{0,25}\bfail\w*",
            r"\b(?:any|one)\s+operation\b.{0,25}\bfail\w*.{0,50}\btransactions?\b.{0,35}\b(?:rolls?\s+back|nothing\s+takes?\s+effect|no\s+changes?)\b",
            # A transfer is atomic when both steps succeed together, otherwise
            # the whole transaction rolls back (common spoken Hinglish form).
            r"\bboth\s+(?:steps|operations)\b.{0,80}\bsucceed\w*\s+together\b.{0,60}\btransactions?\s+rolls?\s+back\b",
            r"दोनों\s+steps\s+साथ\s+होंगे.{0,60}अगर\s+एक\s+fail\s+हुआ.{0,50}पूरा\s+transaction\s+rollback\s+होगा",
        ),
        related=(
            r"\btransactions?\b.{0,55}\b(?:atomicity|all[- ]or[- ]nothing|rolls?\s+back|partial)\w*",
            r"\b(?:atomicity|all[- ]or[- ]nothing|rolls?\s+back)\b.{0,55}\btransactions?\b",
        ),
        contradictory=(
            r"\btransactions?\b.{0,55}\b(?:partially\s+(?:commit|succeed)|some\s+operations?\s+(?:commit|succeed)\s+even\s+if)\b",
            r"\b(?:atomicity|all[- ]or[- ]nothing)\b.{0,40}\b(?:not\s+required|does\s+not\s+apply|false)\b",
        ),
        explanation="Atomicity means a transaction completes fully or has no effect; partial changes are rolled back.",
    ),
    Concept(
        key="consistency",
        name="Consistency",
        complete=(
            r"\btransactions?\b.{0,75}\b(?:valid|consistent)\s+(?:database\s+)?(?:state|data|result)\b",
            r"\b(?:valid|consistent)\s+(?:database\s+)?(?:state|data|result)\b.{0,75}\btransactions?\b",
            r"\btransactions?\b.{0,65}\b(?:satisfy|preserve|maintain|enforce)\w*.{0,35}\b(?:rules|constraints|invariants)\b",
            r"\b(?:satisfy|preserve|maintain|enforce)\w*.{0,35}\b(?:rules|constraints|invariants)\b.{0,65}\btransactions?\b",
            r"\btransactions?\b.{0,60}\bconstraints?\b.{0,25}\bvalid\b",
        ),
        related=(
            r"\btransactions?\b.{0,55}\b(?:consisten\w*|valid\s+(?:database\s+)?state|constraints?|rules)\b",
            r"\b(?:consisten\w*|valid\s+(?:database\s+)?state|constraints?|rules)\b.{0,55}\btransactions?\b",
        ),
        contradictory=(
            r"\btransactions?\b.{0,55}\b(?:break|violate|ignore)\w*.{0,30}\b(?:rules|constraints|invariants)\b",
            r"\btransactions?\b.{0,45}\b(?:invalid|inconsistent)\s+(?:database\s+)?(?:state|data|result)\b",
        ),
        explanation="Consistency means each transaction respects database rules and leaves the data in a valid state.",
    ),
    Concept(
        key="isolation",
        name="Isolation",
        complete=(
            r"\b(?:concurrent|simultaneous|parallel)\s+transactions?\b.{0,90}\b(?:as\s+if|as\s+though)\b.{0,35}\b(?:one\s+at\s+a\s+time|sequentially|serially)\b",
            r"\btransactions?\b.{0,55}\b(?:do\s+not|don't|cannot|can't|never)\s+interfere\b",
            r"\b(?:concurrent|simultaneous|parallel)\s+transactions?\b.{0,80}\b(?:do\s+not|don't|cannot|can't|never)\s+see\b.{0,45}\beach\s+other(?:'s)?\b.{0,20}\b(?:incomplete|uncommitted|partial|intermediate)\s+changes?\b",
            r"\b(?:concurrent|simultaneous|parallel)\s+transactions?\b.{0,80}एक-दूसरे\s+के\s+(?:incomplete|uncommitted|partial|intermediate)\s+changes?\s+(?:नहीं|नही)\s+(?:देखते|देखते\s+हैं)",
            r"\b(?:isolation|isolat\w*)\b.{0,65}\b(?:concurrent|simultaneous|parallel)\s+transactions?\b.{0,60}\b(?:interfere|affect|one\s+at\s+a\s+time|sequentially|serially)\b",
            r"\b(?:concurrent|simultaneous|parallel)\s+transactions?\b.{0,60}\b(?:interfere|affect)\w*.{0,45}\b(?:isolation|isolat\w*)\b",
        ),
        related=(
            r"\btransactions?\b.{0,55}\b(?:isolat\w*|concurrent|simultaneous|parallel|serial|sequential|interfere)\w*",
            r"\b(?:isolat\w*|concurrent|simultaneous|parallel|serial|sequential|interfere)\w*.{0,55}\btransactions?\b",
        ),
        contradictory=(
            r"\b(?:concurrent|simultaneous|parallel)\s+transactions?\b.{0,55}\b(?:always\s+)?(?<!not )(?<!don't )(?<!never )(?<!cannot )(?<!can't )(?<!won't )interfere\b(?!\s+(?:not|n't|nahi|nahin)\b)",
            r"\btransactions?\b.{0,45}\b(?:always\s+)?(?<!not )(?<!don't )(?<!never )(?<!cannot )(?<!can't )(?<!won't )interfere\b(?!\s+(?:not|n't|nahi|nahin)\b)",
        ),
        explanation="Isolation keeps concurrent transactions from interfering, as if they ran one at a time.",
    ),
    Concept(
        key="durability",
        name="Durability",
        complete=(
            r"\bcommitted\s+transactions?\b.{0,75}\b(?:persist|remain|stay|survive|are\s+saved)\w*.{0,45}\b(?:crash|failure|restart|permanent|disk)\w*",
            r"\bcommitted\s+transactions?\b.{0,70}\b(?:permanent|persisted|saved)\b",
            r"\b(?:crash|failure|restart)\w*.{0,70}\bcommitted\s+transactions?\b.{0,45}\b(?:persist|remain|survive|saved)\w*",
            r"\bdurability\b.{0,70}\b(?:committed\s+)?transactions?\b.{0,55}\b(?:persist|survive|permanent|saved)\w*",
            r"\btransactions?\b.{0,45}\bcommit\w*.{0,65}\b(?:changes?|results?)\b.{0,35}\b(?:persist|remain|stay|survive|are\s+saved)\w*.{0,35}\b(?:crash|failure|restart)\w*",
            r"\bdurability\b.{0,65}\bcommit\w*.{0,50}\bdata\b.{0,50}\bcrash\b.{0,35}\bsaved\b",
        ),
        related=(
            r"\btransactions?\b.{0,55}\b(?:durabil\w*|committ\w*|persist\w*|crashes?|failures?|restarts?)\b",
            r"\b(?:durabil\w*|committ\w*|persist\w*|crashes?|failures?|restarts?)\b.{0,55}\btransactions?\b",
        ),
        contradictory=(
            r"\bcommitted\s+transactions?\b.{0,65}\b(?:lost|disappear|vanish)\w*.{0,35}\b(?:crash|failure|restart)\w*",
            r"\b(?:crash|failure|restart)\w*.{0,60}\bcommitted\s+transactions?\b.{0,35}\b(?:lost|disappear|vanish)\w*",
        ),
        explanation="Durability means committed transaction results remain saved, even after a crash or restart.",
    ),
)

TOPIC_CONCEPTS = {
    "normalization": CONCEPTS,
    "acid_properties": ACID_CONCEPTS,
}


RETRY_GUIDES = {
    "normalization": {
        "explanation": "Normalization is a way to organize database tables so facts are stored in a clear, consistent structure.",
        "example_sentence": "Normalization organizes related data into tables and helps reduce unnecessary repetition.",
    },
    "database_organization": {
        "explanation": "This idea is about how normalization arranges data into a useful structure of related database tables.",
        "example_sentence": "Normalization structures related data into well-organized database tables.",
    },
    "data_redundancy": {
        "explanation": "Data redundancy means keeping duplicate copies of the same fact. Normalization reduces those repeated copies.",
        "example_sentence": "Normalization reduces data redundancy by avoiding duplicate copies of the same fact.",
    },
    "update_anomalies": {
        "explanation": "When the same fact is stored in several places, changing only one copy can leave inconsistent values. That problem is an update anomaly.",
        "example_sentence": "If the same fact is stored in several rows, updating only one copy can cause an update anomaly.",
    },
}

ACID_RETRY_GUIDES = {
    "atomicity": {
        "explanation": "Atomicity makes a transaction all-or-nothing: every operation succeeds together, or its changes are rolled back.",
        "example_sentence": "A transaction either completes all its operations or rolls them all back.",
    },
    "consistency": {
        "explanation": "Consistency means a successful transaction follows database rules and leaves the database in a valid state.",
        "example_sentence": "A transaction must satisfy the database constraints and leave its data valid.",
    },
    "isolation": {
        "explanation": "Isolation prevents concurrent transactions from interfering, so their result is like running them one at a time.",
        "example_sentence": "Concurrent transactions behave as if they ran one at a time, without interfering with each other.",
    },
    "durability": {
        "explanation": "Durability means changes from a committed transaction remain saved, even if the system crashes or restarts.",
        "example_sentence": "Once a transaction commits, its changes remain saved even after a system crash.",
    },
}

TOPIC_RETRY_GUIDES = {
    "normalization": RETRY_GUIDES,
    "acid_properties": ACID_RETRY_GUIDES,
}


# Canonicalize the technical terms most likely to appear in a Hindi ASR
# transcript. This is deliberately a small phrase/term normalizer, not a
# transliterator: concept rules still require relationships between terms.
DEVANAGARI_TERMS = {
    "नॉर्मलाइजेशन": "normalization",
    "नॉर्मलाइज़ेशन": "normalization",
    "नॉर्मलाईजेशन": "normalization",
    "नॉर्मलाईज़ेशन": "normalization",
    "नॉर्मलाइजेसन": "normalization",
    "नॉर्मलाइज़ेसन": "normalization",
    "नॉर्मलाइज": "normalize",
    "नॉर्मलाइज़": "normalize",
    "ऑर्गनाइज": "organize",
    "ऑर्गनाइज़": "organize",
    "ऑर्गेनाइज": "organize",
    "ऑर्गनाईज": "organize",
    "ऑर्गनाइज्ड": "organized",
    "टेबल": "table",
    "टेबल्स": "tables",
    "स्ट्रक्चर": "structure",
    "डेटाबेस": "database",
    "डाटाबेस": "database",
    "डुप्लिकेट": "duplicate",
    "डुप्लीकेट": "duplicate",
    "डुप्लिकेटेड": "duplicate",
    "डुप्लीकेटेड": "duplicate",
    "डाटा": "data",
    "डेटा": "data",
    "रिड्यूस": "reduce",
    "रिड्यूज": "reduce",
    "कम": "reduce",
    "घटाना": "reduce",
    "घटाएं": "reduce",
    "इन्फॉर्मेशन": "information",
    "इनफॉर्मेशन": "information",
    "इन्फर्मेशन": "information",
    "अपडेट": "update",
    "अपडेटेड": "updated",
    "अनोमली": "anomaly",
    "अनॉमली": "anomaly",
    "एनोमली": "anomaly",
    "एनॉमली": "anomaly",
    "अनोमलीज": "anomalies",
    "एनॉमलीज": "anomalies",
    "मल्टिपल": "multiple",
    "प्लेस": "places",
    "प्लेसेज": "places",
    "स्टोर": "store",
    "सम": "same",
    "सेम": "same",
    "बढ़ाना": "increase",
    "बढ़ती": "increase",
    "बढ़ता": "increase",
    "बढ़ते": "increase",
    "बचाना": "avoid",
    "बचाता": "avoid",
    "बचाती": "avoid",
    "रोकना": "prevent",
}


DEVANAGARI_TOKEN = re.compile(r"[\u0900-\u097f]+")


def normalize(text: str) -> str:
    """Normalize Roman Hinglish and common Devanagari ASR spellings."""
    text = unicodedata.normalize("NFKC", text.lower()).replace("\u200c", "").replace("\u200d", "")
    # Normalize short Hindi constructions before token-level spellings.
    phrase_aliases = (
        (r"बार\s*बार", "repeatedly"),
        (r"एक\s+ही", "same"),
        (r"कई\s+(?:जगह|जगहों)", "multiple places"),
        (r"हो\s+सकती\s+है", "can happen"),
        (r"हो\s+सकता\s+है", "can happen"),
        (r"कम\s+करना", "reduce"),
        (r"कम\s+(?:होता|होती|होते)\s+है", "reduces"),
        (r"\bkam\s+(?:hota|hoti|hote)\s+hai\b", "reduces"),
        (r"रिड्यूस\s+करना", "reduce"),
    )
    for pattern, replacement in phrase_aliases:
        text = re.sub(pattern, replacement, text)

    def replace_devanagari(match: re.Match[str]) -> str:
        token = match.group(0)
        return DEVANAGARI_TERMS.get(token, token)

    text = DEVANAGARI_TOKEN.sub(replace_devanagari, text)
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s'-]", " ", text)).strip()


def _matches(text: str, patterns: tuple[str, ...]) -> bool:
    return any(re.search(pattern, text, flags=re.IGNORECASE) for pattern in patterns)


def _level(text: str, concept: Concept) -> str:
    if _matches(text, concept.contradictory):
        return "distorted"
    if _matches(text, concept.complete):
        return "present"
    if _matches(text, concept.related):
        return "partial"
    return "absent"


def _source_level(text: str, concept: Concept) -> str:
    """Require a small semantic context before a source idea is compared."""
    level = _level(text, concept)
    if level != "partial":
        return level
    # A lone ASR keyword is not enough evidence that the student explained an
    # idea. Require related terms to form at least a small concept-level unit.
    contextual: dict[str, tuple[str, ...]] = {
        "database_organization": (
            r"\b(?:organis|organiz|structur)\w*.{0,35}\b(?:database|db|data|tables?)\b",
            r"\b(?:database|db|data|tables?)\b.{0,35}\b(?:organis|organiz|structur)\w*\b",
        ),
        "data_redundancy": (
            r"\b(?:duplicat|repeat|repetit|redundan)\w*.{0,35}\b(?:data|information|records?)\b",
            r"\b(?:data|information|records?)\b.{0,35}\b(?:duplicat|repeat|repetit|redundan)\w*\b",
            r"\b(?:same|identical)\s+(?:information|data|records?)\b",
        ),
        "update_anomalies": (
            r"\bupdate\s+(?:anomal|inconsisten)\w*\b",
            r"\b(?:anomal|inconsisten)\w*.{0,35}\b(?:updat|chang|edit)\w*\b",
            r"\b(?:updat|chang|edit)\w*.{0,35}\b(?:anomal|inconsisten|same|repeated|duplicat)\w*\b",
            r"\b(?:same|repeated|duplicat)\s+(?:data|information|records?)\b.{0,45}\b(?:updat|chang|edit)\w*\b",
        ),
    }
    patterns = contextual.get(concept.key)
    return "partial" if patterns is None or _matches(text, patterns) else "absent"


def _direction(text: str, concept_key: str) -> str | None:
    """Return an explicitly stated direction, for stance-to-stance comparison.

    The source explanation is not treated as a factual authority: a wrong
    claim repeated consistently in English is still preserved as a transfer,
    while opposite claims in the two explanations are marked distorted.
    """
    if concept_key == "data_redundancy":
        decreases = (
            r"\b(?:reduc|minimi[sz]|eliminat|remov|prevent|avoid)\w*.{0,50}\b(?:duplicat|repeat|repetit|redundan)\w*",
            r"\b(?:duplicat|repeat|repetit|redundan)\w*.{0,35}\b(?:reduc|minimi[sz]|eliminat|remov)\w*",
            r"\bfewer\s+(?:duplicat|repeat|repetit|redundan)\w*",
        )
        increases = (
            r"\b(?:increas|add|introduc|creat)\w*.{0,35}\b(?:duplicat|repeat|repetit|redundan)\w*",
            r"\b(?:duplicat|repeat|repetit|redundan)\w*.{0,25}\b(?:increas|add|introduc|creat)\w*",
            r"\b(?:does not|doesn't|do not|don't|cannot|can't|will not|won't)\b.{0,35}\b(?:reduc|minimi[sz]|eliminat|remov)\w*.{0,30}\b(?:duplicat|repetit|redundan)\w*",
        )
    elif concept_key == "update_anomalies":
        decreases = (
            r"\b(?:prevent|avoid|eliminat|reduc)\w*.{0,40}\bupdate\s+anomal(?:y|ies)\b",
            r"\bupdate\s+anomal(?:y|ies)\b.{0,35}\b(?:prevent|avoid|eliminat|reduc)\w*",
        )
        increases = (
            r"\b(?:caus|creat|trigger|produc|result\s+in|lead\s+to)\w*.{0,40}\bupdate\s+anomal(?:y|ies)\b",
            r"\bupdate\s+anomal(?:y|ies)\b.{0,35}\b(?:occur|happen|arise|result|caus)\w*",
        )
    else:
        return None
    if _matches(text, decreases):
        return "decreases"
    if _matches(text, increases):
        return "increases"
    return None


def _concepts_for_topic(topic: str) -> tuple[Concept, ...]:
    concepts = TOPIC_CONCEPTS.get(topic)
    if concepts is None:
        raise HTTPException(status_code=422, detail="Unsupported topic")
    return concepts


def compare_explanations(
    hinglish: str,
    english: str,
    topic: str = "normalization",
) -> dict[str, object]:
    """Compare both explanations against the selected four-concept rubric."""
    source = normalize(hinglish)
    target = normalize(english)
    concepts = _concepts_for_topic(topic)
    results: list[dict[str, str]] = []
    english_coverage = 0.0
    for concept in concepts:
        source_level = _source_level(source, concept)
        target_level = _level(target, concept)
        is_acid_concept = concept in ACID_CONCEPTS
        source_direction = _direction(source, concept.key)
        target_direction = _direction(target, concept.key)
        directions_conflict = bool(source_direction and target_direction and source_direction != target_direction)
        acid_stances_conflict = is_acid_concept and {source_level, target_level} == {"present", "distorted"}
        if source_level == "absent":
            if target_level == "absent":
                status = "not_introduced"
                explanation = "This core idea was not included in either explanation, so it was not lost between languages."
            else:
                status = "added_in_english"
                explanation = "This idea appears in the English explanation but was not introduced in the Hinglish explanation."
                if target_level == "partial":
                    explanation += " The English explanation hints at it but leaves out a key part."
        elif directions_conflict or acid_stances_conflict:
            status = "distorted"
            explanation = f"The English explanation reverses this idea. {concept.explanation}"
        elif is_acid_concept and source_level == target_level == "distorted":
            status = "preserved"
            explanation = "The English explanation repeats the same claim, even though the claim conflicts with this property."
        elif target_level == "distorted" and source_direction and target_direction == source_direction:
            # Transfer can be preserved even when both answers repeat the same
            # factual error. This prototype compares transfer, not truth.
            status = "preserved"
            explanation = ""
        elif target_level == "distorted":
            status = "partially_preserved"
            explanation = f"The English explanation states this idea, but its direction cannot be matched confidently. {concept.explanation}"
        elif target_level == "present" and source_direction and not target_direction:
            status = "partially_preserved"
            explanation = f"The English explanation names this idea but leaves out its direction. {concept.explanation}"
        elif target_level == "present":
            status = "preserved"
            explanation = "The English explanation conveys this idea, even if it uses different wording."
        elif target_level == "partial":
            status = "partially_preserved"
            explanation = f"The English explanation hints at this idea but leaves out a key part. {concept.explanation}"
        elif target_level == "absent":
            status = "missing"
            explanation = f"The English explanation does not include this idea. {concept.explanation}"
        else:
            status = "partially_preserved"
            explanation = f"The English explanation hints at this idea but leaves out a key part. {concept.explanation}"
        results.append({"key": concept.key, "concept": concept.name, "status": status, "explanation": explanation})

        # Coverage measures what the English answer communicates against all
        # four concepts. Faithfully transferred wrong claims remain covered;
        # contradictions and absent concepts receive no credit.
        if status == "preserved":
            english_coverage += 1.0
        elif status == "added_in_english":
            english_coverage += 1.0 if target_level == "present" else 0.5 if target_level == "partial" else 0.0
        elif status == "partially_preserved":
            english_coverage += 0.5

    shared = [item["concept"] for item in results if item["status"] == "preserved"]
    missing = [
        f"{item['concept']} — {item['explanation']}"
        for item in results
        if item["status"] in ("missing", "partially_preserved", "distorted")
    ]
    score = int(100 * english_coverage / len(concepts) + 0.5)
    if any(item["status"] in ("missing", "partially_preserved", "distorted") for item in results):
        feedback = "Some ideas made it across. Review the notes below and try explaining the remaining parts in your own words."
    elif any(item["status"] == "not_introduced" for item in results):
        if topic == "normalization":
            feedback = "Some core normalization ideas were not introduced in either explanation. Add them to make your explanation more complete."
        else:
            feedback = "Some core ACID properties were not introduced in either explanation. Add them to make your explanation more complete."
    else:
        feedback = "The English explanation covers the ideas in the four-concept rubric. Nice work; try adding an example to make them clearer."

    # Keep score/shared/missing/feedback for existing clients. `concepts` is an
    # additive field that exposes precise classifications to future UI updates.
    return {"score": score, "shared": shared, "missing": missing, "feedback": feedback, "concepts": results}


def _retry_assessment(concept: Concept, answer: str, example_sentence: str) -> dict[str, object]:
    """Assess the selected concept using its meaning rules, never text similarity."""
    normalized = normalize(answer)
    if normalized and normalized == normalize(example_sentence):
        return {
            "outcome": "still_missing",
            "copied_example": True,
            "message": "That matches the example sentence. Try explaining the idea in your own words; this copied sentence does not count as a retry.",
        }

    level = _level(normalized, concept)
    outcome = "still_missing"
    if concept.key == "data_redundancy":
        direction = _direction(normalized, concept.key)
        explains_repetition = _matches(normalized, (
            r"\b(?:same|identical|duplicat|repeat|repetit)\w*.{0,55}\b(?:data|information|records?|facts?)\b.{0,60}\b(?:stor|keep|appear|cop|place|table|row)\w*",
            r"\b(?:data|information|records?|facts?)\b.{0,55}\b(?:stor|keep|appear|cop)\w*.{0,50}\b(?:same|duplicat|repeat|repetit)\w*",
            r"\bredundan\w*.{0,45}\b(?:means?|is|refers? to)\b.{0,35}\b(?:same|duplicat|repeat)\w*",
        ))
        if direction == "decreases" or (direction is None and explains_repetition):
            outcome = "successful"
        elif level != "absent":
            outcome = "partially_communicated"
    elif concept.key in {item.key for item in ACID_CONCEPTS}:
        if level == "present":
            outcome = "successful"
        elif level in ("partial", "distorted"):
            outcome = "partially_communicated"
    elif concept.key == "update_anomalies":
        repeated_data = _matches(normalized, (
            r"\b(?:same|identical|duplicat|repeat|repetit)\w*.{0,55}\b(?:data|information|records?|facts?)\b",
            r"\b(?:data|information|records?|facts?)\b.{0,55}\b(?:same|identical|duplicat|repeat|repetit)\w*\b",
        ))
        update_action = _matches(normalized, (r"\b(?:updat|chang|edit)\w*\b",))
        describes_anomaly = _matches(normalized, (
            r"\bupdate\s+anomal(?:y|ies)\b",
            r"\b(?:inconsisten\w*|different\s+values?|stale\s+copies|out\s+of\s+sync)\b",
        ))
        if repeated_data and update_action and describes_anomaly:
            outcome = "successful"
        elif level != "absent" or (repeated_data and update_action):
            outcome = "partially_communicated"
    elif concept.key == "normalization":
        describes_process = _matches(normalized, (
            r"\b(?:process|method|organis|organiz|structur|reduc|minimi[sz]|normal\s+form)\w*\b",
        ))
        if level == "present" and describes_process:
            outcome = "successful"
        elif level != "absent":
            outcome = "partially_communicated"
    elif concept.key == "database_organization":
        if level == "present":
            outcome = "successful"
        elif level != "absent":
            outcome = "partially_communicated"

    messages = {
        "successful": f"You communicated {concept.name.lower()} in your own words.",
        "partially_communicated": f"You mentioned {concept.name.lower()}, but one part of its meaning is still unclear. Use the explanation as a hint and try once more.",
        "still_missing": f"I could not yet find a clear explanation of {concept.name.lower()} in that retry. Use the example as a guide, then try again in your own words.",
    }
    return {"outcome": outcome, "copied_example": False, "message": messages[outcome]}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "mode": "deterministic-demo"}


@app.post("/analyze")
def analyze(pair: ExplanationPair) -> dict[str, object]:
    return compare_explanations(pair.hinglish, pair.english, pair.topic)


@app.post("/retry")
def retry(request: RetryRequest) -> dict[str, object]:
    concepts = _concepts_for_topic(request.topic)
    concept = next((item for item in concepts if item.key == request.concept_key), None)
    if concept is None:
        raise HTTPException(status_code=404, detail="Unknown concept for the selected topic")

    guide = TOPIC_RETRY_GUIDES[request.topic][concept.key]
    original_context = request.original_hinglish.strip()
    if len(original_context) > 260:
        original_context = original_context[:257].rstrip() + "…"
    response: dict[str, object] = {
        "concept_key": concept.key,
        "concept": concept.name,
        "original_context": original_context,
        "explanation": guide["explanation"],
        "example_sentence": guide["example_sentence"],
        "result": None,
    }
    if request.retry_answer and request.retry_answer.strip():
        response["result"] = _retry_assessment(concept, request.retry_answer, guide["example_sentence"])
    return response
