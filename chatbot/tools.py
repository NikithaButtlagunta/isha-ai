
import re
from datetime import datetime

from langchain_core.tools import tool

from .vector_store import search_documents as retrieve_documents
from .memory import Memory


# =========================================================
# CONFIGURATION
# =========================================================

RESUME_SOURCE = "resume.pdf"

INTERNSHIP_CATEGORY = "internship_experience"
SKILLS_CATEGORY = "general_skills"

INTERNSHIP_COMPANIES = [
    "Coincent",
    "Cantilever Labs",
    "Plasmid",
]


# =========================================================
# CALCULATOR
# =========================================================

@tool
def calculator(expression: str) -> str:
    """
    Evaluate a mathematical expression.

    Examples:
    245 * 18 + 350
    100 / 5
    (25 + 15) * 2
    """

    try:
        allowed_characters = set(
            "0123456789+-*/().% "
        )

        if not all(
            character in allowed_characters
            for character in expression
        ):
            return "Error: Invalid mathematical expression."

        result = eval(
            expression,
            {"__builtins__": {}},
            {},
        )

        return str(result)

    except Exception as error:
        return f"Calculation error: {error}"


# =========================================================
# CURRENT DATE AND TIME
# =========================================================

@tool
def get_current_time() -> str:
    """
    Get the current date and time.
    """

    return datetime.now().strftime(
        "%A, %B %d, %Y at %I:%M:%S %p"
    )


# =========================================================
# DOCUMENT METADATA HELPERS
# =========================================================

def get_document_metadata(result):
    """Return metadata from a retrieved document."""

    document = result.get("document")

    if hasattr(document, "metadata"):
        return document.metadata

    return {}


def get_document_content(result):
    """Return the text content of a retrieved document."""

    document = result.get("document")

    if hasattr(document, "page_content"):
        return document.page_content.strip()

    return str(document).strip()


# =========================================================
# REMOVE DUPLICATE DOCUMENT CHUNKS
# =========================================================

def remove_duplicate_chunks(results):
    """
    Remove duplicate document chunks while preserving
    their original retrieval order.
    """

    unique_results = []
    seen = set()

    for result in results:

        content = get_document_content(result)

        source = str(
            result.get("source", "")
        ).strip()

        chunk_id = str(
            result.get("chunk_id", "")
        ).strip()

        if not content:
            continue

        if chunk_id:
            duplicate_key = (
                source.lower(),
                chunk_id.lower(),
            )

        else:
            normalized_content = re.sub(
                r"\s+",
                " ",
                content.lower(),
            )

            duplicate_key = (
                source.lower(),
                normalized_content,
            )

        if duplicate_key in seen:
            continue

        seen.add(duplicate_key)
        unique_results.append(result)

    return unique_results


# =========================================================
# QUESTION TYPE DETECTION
# =========================================================

def detect_requested_companies(query):
    """Find internship companies explicitly named in a query."""

    query_lower = query.lower()

    return [
        company
        for company in INTERNSHIP_COMPANIES
        if company.lower() in query_lower
    ]


def is_internship_question(query):
    """Determine whether a question concerns internship experience."""

    query_lower = query.lower()

    internship_terms = [
        "internship",
        "internships",
        "intern",
        "during my internship",
        "during my internships",
        "internship experience",
    ]

    return any(
        term in query_lower
        for term in internship_terms
    )


def is_programming_language_question(query):
    """Detect questions about programming languages."""

    query_lower = query.lower()

    language_terms = [
        "programming language",
        "programming languages",
        "coding language",
        "coding languages",
        "which languages",
        "what languages",
        "language did i use",
        "languages did i use",
    ]

    return any(
        term in query_lower
        for term in language_terms
    )


def is_internship_skill_question(query):
    """
    Detect questions about internship responsibilities,
    technologies, skills, and experience.

    A company name can establish internship context even
    when the question does not contain the word internship.
    """

    query_lower = query.lower()

    skill_terms = [
        "skill",
        "skills",
        "technical",
        "developed",
        "learned",
        "gained",
        "experience",
        "responsibility",
        "responsibilities",
        "worked with",
        "used",
        "technologies",
        "technology",
        "language",
        "languages",
        "programming language",
        "programming languages",
        "what did i do",
        "what have i done",
        "what was my role",
        "what were my tasks",
        "what did i work on",
        "tell me about my",
        "describe my",
    ]

    has_experience_context = (
        is_internship_question(query)
        or bool(detect_requested_companies(query))
    )

    return (
        has_experience_context
        and any(
            term in query_lower
            for term in skill_terms
        )
    )


