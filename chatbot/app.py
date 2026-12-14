
import re

from .model import get_model
from .agent import run_agent
from .memory import Memory
from .history import ConversationHistory
from .vector_store import index_documents

from chatbot import agent, memory

print("Agent file:", agent.__file__)
print("Memory file:", memory.__file__)

from .memory_manager import (
    classify_statement,
    split_statements,
    extract_forget_keywords,
)


# =========================================================
# MEMORY TARGET HELPERS
# =========================================================

RETIREMENT_RE = re.compile(
    r"\b(no longer use|don't use|do not use|"
    r"stopped using|no longer know|don't know|"
    r"do not know|no longer work|no longer working|"
    r"stopped working|left my job|quit my job)\b",
    re.IGNORECASE,
)

GENERIC_TARGET_WORDS = {
    "previous", "previously", "former", "formerly",
    "historical", "history", "old", "outdated",
    "current", "currently", "past", "experience",
    "experienced", "information", "details",
}


def get_target_keywords(statement):
    """
    Extract meaningful subject keywords from forgetting or retirement statements.

    Generic words such as "at", "work", and "no longer" are excluded so
    they cannot cause unrelated memories to match.

    Examples:
        I no longer use Java. -> ['java']
        Forget that I know Java. -> ['java']
        I stopped using Python. -> ['python']
        I no longer work at Sparc Technology Services.
            -> ['sparc', 'technology', 'services']
    """

    text = str(statement).lower().strip()

    phrases_to_remove = [
        r"\bno longer use\b",
        r"\bdon't use\b",
        r"\bdo not use\b",
        r"\bstopped using\b",
        r"\bno longer know\b",
        r"\bdon't know\b",
        r"\bdo not know\b",
        r"\bno longer work(?:ing)?\b",
        r"\bstopped working\b",
        r"\bleft my job\b",
        r"\bquit my job\b",
        r"\banymore\b",
        r"\bforget\b",
        r"\bremove\b",
        r"\bdelete\b",
        r"\bthat\b",
        r"\bplease\b",
        r"\bmy\b",
        r"\bmemory\b",
        r"\bmemories\b",
        r"\bi\b",
        r"\bknow\b",
        r"\babout\b",
        r"\bthe\b",
        r"\bused to\b",
        r"\buse\b",
        r"\busing\b",
    ]

    for pattern in phrases_to_remove:
        text = re.sub(pattern, " ", text, flags=re.IGNORECASE)

    ignored_words = {
        "a", "an", "the", "i", "im", "i'm", "ive", "i've",
        "my", "me", "mine", "am", "is", "are", "was", "were",
        "be", "been", "being", "do", "does", "did",
        "no", "not", "longer", "anymore", "now", "currently",
        "actually", "really", "just", "that", "this", "to",
        "of", "in", "on", "at", "for", "with", "from",
        "into", "and", "or", "but", "as", "have", "has", "had",
        "work", "works", "working", "left", "quit", "stopped",
        "stop", "job", "role", "position", "skill", "skills",
        "goal", "goals", "want", "would", "like", "prefer",
        "pursuing", "studying", "study", "learn", "learning",
        "experience", "experienced", "skilled", "myself",
        "previous", "previously", "former", "formerly",
        "historical", "history", "old", "outdated", "past",
        "information", "details", "company", "employer",
        "forget", "remove", "delete", "memory", "memories",
        "know", "use", "uses", "using", "used",
    }

    keywords = []

    for word in re.findall(r"[a-zA-Z0-9+#.]+", text):
        word = word.strip(".").lower()

        if (
            word
            and word not in ignored_words
            and word not in GENERIC_TARGET_WORDS
            and word not in keywords
        ):
            keywords.append(word)

    return keywords


def _matches_all_target_keywords(content, keywords):
    """
    Require every extracted subject keyword to occur in a memory.

    Memory.find_active_memories() uses OR matching for keyword lists.
    This additional check prevents a generic partial match from being
    archived when a retirement request names a multiword subject.
    """

    content_tokens = {
        token.strip(".").lower()
        for token in re.findall(r"[a-zA-Z0-9+#.]+", str(content))
        if token.strip(".")
    }

    return bool(keywords) and all(
        keyword in content_tokens for keyword in keywords
    )


# =========================================================
# MEMORY MANAGEMENT COMMAND
# =========================================================

