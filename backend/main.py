
import re

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from uuid import uuid4
from threading import Lock
from urllib.request import urlopen
from urllib.error import URLError

from chatbot.model import get_model
from chatbot.agent import run_agent
from chatbot.history import ConversationHistory
from chatbot.memory import Memory

from chatbot.memory_manager import (
    split_statements,
    is_forgetting_request,
    classify_statement,
    extract_skill_transition,
)

from chatbot.vector_store import (
    get_vector_store,
    index_documents,
)


# =====================================================
# FASTAPI APPLICATION
# =====================================================

app = FastAPI(
    title="Isha AI API",
    description="Backend API for Isha AI",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:5175",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================
# GLOBAL MODEL AND SESSION STORAGE
# =====================================================

model = get_model()

sessions = {}
session_locks = {}
sessions_lock = Lock()

# Pending memory-forgetting confirmations.
# Each session has its own pending action.

pending_forget_actions = {}


def get_session(session_id: str):

    with sessions_lock:

        if session_id not in sessions:

            sessions[session_id] = ConversationHistory(
                max_messages=10
            )

            session_locks[session_id] = Lock()

        return sessions[session_id], session_locks[session_id]


# =====================================================
# MEMORY CORRECTION AND RETIREMENT HELPERS
# =====================================================

RETIREMENT_RE = re.compile(
    r"\b(no longer use|don't use|do not use|"
    r"stopped using|no longer know|don't know|"
    r"do not know|no longer work|no longer working|"
    r"stopped working|left my job|quit my job)\b",
    re.IGNORECASE,
)



def get_target_keywords(statement):
    """
    Extract the subject from a retirement statement.

    Return the subject as one complete phrase so that
    multiword names are matched together.

    Examples:
        I no longer use Java.
        -> ['java']

        I stopped using Python.
        -> ['python']

        I no longer work at Sparc Technology Services.
        -> ['sparc technology services']
    """

    text = str(statement).lower().strip()

    patterns = [
        r"\bno longer use\b",
        r"\bdon't use\b",
        r"\bdo not use\b",
        r"\bstopped using\b",
        r"\bno longer know\b",
        r"\bdon't know\b",
        r"\bdo not know\b",
        r"\bno longer working\b",
        r"\bno longer work\b",
        r"\bstopped working\b",
        r"\bleft my job\b",
        r"\bquit my job\b",
        r"\banymore\b",
        r"\bused to\b",
        r"\bi\b",
        r"\bmy\b",
        r"\bthe\b",
        r"\bthat\b",
        r"\bplease\b",
        r"\buse\b",
        r"\busing\b",
        r"\bknow\b",
    ]

    for pattern in patterns:
        text = re.sub(
            pattern,
            " ",
            text,
            flags=re.IGNORECASE,
        )

    words = re.findall(
        r"[a-zA-Z0-9+#.]+",
        text,
    )

    ignored = {
        "no",
        "longer",
        "stopped",
        "do",
        "not",
        "dont",
        "don't",
        "work",
        "working",
        "left",
        "quit",
        "skill",
        "skills",
        "job",
        "role",
        "old",
        "former",
        "previous",
        "previously",
        "historical",
        "at",
        "for",
        "with",
        "from",
        "in",
        "on",
        "by",
        "of",
        "a",
        "an",
    }

    subject_words = []

    for word in words:
        word = word.strip(
            ".,!?;:\"'()[]{}"
        ).lower()

        if word and word not in ignored:
            subject_words.append(word)

    if not subject_words:
        return []

    # Keep the subject together as one phrase.
    subject_phrase = " ".join(subject_words)

    return [subject_phrase]

# =====================================================
# SKILL TRANSITION HELPER
# =====================================================

def process_skill_transition(transition, memory):
    """
    Process an explicit skill transition.

    Example:
        I switched from Java to Python.

    Actions:
        1. Archive a standalone old-skill memory.
        2. Preserve the old skill as historical information.
        3. Save the new skill as a current skill.

    Important:
        Combined skill records are not archived wholesale.
        This prevents unrelated skills from being lost.
    """

    old_skill = transition["old_skill"].strip()
    new_skill = transition["new_skill"].strip()

    if not old_skill or not new_skill:
        return

    if old_skill.lower() == new_skill.lower():
        return

    print(
        f"[Skill transition detected: "
        f"{old_skill} -> {new_skill}]"
    )

    # -------------------------------------------------
    # FIND ACTIVE SKILL MEMORIES
    # -------------------------------------------------

    records = memory.get_memories_by_category(
        category="skills",
        role="user",
    )

    # These words are common sentence structure.
    # If nothing substantive remains after removing
    # the old skill and these words, the record is
    # treated as a standalone skill statement.

    generic_words = {
        "i",
        "am",
        "im",
        "a",
        "an",
        "the",
        "know",
        "use",
        "using",
        "have",
        "has",
        "had",
        "experience",
        "experienced",
        "with",
        "in",
        "on",
        "work",
        "working",
        "proficient",
        "skilled",
        "good",
        "at",
        "can",
        "code",
        "program",
        "programming",
        "currently",
        "skill",
        "skills",
        "and",
        "or",
        "my",
        "as",
        "well",
        "familiar",
        "comfortable",
        "some",
        "hands",
        "on",
    }

    archived_ids = []

    old_skill_pattern = re.compile(
        rf"(?<![a-zA-Z0-9+#])"
        rf"{re.escape(old_skill)}"
        rf"(?![a-zA-Z0-9+#])",
        re.IGNORECASE,
    )

    # -------------------------------------------------
    # ARCHIVE ONLY STANDALONE OLD-SKILL RECORDS
    # -------------------------------------------------

    for record in records:

        content = str(record["content"])

        if not old_skill_pattern.search(content):
            continue

        # Remove the old skill from the record.
        remaining_content = old_skill_pattern.sub(
            " ",
            content,
        )

        remaining_tokens = re.findall(
            r"[a-zA-Z0-9+#.]+",
            remaining_content.lower(),
        )

        meaningful_remaining = [
            token
            for token in remaining_tokens
            if token.strip(".") not in generic_words
        ]

        # If another substantive skill or fact remains,
        # preserve the entire record.
        if meaningful_remaining:
            print(
                "[Skill transition] Preserved combined "
                f"skill record ID {record['id']}: {content}"
            )
            continue

        archived = memory.archive_memory(
            record["id"]
        )

        if archived:
            archived_ids.append(record["id"])

    # -------------------------------------------------
    # SAVE OLD SKILL AS HISTORICAL INFORMATION
    # -------------------------------------------------

    historical_content = (
        f"Previously used {old_skill}; "
        f"later switched to {new_skill}."
    )

    historical_saved = memory.save_historical_memory(
        content=historical_content,
        category="skills",
        confidence="high",
        role="user",
    )

    # -------------------------------------------------
    # SAVE NEW SKILL AS CURRENT INFORMATION
    # -------------------------------------------------

    current_content = (
        f"I currently use {new_skill}."
    )

    current_saved = memory.update_memory_by_category(
        content=current_content,
        category="skills",
        confidence="high",
        role="user",
    )

    print(
        f"[Skill transition] Archived IDs: {archived_ids}"
    )

    print(
        f"[Skill transition] Historical memory saved: "
        f"{bool(historical_saved)}"
    )

    print(
        f"[Skill transition] Current skill saved: "
        f"{bool(current_saved)}"
    )

    return {
        "old_skill": old_skill,
        "new_skill": new_skill,
        "archived_ids": archived_ids,
        "historical_saved": bool(historical_saved),
        "current_saved": bool(current_saved),
    }


# =====================================================
# PROCESS API MEMORY STATEMENT
# =====================================================

def process_api_memory_statement(statement, memory):
    """
    Process memory statements received through FastAPI.

    Supported actions:
        save
        correction
        historical
        forget
        skip

    Retirement corrections are archived rather than
    permanently deleted.
    """

    result = classify_statement(statement)

    action = result["action"]
    category = result["category"]
    confidence = result["confidence"]

    # -------------------------------------------------
    # SKIP
    # -------------------------------------------------

    if action == "skip":

        print(
            f"[Memory skipped: {result['reason']}] "
            f"{statement}"
        )

        return

    # -------------------------------------------------
    # FORGET
    # -------------------------------------------------

    if action == "forget":

        print(
            "[Memory statement identified as a forgetting request.]"
        )

        return

    # -------------------------------------------------
    # SKILL TRANSITION
    # -------------------------------------------------

    transition = result.get("transition")

    if transition is None:
        transition = extract_skill_transition(statement)

    if transition:

        process_skill_transition(
            transition,
            memory,
        )

        return

    # -------------------------------------------------
    # RETIRE OUTDATED INFORMATION
    # -------------------------------------------------

    if (
        action == "correction"
        and RETIREMENT_RE.search(statement)
    ):

        keywords = get_target_keywords(statement)

        print(
            f"[API retirement keywords: {keywords}]"
        )

        archived_ids = []

        if keywords:

            archived_ids = memory.retire_memory(
                keywords=keywords,
                category=category,
                role="user",
            )

        print(
            f"[API retired {len(archived_ids)} "
            f"outdated {category} memory/memories]"
        )

        print(
            f"[Archived IDs: {archived_ids}]"
        )

        # Save the correction as historical information.
        # Do not save it as an active skill or fact.

        saved = memory.save_historical_memory(
            content=statement,
            category=category,
            confidence=confidence,
            role="user",
        )

        if saved:

            print(
                f"[API historical status saved: {category}] "
                f"{statement}"
            )

        return

    # -------------------------------------------------
    # HISTORICAL INFORMATION
    # -------------------------------------------------

    if action == "historical":

        saved = memory.save_historical_memory(
            content=statement,
            category=category,
            confidence=confidence,
            role="user",
        )

        if saved:

            print(
                f"[API historical memory saved: {category}] "
                f"{statement}"
            )

        return

    # -------------------------------------------------
    # SAVE OR UPDATE MEMORY
    # -------------------------------------------------

    if action in ("save", "correction"):

        if category == "general":

            print(
                f"[Memory skipped: general category] "
                f"{statement}"
            )

            return

        saved = memory.update_memory_by_category(
            content=statement,
            category=category,
            confidence=confidence,
            role="user",
        )

        if saved:

            print(
                f"[API memory updated: {category}] "
                f"{statement}"
            )

        else:

            print(
                f"[API memory update skipped: {category}] "
                f"{statement}"
            )


# =====================================================
# MEMORY FORGETTING TARGET DETECTION
# =====================================================

def find_forget_targets(memory, message):
    """
    Find active memories matching an explicit
    forgetting request.

    Does not archive or delete anything.
    """

    text = message.lower()

    category_aliases = {

        "identity": [
            "identity",
            "name",
            "personal information",
        ],

        "work": [
            "work",
            "job",
            "career",
            "employment",
        ],

        "education": [
            "education",
            "degree",
            "university",
            "college",
        ],

        "skills": [
            "skills",
            "skill",
            "programming language",
        ],

        "projects": [
            "projects",
            "project",
        ],

        "goals": [
            "goals",
            "goal",
            "ambition",
        ],

        "preferences": [
            "preferences",
            "preference",
        ],

        "learning": [
            "learning",
            "studies",
            "study",
            "course",
        ],
    }

    selected_category = None

    # Match whole words/phrases so that, for example, the word
    # "network" does not accidentally select the "work" category.
    for category, aliases in category_aliases.items():

        if any(
            re.search(
                rf"(?<!\w){re.escape(alias)}(?!\w)",
                text,
                flags=re.IGNORECASE,
            )
            for alias in aliases
        ):
            selected_category = category
            break

    keywords = memory._meaningful_tokens(text)

    ignored_words = {
        "forget",
        "remember",
        "remove",
        "delete",
        "clear",
        "stop",
        "want",
        "dont",
        "don't",
        "information",
        "info",
        "old",
        "previous",
        "former",
        "that",
        "memory",
        "memories",
    }

    keywords = keywords - ignored_words

    if selected_category:
        # Category words identify the group to search; they should not
        # also be required to appear inside each memory's content.
        category_words = {
            word
            for alias in category_aliases[selected_category]
            for word in re.findall(r"[a-zA-Z0-9+#]+", alias.lower())
        }
        keywords = keywords - category_words

        records = memory.find_active_memories(
            category=selected_category,
            limit=100,
        )

        if keywords:

            records = [
                record
                for record in records
                if any(
                    keyword in record["content"].lower()
                    for keyword in keywords
                )
            ]

        return records

    if keywords:

        return memory.find_active_memories(
            keywords=keywords,
            limit=20,
        )

    return []


# =====================================================
# REQUEST MODELS
# =====================================================

class ChatRequest(BaseModel):

    message: str
    session_id: Optional[str] = None


# =====================================================
# STARTUP
# =====================================================

@app.on_event("startup")
def startup_event():

    try:

        print("Initializing Isha AI knowledge base...")

        index_documents()

        print(
            "Knowledge base initialization completed."
        )

    except Exception as error:

        print(
            f"Knowledge base initialization warning: {error}"
        )


# =====================================================
# BASIC ENDPOINTS
# =====================================================

@app.get("/")
def home():

    return {
        "message": "Isha AI Backend is running!",
        "status": "success",
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "Isha AI API",
    }


@app.get("/status")
def system_status():

    ollama_status = "offline"

    try:

        with urlopen(
            "http://localhost:11434/api/tags",
            timeout=3
        ) as response:

            if response.status == 200:

                ollama_status = "online"

    except (URLError, TimeoutError, OSError):

        pass

    return {
        "backend": "online",
        "ollama": ollama_status,
        "model": "llama3.2",
        "memory": "SQLite",
    }


# =====================================================
# CHAT ENDPOINT
# =====================================================

@app.post("/chat")
def chat(request: ChatRequest):

    message = request.message.strip()

    if not message:

        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty.",
        )

    session_id = request.session_id or str(uuid4())

    history, session_lock = get_session(session_id)

    with session_lock:

        memory = Memory()

        try:

            # ==========================================
            # STORE USER MESSAGE
            # ==========================================

            history.add_user_message(message)

            response_text = None

            # ==========================================
            # HANDLE PENDING FORGET ACTION
            # ==========================================

            pending = pending_forget_actions.get(
                session_id
            )

            if pending:

                normalized = message.lower().strip()

                # --------------------------------------
                # CANCEL FORGETTING
                # --------------------------------------

                if normalized in {
                    "no",
                    "nope",
                    "cancel",
                    "cancel it",
                    "keep it",
                    "keep them",
                }:

                    pending_forget_actions.pop(
                        session_id,
                        None,
                    )

                    response_text = (
                        "No problem. I haven't changed "
                        "or archived any memories."
                    )

                # --------------------------------------
                # CONFIRM A SINGLE MEMORY
                # --------------------------------------

                elif (
                    normalized in {
                        "yes",
                        "yes please",
                        "confirm",
                        "confirm it",
                        "forget it",
                        "do it",
                    }
                    and len(pending["memory_ids"]) == 1
                    and not pending.get("awaiting_confirmation")
                ):

                    memory_id = pending["memory_ids"][0]

                    archived = memory.archive_memory(
                        memory_id
                    )

                    pending_forget_actions.pop(
                        session_id,
                        None,
                    )

                    if archived:

                        response_text = (
                            "I've archived the selected memory. "
                            "It is no longer active."
                        )

                    else:

                        response_text = (
                            "I couldn't archive that memory. "
                            "It may already be archived."
                        )

                # --------------------------------------
                # SELECT FROM MULTIPLE MEMORIES
                # --------------------------------------

                elif (
                    len(pending["memory_ids"]) > 1
                    and message.strip().isdigit()
                ):

                    choice = int(message.strip())

                    if 1 <= choice <= len(
                        pending["memory_ids"]
                    ):

                        memory_id = pending["memory_ids"][
                            choice - 1
                        ]

                        pending_forget_actions[session_id] = {
                            "memory_ids": [memory_id],
                            "awaiting_confirmation": True,
                        }

                        response_text = (
                            f"You selected memory ID {memory_id}. "
                            "Would you like me to archive it? "
                            "Please reply yes or no."
                        )

                    else:

                        response_text = (
                            "That selection is out of range. "
                            "Please enter one of the displayed numbers."
                        )

                # --------------------------------------
                # CONFIRM SELECTED MEMORY
                # --------------------------------------

                elif (
                    normalized in {
                        "yes",
                        "yes please",
                        "confirm",
                        "do it",
                    }
                    and pending.get("awaiting_confirmation")
                ):

                    memory_id = pending["memory_ids"][0]

                    archived = memory.archive_memory(
                        memory_id
                    )

                    pending_forget_actions.pop(
                        session_id,
                        None,
                    )

                    response_text = (
                        "Memory archived successfully."
                        if archived
                        else "I couldn't archive that memory."
                    )

                # --------------------------------------
                # CANCEL ON UNRELATED MESSAGE
                # --------------------------------------

                else:

                    pending_forget_actions.pop(
                        session_id,
                        None,
                    )

                    response_text = None

            # ==========================================
            # HANDLE NEW FORGETTING REQUEST
            # ==========================================

            if (
                response_text is None
                and is_forgetting_request(message)
            ):

                matches = find_forget_targets(
                    memory,
                    message,
                )

                if not matches:

                    response_text = (
                        "I couldn't find an active memory "
                        "matching that request. "
                        "No memories were changed."
                    )

                elif len(matches) == 1:

                    record = matches[0]

                    pending_forget_actions[session_id] = {
                        "memory_ids": [record["id"]],
                        "awaiting_confirmation": False,
                    }

                    response_text = (
                        "I found this memory:\n\n"
                        f"• {record['content']}\n\n"
                        "Would you like me to archive it? "
                        "Please reply yes or no."
                    )

                else:

                    memory_ids = [
                        record["id"]
                        for record in matches
                    ]

                    pending_forget_actions[session_id] = {
                        "memory_ids": memory_ids,
                        "awaiting_confirmation": False,
                    }

                    response_text = (
                        "I found multiple matching memories:\n\n"
                    )

                    for index, record in enumerate(
                        matches,
                        start=1
                    ):

                        response_text += (
                            f"{index}. {record['content']}\n"
                        )

                    response_text += (
                        "\nPlease enter the number of the memory "
                        "you want to archive."
                    )

            # ==========================================
            # NORMAL MEMORY PROCESSING
            # ==========================================

            if response_text is None:

                statements = split_statements(message)

                for statement in statements:

                    try:

                        process_api_memory_statement(
                            statement,
                            memory,
                        )

                    except Exception as error:

                        print(
                            "[API memory processing warning: "
                            f"{error}]"
                        )

            # ==========================================
            # GENERATE AI RESPONSE
            # ==========================================

            if response_text is None:

                response = run_agent(
                    model=model,
                    history=history,
                    latest_user_message=message,
                    memory=memory,
                )

                if hasattr(response, "content"):

                    response_text = response.content

                else:

                    response_text = str(response)

                if not isinstance(response_text, str):

                    response_text = str(response_text)

            # ==========================================
            # SAVE AI RESPONSE
            # ==========================================

            history.add_ai_message(response_text)

            # ==========================================
            # RETURN RESPONSE
            # ==========================================

            return {
                "session_id": session_id,
                "response": response_text,
            }

        except Exception as error:

            print(
                f"Chat error: {error}"
            )

            raise HTTPException(
                status_code=500,
                detail=(
                    "An error occurred while generating "
                    "the response."
                ),
            )

        finally:

            memory.close()