def is_general_skills_question(query):
    """Detect general resume technical skills questions."""

    query_lower = query.lower()

    skill_terms = [
        "technical skills",
        "general skills",
        "skills listed",
        "skills mentioned",
        "programming skills",
        "what skills do i have",
        "which skills do i have",
    ]

    return (
        not is_internship_question(query)
        and any(
            term in query_lower
            for term in skill_terms
        )
    )


# =========================================================
# METADATA-BASED RESUME RETRIEVAL
# =========================================================

def retrieve_internship_documents(
    query,
    companies=None,
):
    """
    Retrieve only internship experience sections.

    General technical skills are excluded.
    Company metadata is used to isolate each internship.
    """

    if companies is None:
        companies = INTERNSHIP_COMPANIES

    results = []

    for company in companies:

        company_query = (
            f"{company} internship responsibilities "
            f"skills technologies projects work experience"
        )

        company_results = retrieve_documents(
            company_query,
            k=10,
            source=RESUME_SOURCE,
            category=INTERNSHIP_CATEGORY,
            company=company,
        )

        results.extend(company_results)

    return remove_duplicate_chunks(results)


def retrieve_general_skills(query):
    """Retrieve only the general Technical Skills section."""

    results = retrieve_documents(
        query,
        k=10,
        source=RESUME_SOURCE,
        category=SKILLS_CATEGORY,
    )

    return remove_duplicate_chunks(results)


# =========================================================
# AI-BASED DOCUMENT RELEVANCE FILTER
# =========================================================

def select_relevant_documents(query, results):
    """
    Select relevant document excerpts.

    Internship and general skills questions are handled
    through metadata-based retrieval before reaching this
    normal LLM relevance filter.
    """

    if not results:
        return []

    try:
        excerpts = []

        for index, result in enumerate(
            results,
            start=1,
        ):

            content = get_document_content(result)

            metadata = get_document_metadata(result)

            excerpts.append({
                "index": index,
                "source": result.get(
                    "source",
                    "Unknown",
                ),
                "chunk_id": result.get(
                    "chunk_id",
                    "Unknown",
                ),
                "category": metadata.get(
                    "category",
                    "Unknown",
                ),
                "company": metadata.get(
                    "company",
                    "",
                ),
                "content": content,
                "result": result,
            })

        from .model import get_plain_model

        model = get_plain_model()

        excerpt_text = "\n".join(
            f"""
EXCERPT {item['index']}
Source: {item['source']}
Category: {item['category']}
Company: {item['company']}
Chunk: {item['chunk_id']}
Content:
{item['content'][:2500]}
"""
            for item in excerpts
        )

        prompt = f"""
You are a document relevance classifier.

USER QUESTION:
{query}

RETRIEVED DOCUMENT EXCERPTS:
{excerpt_text}

Select excerpts that directly contain information useful
for answering the question.

Rules:
1. Select directly relevant excerpts.
2. Include continuation excerpts when appropriate.
3. Do not select unrelated material.
4. For resume questions, include relevant experience,
   responsibilities, projects, and certifications.
5. Do not reject an excerpt merely because it starts
   in the middle of a sentence.

OUTPUT FORMAT:
RELEVANT: 1, 3

Or:
RELEVANT: NONE

Return only the requested format.
"""

        response = model.invoke(prompt)

        content = str(
            getattr(response, "content", response)
        ).strip()

        print("\n========== RELEVANCE FILTER ==========")
        print("Question:", query)
        print("Model selection:", content)
        print("======================================\n")

        match = re.fullmatch(
            r"RELEVANT\s*:\s*(.+)",
            content,
            re.IGNORECASE,
        )

        if not match:
            return []

        selection = match.group(1).strip()

        if selection.upper() == "NONE":
            return []

        selected_numbers = re.findall(
            r"\d+",
            selection,
        )

        selected_indices = []

        for number in selected_numbers:

            index = int(number) - 1

            if (
                0 <= index < len(results)
                and index not in selected_indices
            ):
                selected_indices.append(index)

        selected_indices.sort()

        return [
            results[index]
            for index in selected_indices
        ][:10]

    except Exception as error:

        print(
            f"[Document relevance filter error: {error}]"
        )

        return []