def handle_memory_command(command, memory):

    command = str(command).strip()
    command_lower = command.lower()

    # MEMORY LIST

    if command_lower == "memory list":

        try:
            memories = memory.get_all_memories()

            print()
            print("Stored active memories:")
            print()

            if not memories:
                print("No active memories stored.")
                print()
                return True

            for item in memories:

                if isinstance(item, dict):
                    memory_id = item.get("id", "?")
                    role = item.get("role", "user")
                    category = item.get("category", "general")
                    content = item.get("content", "")
                else:
                    memory_id = item[0]
                    role = item[1]
                    content = item[2]
                    category = (
                        item[3] if len(item) > 3 else "general"
                    )

                print(
                    f"ID: {memory_id} | "
                    f"Role: {role} | "
                    f"Category: {category}"
                )
                print(f"  {content}")
                print()

            return True

        except Exception as error:
            print(f"Memory list error: {error}")
            return True

    # MEMORY COUNT

    if command_lower == "memory count":

        try:
            count = memory.get_memory_count()
            print()
            print(f"Total active memories: {count}")
            print()

        except Exception as error:
            print(f"Memory count error: {error}")

        return True

    # MEMORY DELETE

    if command_lower.startswith("memory delete "):

        parts = command.split()

        if len(parts) != 3:
            print("Usage: memory delete <id>")
            return True

        try:
            memory_id = int(parts[2])
        except ValueError:
            print("Memory ID must be a number.")
            return True

        try:
            deleted = memory.delete_memory(memory_id)

            if deleted:
                print(f"Memory {memory_id} deleted.")
            else:
                print(f"Memory {memory_id} was not found.")

        except Exception as error:
            print(f"Memory delete error: {error}")

        return True

    # MEMORY CLEAR

    if command_lower == "memory clear":

        try:
            memories = memory.get_all_memories()

            if not memories:
                print()
                print("Memory is already empty.")
                print()
                return True

            confirmation = input(
                "Are you sure you want to delete all memories? (yes/no): "
            )

            if confirmation.strip().lower() not in ["yes", "y"]:
                print("Memory clear cancelled.")
                return True

            cleared = memory.clear_memories()

            if cleared is False:
                print("Memory clear failed.")
            else:
                print("All memories cleared.")

        except Exception as error:
            print(f"Memory clear error: {error}")

        return True

    return False


# =========================================================
# PROCESS FORGETTING REQUEST
# =========================================================

def handle_forgetting_request(statement, memory):

    keywords = get_target_keywords(statement)

    if not keywords:
        return (
            "Please specify which information you want "
            "me to forget. I haven't changed your memories."
        )

    matches = memory.find_active_memories(
        keywords=keywords,
        role="user",
    )

    if not matches:
        return (
            "I couldn't find an active memory matching "
            "that information. No memories were changed."
        )

    if len(matches) > 1:

        descriptions = "\n".join(
            f"- {row['category']}: {row['content']}"
            for row in matches[:5]
        )

        return (
            "I found multiple matching memories. "
            "Please specify which one you want me to forget:\n"
            f"{descriptions}\n"
            "No memories have been archived."
        )

    target = matches[0]

    archived = memory.archive_memory(target["id"])

    if archived:
        return f"I've archived this memory: {target['content']}"

    return (
        "I couldn't archive that memory. "
        "No other memories were changed."
    )


# =========================================================
# RETIRE OUTDATED MEMORIES
# =========================================================

def retire_outdated_memories(statement, category, memory):
    """
    Find and archive outdated active memories.

    Records are archived, not permanently deleted.
    """

    keywords = get_target_keywords(statement)

    print(f"[Retirement keywords: {keywords}]")

    if not keywords:
        print("[No retirement target identified.]")
        return []

    matches = memory.find_active_memories(
        keywords=keywords,
        category=category,
        role="user",
    )

    # find_active_memories() performs OR matching. Keep only records
    # containing every subject keyword before archiving anything.
    matches = [
        item
        for item in matches
        if _matches_all_target_keywords(item["content"], keywords)
    ]

    print(f"[Matching active memories after target verification: {len(matches)}]")

    if not matches:
        print("[No sufficiently specific matching active memories found.]")
        return []

    archived_ids = []

    for item in matches:

        memory_id = item["id"]
        content = item["content"]

        archived = memory.archive_memory(memory_id)

        if archived:
            archived_ids.append(memory_id)
            print(
                f"[Archived memory ID {memory_id}: {content}]"
            )

    return archived_ids


# =========================================================
# PROCESS MEMORY STATEMENT
# =========================================================

