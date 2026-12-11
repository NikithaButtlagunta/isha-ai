from pathlib import Path

from pypdf import PdfReader
from docx import Document


# =========================================================
# DOCUMENTS FOLDER
# =========================================================

# This file is inside:
# ai-learning-phase/chatbot/document_loader.py
#
# Therefore:
# parent = chatbot
# parent.parent = ai-learning-phase

BASE_DIR = Path(__file__).resolve().parent.parent

DOCUMENTS_FOLDER = BASE_DIR / "documents"


# =========================================================
# LOAD TXT
# =========================================================

def load_txt(file_path):
    """
    Load a plain text file.
    """

    with open(
        file_path,
        "r",
        encoding="utf-8"
    ) as file:

        return file.read()


# =========================================================
# LOAD PDF
# =========================================================

def load_pdf(file_path):
    """
    Extract text from a PDF.
    """

    reader = PdfReader(
        str(file_path)
    )

    pages = []

    for page in reader.pages:

        text = page.extract_text()

        if text:

            pages.append(
                text
            )

    return "\n\n".join(
        pages
    )


# =========================================================
# LOAD DOCX
# =========================================================

def load_docx(file_path):
    """
    Extract text from a DOCX file.
    """

    document = Document(
        str(file_path)
    )

    paragraphs = []

    for paragraph in document.paragraphs:

        if paragraph.text.strip():

            paragraphs.append(
                paragraph.text
            )

    return "\n".join(
        paragraphs
    )


# =========================================================
# LOAD SINGLE DOCUMENT
# =========================================================

def load_document(file_path):
    """
    Load a supported document based on its extension.
    """

    file_path = Path(
        file_path
    )

    extension = file_path.suffix.lower()

    if extension == ".txt":

        return load_txt(
            file_path
        )

    elif extension == ".pdf":

        return load_pdf(
            file_path
        )

    elif extension == ".docx":

        return load_docx(
            file_path
        )

    else:

        raise ValueError(
            f"Unsupported file type: {extension}"
        )


# =========================================================
# LOAD ALL DOCUMENTS
# =========================================================

def load_all_documents():
    """
    Load every supported document from the
    project documents folder.
    """

    # -----------------------------------------------------
    # Create documents folder if it doesn't exist
    # -----------------------------------------------------

    DOCUMENTS_FOLDER.mkdir(
        exist_ok=True
    )

    print(
        f"Documents folder: {DOCUMENTS_FOLDER}"
    )

    documents = []

    supported_extensions = {
        ".txt",
        ".pdf",
        ".docx",
    }

    # -----------------------------------------------------
    # Read files
    # -----------------------------------------------------

    for file_path in DOCUMENTS_FOLDER.iterdir():

        if not file_path.is_file():

            continue

        if (
            file_path.suffix.lower()
            not in supported_extensions
        ):

            continue

        try:

            print(
                f"Loading: {file_path.name}"
            )

            text = load_document(
                file_path
            )

            if text and text.strip():

                documents.append(
                    {
                        "source": file_path.name,
                        "text": text,
                    }
                )

                print(
                    f"Loaded: {file_path.name}"
                )

            else:

                print(
                    f"Warning: {file_path.name} contains no text."
                )

        except Exception as error:

            print(
                f"Could not load "
                f"{file_path.name}: {error}"
            )

    # -----------------------------------------------------
    # Summary
    # -----------------------------------------------------

    print(
        f"Total documents loaded: {len(documents)}"
    )

    return documents