# =========================================================
# DOCUMENT SEARCH TOOL
# =========================================================

@tool
def search_documents(query: str) -> str:
    """
    Search uploaded documents using semantic similarity.

    Supports:
    - General technical skills.
    - Internship skills and responsibilities.
    - Internship programming languages.
    - Company-specific internship comparisons.
    - Normal document search.
    """

    try:
        requested_companies = detect_requested_companies(
            query
        )

        internship_question = is_internship_question(
            query
        )

        internship_skill_question = (
            is_internship_skill_question(query)
        )

        programming_language_question = (
            is_programming_language_question(query)
        )

        general_skills_question = (
            is_general_skills_question(query)
        )

        # =================================================
        # STEP 1: COMPANY COMPARISON
        # =================================================

        if len(requested_companies) >= 2:

            print(
                "\n[Document Search] Company comparison detected."
            )

            results = retrieve_internship_documents(
                query,
                companies=requested_companies,
            )

        # =================================================
        # STEP 2: INTERNSHIP PROGRAMMING LANGUAGES
        # =================================================

        elif (
            (internship_question or requested_companies)
            and programming_language_question
        ):

            print(
                "\n[Document Search] Internship programming "
                "language question detected."
            )

            results = retrieve_internship_documents(
                query,
                companies=requested_companies or INTERNSHIP_COMPANIES,
            )

        # =================================================
        # STEP 3: INTERNSHIP SKILLS AND RESPONSIBILITIES
        # =================================================

        elif internship_skill_question:

            print(
                "\n[Document Search] Internship skills "
                "and responsibilities question detected."
            )

            if requested_companies:
                companies = requested_companies
            else:
                companies = INTERNSHIP_COMPANIES

            results = retrieve_internship_documents(
                query,
                companies=companies,
            )

        # =================================================
        # STEP 4: GENERAL TECHNICAL SKILLS
        # =================================================

        elif general_skills_question:

            print(
                "\n[Document Search] General technical "
                "skills question detected."
            )

            results = retrieve_general_skills(
                query
            )

        # =================================================
        # STEP 5: NORMAL DOCUMENT SEARCH
        # =================================================

        else:

            print(
                "\n[Document Search] Normal semantic search."
            )

            results = retrieve_documents(
                query,
                k=6,
            )

        # =================================================
        # STEP 6: CHECK RESULTS
        # =================================================

        results = remove_duplicate_chunks(
            results
        )

        if not results:

            return (
                "No relevant information was found in the "
                "indexed documents. Check that the document "
                "sections and metadata have been indexed."
            )

        # =================================================
        # STEP 7: RELEVANCE FILTER
        # =================================================

        if (
            len(requested_companies) >= 2
            or internship_question
            or internship_skill_question
            or general_skills_question
        ):

            # These searches already use precise metadata filters.
            relevant_results = results

        else:

            relevant_results = select_relevant_documents(
                query,
                results,
            )

        if not relevant_results:

            return (
                "The indexed documents returned nearby "
                "search matches, but none contained information "
                "directly relevant to the question."
            )

        # =================================================
        # STEP 8: FORMAT DOCUMENT CONTEXT
        # =================================================

        formatted_results = []

        for index, result in enumerate(
            relevant_results,
            start=1,
        ):

            content = get_document_content(result)

            metadata = get_document_metadata(result)

            source = result.get(
                "source",
                "Unknown",
            )

            chunk_id = result.get(
                "chunk_id",
                "Unknown",
            )

            distance = result.get(
                "distance",
                "Unknown",
            )

            category = metadata.get(
                "category",
                "Unknown",
            )

            company = metadata.get(
                "company",
                "",
            )

            formatted_results.append(
                f"""
DOCUMENT RESULT {index}

Source: {source}
Category: {category}
Company: {company}
Chunk: {chunk_id}
L2 distance: {distance}

Content:
{content}
"""
            )

        document_context = "\n".join(
            formatted_results
        )

        # =================================================
        # STEP 9: DEBUGGING OUTPUT
        # =================================================

        print(
            "\n========== DOCUMENT DEBUG =========="
        )

        print("USER QUERY:", query)

        print(
            "INITIAL RETRIEVAL COUNT:",
            len(results),
        )

        print(
            "RELEVANT DOCUMENT COUNT:",
            len(relevant_results),
        )

        print("\nRETRIEVED DOCUMENT CONTEXT:")

        print(document_context)

        print(
            "\n=====================================\n"
        )

        # =================================================
        # STEP 10: RETURN DOCUMENT CONTEXT TO AGENT
        # =================================================

        return document_context

    except Exception as error:

        print(
            f"[Document search error: {error}]"
        )

        return (
            "An error occurred while searching the "
            "uploaded documents."
        )