def process_memory_statement(statement, memory):

    result = classify_statement(statement)

    action = result["action"]
    category = result["category"]
    confidence = result["confidence"]

    # SKIP

    if action == "skip":

        print(
            f"[Memory skipped: {result['reason']}] "
            f"{statement}"
        )
        return None

    # FORGET

    if action == "forget":

        return handle_forgetting_request(
            statement,
            memory,
        )

    # HISTORICAL

    if action == "historical":

        saved = memory.save_historical_memory(
            content=statement,
            category=category,
            confidence=confidence,
            role="user",
        )

        if saved:
            print(
                f"[Historical memory saved: {category}] "
                f"{statement}"
            )

        return None

    # RETIRE OUTDATED INFORMATION

    if (
        action == "correction"
        and RETIREMENT_RE.search(statement)
    ):

        archived_ids = retire_outdated_memories(
            statement=statement,
            category=category,
            memory=memory,
        )

        print(
            f"[Retired {len(archived_ids)} "
            f"outdated {category} memory/memories]"
        )

        # Preserve the correction as historical information.

        saved = memory.save_historical_memory(
            content=statement,
            category=category,
            confidence=confidence,
            role="user",
        )

        if saved:
            print(
                f"[Historical status saved: {category}]"
            )

        return None

    # SAVE OR UPDATE

    if action in ["save", "correction"]:

        saved = memory.update_memory_by_category(
            content=statement,
            category=category,
            confidence=confidence,
            role="user",
        )

        if saved:

            if action == "correction":
                print(
                    f"[Memory corrected: {category}] "
                    f"{statement}"
                )
            else:
                print(
                    f"[Memory updated: {category}] "
                    f"{statement}"
                )

        else:
            print(
                f"[Memory update skipped: {category}] "
                f"{statement}"
            )

    return None


# =========================================================
# MAIN APPLICATION
# =========================================================

def main():

    print("Isha AI")
    print("Type 'exit' to quit.")
    print("Type 'memory list' to view memories.")
    print("Type 'memory count' to count memories.")
    print("Type 'memory delete <id>' to delete one memory.")
    print("Type 'memory clear' to clear all memories.")
    print()

    # INITIALIZE MEMORY

    memory = Memory()

    # INITIALIZE CONVERSATION HISTORY

    history = ConversationHistory(max_messages=10)

    # LOAD MODEL

    try:
        model = get_model()

    except Exception as error:
        print(f"Model loading error: {error}")
        memory.close()
        return

    # INDEX DOCUMENTS

    try:

        print("Checking documents...")

        vector_store = index_documents()

        if vector_store is not None:

            try:
                collection = vector_store._collection
                count = collection.count()

                print(
                    f"Vector database contains {count} chunk(s)."
                )

            except Exception:
                print("Document indexing complete.")

        print()

    except Exception as error:
        print(f"Document indexing warning: {error}")
        print()

    # CHAT LOOP

    try:

        while True:

            try:
                user_input = input("You: ").strip()

            except (KeyboardInterrupt, EOFError):
                print()
                print("Goodbye!")
                break

            # EMPTY INPUT

            if not user_input:
                continue

            # MEMORY COMMANDS

            if handle_memory_command(user_input, memory):
                continue

            # EXIT

            if user_input.lower() in ["exit", "quit", "bye"]:
                print("Goodbye!")
                break

            # STORE USER MESSAGE IN HISTORY

            latest_user_message = user_input
            history.add_user_message(latest_user_message)

            # PROCESS MEMORY CLASSIFICATIONS

            forget_response = None

            try:

                statements = split_statements(
                    latest_user_message
                )

                for statement in statements:

                    result = classify_statement(statement)

                    if result["action"] == "forget":

                        forget_response = process_memory_statement(
                            statement,
                            memory,
                        )

                    else:

                        process_memory_statement(
                            statement,
                            memory,
                        )

            except Exception as error:

                print(
                    f"Memory processing warning: {error}"
                )

            # HANDLE FORGETTING RESPONSE

            if forget_response is not None:

                print(f"AI: {forget_response}")
                history.add_ai_message(forget_response)
                continue

            # RUN AGENT

            try:

                response = run_agent(
                    model,
                    history,
                    latest_user_message,
                    memory=memory,
                )

                if hasattr(response, "content"):
                    response_content = response.content
                else:
                    response_content = str(response)

                if not isinstance(response_content, str):
                    response_content = str(response_content)

                print(f"AI: {response_content}")

                history.add_ai_message(response_content)

            except Exception as error:
                print(f"AI error: {error}")

    finally:

        # CLOSE MEMORY DATABASE

        try:
            memory.close()
        except Exception:
            pass


# =========================================================
# ENTRY POINT
# =========================================================

if __name__ == "__main__":
    main()