# =====================================================
# MEMORY ENDPOINTS
# =====================================================

@app.get("/memory")
def get_memories():

    memory = Memory()

    try:

        records = memory.get_all_memories()

        return {
            "total": len(records),
            "memories": [
                dict(record)
                for record in records
            ],
        }

    finally:

        memory.close()


# =====================================================
# ARCHIVED MEMORY ENDPOINT
# =====================================================

@app.get("/memory/archived")
def get_archived_memories():

    memory = Memory()

    try:

        records = memory.get_historical_memories()

        return {
            "total": len(records),
            "memories": [
                dict(record)
                for record in records
            ],
        }

    finally:

        memory.close()


# =====================================================
# MEMORY SUMMARY ENDPOINT
# =====================================================

@app.get("/memory/summary")
def memory_summary():

    memory = Memory()

    try:

        active_records = memory.get_all_memories()

        archived_records = memory.get_historical_memories()

        active_categories = {}
        archived_categories = {}

        # Count active memories by category.

        for record in active_records:

            category = (
                record["category"] or "uncategorized"
            )

            active_categories[category] = (
                active_categories.get(category, 0) + 1
            )

        # Count archived memories by category.

        for record in archived_records:

            category = (
                record["category"] or "uncategorized"
            )

            archived_categories[category] = (
                archived_categories.get(category, 0) + 1
            )

        return {

            "total_memories": len(active_records),

            "active_memories": len(active_records),

            "archived_memories": len(archived_records),

            "total_all_memories": (
                len(active_records) + len(archived_records)
            ),

            "categories": active_categories,

            "archived_categories": archived_categories,
        }

    finally:

        memory.close()


# =====================================================
# KNOWLEDGE BASE ENDPOINT
# =====================================================

@app.get("/knowledge")
def knowledge_status():

    try:

        vector_store = get_vector_store()

        stored_data = vector_store.get()

        document_ids = stored_data.get("ids", [])

        metadatas = (
            stored_data.get("metadatas") or []
        )

        sources = set()

        for metadata in metadatas:

            if metadata and metadata.get("source"):

                sources.add(
                    metadata["source"]
                )

        return {

            "status": "available",

            "total_chunks": len(document_ids),

            "total_sources": len(sources),

            "sources": sorted(sources),
        }

    except Exception as error:

        print(
            f"Knowledge base error: {error}"
        )

        return {

            "status": "unavailable",

            "total_chunks": 0,

            "total_sources": 0,

            "sources": [],
        }