# =========================================================
# MEMORY CATEGORY DETECTION
# =========================================================

def detect_memory_category(query):
    """
    Identify the memory category associated with a query.
    """

    query = str(query).lower().strip()

    category_keywords = {

        "identity": [
            "name",
            "identity",
            "who am i",
        ],

        "work": [
            "job",
            "work",
            "career",
            "profession",
            "employment",
            "role",
        ],

        "education": [
            "education",
            "degree",
            "university",
            "college",
            "student",
            "study",
        ],

        "skills": [
            "skill",
            "skills",
            "python",
            "sql",
            "java",
            "programming",
            "technology",
            "technical",
        ],

        "projects": [
            "project",
            "projects",
            "built",
            "developed",
            "created",
        ],

        "goals": [
            "goal",
            "goals",
            "career goal",
            "aspiration",
        ],

        "preferences": [
            "prefer",
            "preference",
            "like",
            "dislike",
        ],

        "learning": [
            "learning",
            "studying",
            "currently learning",
        ],
    }

    for category, keywords in category_keywords.items():

        if any(
            keyword in query
            for keyword in keywords
        ):
            return category

    return ""


# =========================================================
# MEMORY SEARCH TOOL
# =========================================================

@tool
def search_memory(
    query: str,
    category: str = "",
) -> str:
    """
    Search the user's long-term personal memory.

    Use this tool to retrieve stored information about
    identity, work, education, skills, projects, goals,
    preferences, and learning.
    """

    memory = None

    try:

        memory = Memory()

        selected_category = (
            category.strip().lower()
            if category
            else detect_memory_category(query)
        )

        if selected_category:

            results = memory.get_memories_by_category(
                selected_category,
                role="user",
            )

        else:

            results = memory.search_memory(
                query
            )

        if not results:

            return (
                "No stored memory was found for this query."
            )

        formatted_results = []

        for result in results:

            if isinstance(result, dict):

                content = result.get(
                    "content",
                    "",
                )

                result_category = result.get(
                    "category",
                    selected_category or "general",
                )

            elif hasattr(result, "keys"):

                content = (
                    result["content"]
                    if "content" in result.keys()
                    else ""
                )

                result_category = (
                    result["category"]
                    if "category" in result.keys()
                    else selected_category or "general"
                )

            elif isinstance(result, (tuple, list)):

                if len(result) >= 4:

                    # Memory.search_memory() returns:
                    # (role, content, score, category)

                    content = result[1]
                    result_category = result[3]

                elif len(result) >= 2:

                    content = result[1]

                    result_category = (
                        selected_category or "general"
                    )

                else:
                    continue

            else:
                continue

            if not content:
                continue

            formatted_results.append(
                f"[{result_category}] {content}"
            )

        if not formatted_results:

            return (
                "No readable stored memory was found."
            )

        return "\n".join(
            formatted_results
        )

    except Exception as error:

        print(
            f"[Memory search error: {error}]"
        )

        return (
            f"Memory search error: {error}"
        )

    finally:

        if memory is not None:

            try:
                memory.close()

            except Exception:
                pass


# =========================================================
# REGISTER AVAILABLE TOOLS
# =========================================================

TOOLS = {
    "calculator": calculator,
    "get_current_time": get_current_time,
    "search_documents": search_documents,
    "search_memory": search_memory,
}


# =========================================================
# EXPORT TOOL LIST
# =========================================================

AVAILABLE_TOOLS = list(
    TOOLS.values()
)
