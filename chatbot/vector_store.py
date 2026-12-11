
import hashlib
import re
import os

from langchain_core.documents import Document
from langchain_chroma import Chroma

from .document_loader import load_all_documents
from .chunker import split_documents
from .embeddings import get_embeddings


# =========================================================
# CONFIGURATION
# =========================================================

CHROMA_PATH = "chroma_db"
COLLECTION_NAME = "ai_learning_documents"

DEFAULT_SEARCH_K = 10
MAX_SEARCH_RESULTS = 10


# =========================================================
# CONTENT HASH
# =========================================================

def get_content_hash(text):
    """Create a stable SHA-256 hash for document content."""

    return hashlib.sha256(
        str(text).encode("utf-8")
    ).hexdigest()


# =========================================================
# RESUME SECTION CONFIGURATION
# =========================================================

RESUME_HEADINGS = {
    "summary": "summary",
    "professional summary": "summary",
    "education": "education",
    "work experience": "work_experience",
    "professional experience": "work_experience",
    "projects": "projects",
    "certifications": "certifications",
    "technical skills": "general_skills",
    "skills": "general_skills",
    "soft skills": "soft_skills",
    "languages": "languages",
}

INTERNSHIP_COMPANIES = {
    "coincent": "Coincent",
    "cantilever labs": "Cantilever Labs",
    "plasmid": "Plasmid",
}


# =========================================================
# RESUME HEADING DETECTION
# =========================================================

def normalize_heading(line):
    """Normalize a possible resume heading."""

    return re.sub(
        r"[^a-z ]",
        "",
        line.strip().lower()
    ).strip()


def split_resume_into_sections(text):
    """
    Split resume text using recognized section headings.

    Each returned item contains:
        section name
        section category
        section content
    """

    lines = text.splitlines()

    sections = []

    current_heading = "Resume"
    current_category = "resume"
    current_lines = []

    for line in lines:

        normalized = normalize_heading(line)

        detected_category = RESUME_HEADINGS.get(
            normalized
        )

        if detected_category:

            content = "\n".join(
                current_lines
            ).strip()

            if content:
                sections.append({
                    "section": current_heading,
                    "category": current_category,
                    "text": content,
                })

            current_heading = line.strip()
            current_category = detected_category
            current_lines = []

        else:
            current_lines.append(line)

    final_content = "\n".join(
        current_lines
    ).strip()

    if final_content:
        sections.append({
            "section": current_heading,
            "category": current_category,
            "text": final_content,
        })

    return sections


# =========================================================
# SPLIT INTERNSHIP EXPERIENCE
# =========================================================

def split_internship_experiences(text):
    """
    Identify individual internship descriptions.

    Includes the Intern/date heading with its correct
    company and prevents dates from leaking into the
    previous company's experience section.
    """

    matches = []

    for company_key, company_name in INTERNSHIP_COMPANIES.items():

        pattern = re.compile(
            re.escape(company_key),
            re.IGNORECASE
        )

        for match in pattern.finditer(text):

            matches.append({
                "start": match.start(),
                "company": company_name,
            })

    matches.sort(
        key=lambda item: item["start"]
    )

    if not matches:

        return [{
            "section": "Work Experience",
            "category": "work_experience",
            "company": "",
            "text": text.strip(),
        }]

    # Find the beginning of each internship heading,
    # including its preceding Intern/date line.
    experience_starts = []

    for match in matches:

        company_start = match["start"]

        line_start = text.rfind(
            "\n",
            0,
            company_start
        ) + 1

        previous_line_end = line_start - 1

        if previous_line_end >= 0:

            previous_line_start = text.rfind(
                "\n",
                0,
                previous_line_end
            ) + 1

            previous_line = text[
                previous_line_start:previous_line_end
            ].strip()

            if re.match(
                r"^intern\b",
                previous_line,
                re.IGNORECASE
            ):
                line_start = previous_line_start

        experience_starts.append(line_start)

    experiences = []

    for index, match in enumerate(matches):

        start = experience_starts[index]

        if index + 1 < len(matches):

            # Stop before the next internship's
            # Intern/date heading.
            end = experience_starts[index + 1]

        else:
            end = len(text)

        experience_text = text[
            start:end
        ].strip()

        if not experience_text:
            continue

        experiences.append({
            "section": "Work Experience",
            "category": "internship_experience",
            "company": match["company"],
            "text": experience_text,
        })

    return experiences


# =========================================================
# BUILD RESUME DOCUMENTS
# =========================================================

def build_resume_documents(text, source):
    """
    Convert a resume into section-aware LangChain documents.

    Internship descriptions and general technical skills
    receive separate metadata categories.
    """

    sections = split_resume_into_sections(text)

    documents = []

    for section in sections:

        section_name = section["section"]
        category = section["category"]
        section_text = section["text"]

        if category == "work_experience":

            experiences = split_internship_experiences(
                section_text
            )

            for experience in experiences:

                experience_text = experience["text"]

                documents.append(
                    Document(
                        page_content=experience_text,
                        metadata={
                            "source": source,
                            "content_hash": get_content_hash(
                                experience_text
                            ),
                            "section": experience["section"],
                            "category": experience["category"],
                            "company": experience["company"],
                        },
                    )
                )

        else:

            documents.append(
                Document(
                    page_content=section_text,
                    metadata={
                        "source": source,
                        "content_hash": get_content_hash(
                            section_text
                        ),
                        "section": section_name,
                        "category": category,
                        "company": "",
                    },
                )
            )

    return documents


# =========================================================
# BUILD DOCUMENTS
# =========================================================

def build_documents():
    """Load documents and convert them into LangChain documents."""

    loaded_documents = []

    try:
        loaded_documents = load_all_documents()

    except Exception as error:
        print(f"Document loading error: {error}")
        return []

    documents = []

    for item in loaded_documents:

        text = str(
            item.get("text", "")
        ).strip()

        source = str(
            item.get("source", "Unknown")
        )

        if not text:
            continue

        filename = os.path.basename(source).lower()

        if filename == "resume.pdf":

            resume_documents = build_resume_documents(
                text,
                source
            )

            documents.extend(
                resume_documents
            )

            print(
                f"Separated resume into "
                f"{len(resume_documents)} section(s)."
            )

        else:

            content_hash = get_content_hash(text)

            document = Document(
                page_content=text,
                metadata={
                    "source": source,
                    "content_hash": content_hash,
                    "section": "Full Document",
                    "category": "document",
                    "company": "",
                },
            )

            documents.append(document)

    return documents


# =========================================================
# GET VECTOR STORE
# =========================================================

def get_vector_store():
    """Connect to the existing persistent Chroma database."""

    embeddings = get_embeddings()

    return Chroma(
        collection_name=COLLECTION_NAME,
        persist_directory=CHROMA_PATH,
        embedding_function=embeddings,
    )


# =========================================================
# INDEX DOCUMENTS
# =========================================================

def index_documents():

    print("Checking documents...")

    documents = build_documents()

    if not documents:

        print("No documents found.")

        return get_vector_store()

    print(
        f"Loaded {len(documents)} document section(s)."
    )

    chunks = split_documents(documents)

    print(
        f"Created {len(chunks)} chunks."
    )

    vector_store = get_vector_store()

    existing = vector_store.get(
        include=["metadatas"]
    )

    existing_ids = existing.get("ids", [])
    existing_metadatas = existing.get("metadatas", [])

    existing_data = {}

    for record_id, metadata in zip(
        existing_ids,
        existing_metadatas,
    ):

        if metadata:
            existing_data[record_id] = metadata

    current_ids = set()

    new_chunks = []
    new_ids = []

    for index, chunk in enumerate(chunks):

        source = chunk.metadata.get(
            "source",
            "Unknown",
        )

        chunk_hash = get_content_hash(
            chunk.page_content
        )

        chunk_id = (
            f"{source}_chunk_{index}_"
            f"{chunk_hash[:12]}"
        )

        chunk.metadata["chunk_id"] = chunk_id

        current_ids.add(chunk_id)

        existing_metadata = existing_data.get(
            chunk_id
        )

        if existing_metadata:

            existing_hash = existing_metadata.get(
                "chunk_content_hash"
            )

            existing_category = existing_metadata.get(
                "category"
            )

            current_category = chunk.metadata.get(
                "category"
            )

            existing_company = existing_metadata.get(
                "company"
            )

            current_company = chunk.metadata.get(
                "company"
            )

            metadata_unchanged = (
                existing_category == current_category
                and existing_company == current_company
            )

            if (
                existing_hash == chunk_hash
                and metadata_unchanged
            ):
                continue

        chunk.metadata["chunk_content_hash"] = chunk_hash

        new_chunks.append(chunk)
        new_ids.append(chunk_id)

    deleted_ids = [
        existing_id
        for existing_id in existing_ids
        if existing_id not in current_ids
    ]

    if deleted_ids:

        print(
            f"Removing {len(deleted_ids)} outdated chunk(s)."
        )

        vector_store.delete(
            ids=deleted_ids
        )

    if new_chunks:

        vector_store.add_documents(
            documents=new_chunks,
            ids=new_ids,
        )

        print(
            f"Added {len(new_chunks)} new or updated chunk(s)."
        )

    elif not deleted_ids:

        print("No new or changed documents.")

    print("\nDocument indexing complete.")

    collection_data = vector_store.get()

    print(
        f"Vector database contains "
        f"{len(collection_data.get('ids', []))} chunks."
    )

    return vector_store


# =========================================================
# SEARCH DOCUMENTS
# =========================================================

def search_documents(
    query,
    k=DEFAULT_SEARCH_K,
    source=None,
    category=None,
    company=None,
):
    """
    Search indexed documents using semantic similarity.

    Optional filters:
        source: Filename, such as resume.pdf.
        category: Metadata category, such as internship_experience.
        company: Company name, such as Coincent.
    """

    query = str(query).strip()

    if not query:
        return []

    try:
        vector_store = get_vector_store()

        search_count = max(
            1,
            min(int(k), MAX_SEARCH_RESULTS),
        )

        filters = []

        if source:
            filters.append({"source": source})

        if category:
            filters.append({"category": category})

        if company:
            filters.append({"company": company})

        search_kwargs = {}

        if len(filters) == 1:
            search_kwargs["filter"] = filters[0]

        elif len(filters) > 1:
            search_kwargs["filter"] = {
                "$and": filters
            }

        results = vector_store.similarity_search_with_score(
            query,
            k=search_count,
            **search_kwargs,
        )

    except Exception as error:
        print(f"Vector search error: {error}")
        return []

    unique_results = []
    seen = set()

    for document, distance in results:

        document_source = document.metadata.get(
            "source",
            "Unknown source",
        )

        chunk_id = document.metadata.get(
            "chunk_id",
            "",
        )

        content = document.page_content.strip()

        unique_key = (
            document_source,
            chunk_id or get_content_hash(content),
        )

        if unique_key in seen:
            continue

        seen.add(unique_key)

        unique_results.append({
            "document": document,
            "source": document_source,
            "chunk_id": chunk_id,
            "distance": float(distance),
        })

    unique_results.sort(
        key=lambda item: item["distance"]
    )

    return unique_results


# =========================================================
# TEST SEARCH
# =========================================================

def test_search(query):

    print(
        f"\nSearching for: {query}"
    )

    results = search_documents(
        query,
        k=DEFAULT_SEARCH_K,
    )

    if not results:

        print("No results found.")

        return

    print(
        f"Found {len(results)} result(s)."
    )

    for index, item in enumerate(
        results,
        start=1,
    ):

        document = item["document"]

        print("\n================================")
        print(f"Result {index}")
        print("================================")

        print(
            f"Source: {item['source']}"
        )

        print(
            f"Section: {document.metadata.get('section')}"
        )

        print(
            f"Category: {document.metadata.get('category')}"
        )

        print(
            f"Company: {document.metadata.get('company')}"
        )

        print(
            f"Chunk: {item['chunk_id']}"
        )

        print(
            f"L2 distance: {item['distance']:.4f}"
        )

        print(
            f"Content:\n{document.page_content}"
        )


# =========================================================
# MAIN TEST
# =========================================================

if __name__ == "__main__":

    test_search(
        "What Python topics are covered in my documents?"
    )