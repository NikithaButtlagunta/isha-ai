
import os
import re
import sqlite3
import time
from datetime import datetime


# =========================================================
# DATABASE CONFIGURATION
# =========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "memory.db")


# =========================================================
# MEMORY CATEGORIES
# =========================================================

MEMORY_CATEGORIES = {
    "identity",
    "work",
    "education",
    "skills",
    "projects",
    "goals",
    "preferences",
    "learning",
}


# =========================================================
# DETECTION PATTERNS
# =========================================================

HISTORICAL_RE = re.compile(
    r"\b(previously|formerly|used to|in the past|"
    r"previous|former|stopped working|"
    r"left my job|quit my job)\b",
    re.IGNORECASE,
)

CURRENT_RE = re.compile(
    r"\b(now|currently|at present|as of now|"
    r"my new|i work as|i am working as|"
    r"i work at|i am working at|my current)\b",
    re.IGNORECASE,
)

CORRECTION_RE = re.compile(
    r"\b(actually|correction|to clarify|update|"
    r"instead|changed|switched|my new|no longer|"
    r"not anymore|stopped|left|quit|now)\b",
    re.IGNORECASE,
)


# =========================================================
# STOP WORDS
# =========================================================

STOP_WORDS = {
    "a", "an", "the", "i", "im", "i'm", "ive", "i've",
    "my", "me", "mine", "am", "is", "are", "was", "were",
    "be", "been", "being", "do", "does", "did", "not",
    "no", "longer", "anymore", "now", "currently",
    "actually", "really", "just", "that", "this", "to",
    "of", "in", "on", "at", "for", "with", "and", "or",
    "but", "as", "have", "has", "had", "know", "knows",
    "use", "uses", "using", "work", "works", "working",
    "role", "job", "goal", "goals", "want", "would",
    "like", "prefer", "pursuing", "studying", "study",
    "learn", "learning", "experience", "experienced",
    "skilled", "skill", "skills", "myself", "about",
    "from", "into", "became", "become", "changed",
    "change", "switched", "instead", "correction",
    "update", "new",
}


# =========================================================
# MEMORY CLASS
# =========================================================

class Memory:
    """
    SQLite long-term memory.

    Features:
    - Duplicate prevention
    - Current fact updates
    - Historical memory preservation
    - Category-based memory management
    - Preference fact slots
    - Safe targeted memory matching
    - Memory archiving and retirement
    - Search and memory counting
    """

    # -----------------------------------------------------
    # INITIALIZATION
    # -----------------------------------------------------

    def __init__(self, db_path=DATABASE_PATH):

        self.db_path = db_path

        self.connection = sqlite3.connect(
            db_path,
            timeout=30,
            check_same_thread=False,
        )

        self.connection.row_factory = sqlite3.Row

        self.connection.execute("PRAGMA busy_timeout=30000")
        self.connection.execute("PRAGMA synchronous=NORMAL")

        self.create_table()
        self.migrate_database()

    # -----------------------------------------------------
    # CREATE TABLE
    # -----------------------------------------------------

    def create_table(self):

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                category TEXT DEFAULT '',
                confidence TEXT DEFAULT 'high',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER NOT NULL DEFAULT 1
            )
        """)

        self.connection.commit()

    # -----------------------------------------------------
    # DATABASE MIGRATION
    # -----------------------------------------------------

    def migrate_database(self):

        columns = {
            row["name"]
            for row in self.connection.execute(
                "PRAGMA table_info(messages)"
            ).fetchall()
        }

        required = {
            "category": "TEXT DEFAULT ''",
            "confidence": "TEXT DEFAULT 'high'",
            "created_at": "TEXT DEFAULT CURRENT_TIMESTAMP",
            "is_active": "INTEGER NOT NULL DEFAULT 1",
        }

        for column, definition in required.items():

            if column not in columns:

                self.connection.execute(
                    f"ALTER TABLE messages ADD COLUMN "
                    f"{column} {definition}"
                )

        self.connection.execute("""
            UPDATE messages
            SET category = ''
            WHERE category IS NULL
        """)

        self.connection.execute("""
            UPDATE messages
            SET confidence = 'high'
            WHERE confidence IS NULL
        """)

        self.connection.execute("""
            UPDATE messages
            SET is_active = 1
            WHERE is_active IS NULL
        """)

        self.connection.commit()

    # -----------------------------------------------------
    # SAFE COMMIT
    # -----------------------------------------------------

    def _safe_commit(self, retries=5):

        for attempt in range(retries):

            try:
                self.connection.commit()
                return True

            except sqlite3.OperationalError as error:

                if "locked" not in str(error).lower():
                    raise

                time.sleep(0.2 * (attempt + 1))

        return False

    # =====================================================
    # HELPERS
    # =====================================================

    @staticmethod
    def validate_category(category):

        category = str(category).strip().lower()

        if category not in MEMORY_CATEGORIES:
            raise ValueError(
                f"Invalid memory category: {category}"
            )

        return category

    @staticmethod
    def _normalize_content(content):

        text = str(content).strip().lower()
        text = re.sub(r"[^\w+#]+", " ", text)

        return re.sub(r"\s+", " ", text).strip()

    @staticmethod
    def _meaningful_tokens(content):

        tokens = re.findall(
            r"[a-zA-Z0-9+#.]+",
            str(content).lower()
        )

        return {
            token.strip(".")
            for token in tokens
            if token.strip(".")
            and token.strip(".") not in STOP_WORDS
        }

    @staticmethod
    def _tokenize(text):
        """
        Tokenize text consistently.

        Java.
        Java,
        Java!
        Java

        all produce the token: java
        """

        tokens = re.findall(
            r"[a-zA-Z0-9+#.]+",
            str(text).lower()
        )

        return {
            token.strip(".")
            for token in tokens
            if token.strip(".")
        }

    @staticmethod
    def _is_historical_statement(content):

        return bool(HISTORICAL_RE.search(str(content)))

    @staticmethod
    def _extract_skill_transition(content):
        """
        Identify explicit changes such as "switched from Java to Python".
        Returns (old_skill, new_skill), or None.
        """

        text = str(content).lower()

        patterns = [
            (
                r"\b(?:switch(?:ed|ing)?|change(?:d|ing)?|"
                r"move(?:d|ing)?)\s+from\s+"
                r"([a-z][a-z0-9+#.]*)\s+to\s+"
                r"([a-z][a-z0-9+#.]*)\b"
            ),
            (
                r"\breplace(?:d|ing)?\s+"
                r"([a-z][a-z0-9+#.]*)\s+with\s+"
                r"([a-z][a-z0-9+#.]*)\b"
            ),
        ]

        for pattern in patterns:
            match = re.search(pattern, text)

            if match:
                old_skill = match.group(1).rstrip(".")
                new_skill = match.group(2).rstrip(".")

                if old_skill != new_skill:
                    return old_skill, new_skill

        return None

    # =====================================================
    # FACT IDENTIFICATION
    # =====================================================

    @staticmethod
    def _fact_slot(category, content):

        text = str(content).lower()

        if category == "identity":

            if re.search(r"\bname\b", text):
                return "name"

        if category == "work":

            if re.search(
                r"\b(job|role|profession|position|"
                r"work as|working as|career)\b",
                text
            ):
                return "job_role"

            employer_match = re.search(
                r"\b(?:work(?:ing)?\s+at|employed\s+at|"
                r"(?:my\s+)?(?:company|employer)\s+(?:is|:))\s+"
                r"([^.!?;]+)",
                text,
            )

            if employer_match:
                employer_name = re.sub(
                    r"\s+",
                    " ",
                    employer_match.group(1),
                ).strip(" ,.-")

                if employer_name:
                    return f"employer:{employer_name}"

        if category == "education":

            if re.search(
                r"\b(student status|currently studying|"
                r"currently pursuing|enrolled|graduated|"
                r"graduation|studying|pursuing)\b",
                text
            ):
                return "student_status"

            if re.search(
                r"\b(master'?s|masters|bachelor'?s|"
                r"bachelors|phd|doctorate|degree)\b",
                text
            ):
                return "degree"

            if re.search(
                r"\b(university|college|school|institution)\b",
                text
            ):
                return "institution"

        if category == "goals":

            if re.search(
                r"\b(my goal|my primary goal|my main goal)\b",
                text
            ):
                return "primary_goal"

        if category == "skills":

            transition = Memory._extract_skill_transition(text)

            if transition:
                return f"skill:{transition[1]}"

            skill_match = re.search(
                r"\b(?:use|know|uses|knows|using|"
                r"experience with|skilled in|"
                r"proficient in|work with)\s+"
                r"([a-z][a-z0-9+#.]*)",
                text
            )

            if skill_match:
                skill = skill_match.group(1).rstrip(".")
                return f"skill:{skill}"

        if category == "preferences":

            if re.search(
                r"\b(python|java|javascript|typescript|"
                r"programming|coding|development language|"
                r"programming language)\b",
                text
            ):
                return "preference:programming"

            if re.search(
                r"\b(ai development|artificial intelligence|"
                r"machine learning|deep learning)\b",
                text
            ):
                return "preference:ai_development"

            if re.search(
                r"\b(interface|ui|ux|design|theme|colors|"
                r"color scheme|appearance)\b",
                text
            ):
                return "preference:interface"

            if re.search(
                r"\b(food|cuisine|restaurant|eating)\b",
                text
            ):
                return "preference:food"

            return "preference:general"

        return None

    # =====================================================
    # SUPERSEDE LOGIC
    # =====================================================

    def _should_supersede(
        self,
        category,
        new_content,
        old_content
    ):

        new_text = str(new_content).strip().lower()
        old_text = str(old_content).strip().lower()

        if (
            self._normalize_content(new_text)
            == self._normalize_content(old_text)
        ):
            return False

        if self._is_historical_statement(new_text):
            return False

        new_slot = self._fact_slot(category, new_text)
        old_slot = self._fact_slot(category, old_text)

        if not new_slot or new_slot != old_slot:
            return False

        if category == "identity":
            return new_slot == "name"

        if category == "work":

            return bool(
                CURRENT_RE.search(new_text)
                or CORRECTION_RE.search(new_text)
            )

        if category == "education":

            if new_slot == "student_status":
                return bool(
                    CURRENT_RE.search(new_text)
                    or CORRECTION_RE.search(new_text)
                )

            return bool(CORRECTION_RE.search(new_text))

        if category == "goals":
            return new_slot == "primary_goal"

        if category == "preferences":

            return bool(
                CORRECTION_RE.search(new_text)
                or re.search(
                    r"\b(i prefer|my preference is)\b",
                    new_text
                )
            )

        return bool(
            CORRECTION_RE.search(new_text)
            and (
                self._meaningful_tokens(new_text)
                & self._meaningful_tokens(old_text)
            )
        )

    # =====================================================
    # SAVE MEMORY
    # =====================================================

    def save_memory(
        self,
        content,
        category="",
        confidence="high",
        role="user"
    ):

        if not str(content).strip() or not str(category).strip():
            return None

        return self.update_memory_by_category(
            content=content,
            category=category,
            confidence=confidence,
            role=role
        )

    # =====================================================
    # UPDATE MEMORY BY CATEGORY
    # =====================================================

    def update_memory_by_category(
        self,
        content,
        category,
        confidence="high",
        role="user"
    ):

        category = self.validate_category(category)
        content = str(content).strip()

        if not content:
            return None

        confidence = str(confidence).strip().lower()
        normalized = self._normalize_content(content)
        historical = self._is_historical_statement(content)

        try:

            self.connection.execute("BEGIN IMMEDIATE")

            rows = self.connection.execute(
                """
                SELECT id, role, content, is_active
                FROM messages
                WHERE category = ?
                ORDER BY id ASC
                """,
                (category,)
            ).fetchall()

            # Explicit skill transitions archive only the old skill.
            # Other skills (for example SQL) remain active.
            if category == "skills" and not historical:
                transition = self._extract_skill_transition(content)

                if transition:
                    old_skill, new_skill = transition
                    old_slot = f"skill:{old_skill}"

                    for row in rows:
                        if (
                            row["role"] != role
                            or not row["is_active"]
                        ):
                            continue

                        if self._fact_slot(
                            "skills",
                            row["content"]
                        ) == old_slot:
                            self.connection.execute(
                                """
                                UPDATE messages
                                SET is_active = 0
                                WHERE id = ?
                                """,
                                (row["id"],)
                            )


            matches = [
                row for row in rows
                if row["role"] == role
                and self._normalize_content(row["content"]) == normalized
            ]

            if matches:

                keep_id = matches[0]["id"]

                for duplicate in matches[1:]:

                    if duplicate["is_active"]:

                        self.connection.execute(
                            """
                            UPDATE messages
                            SET is_active = 0
                            WHERE id = ?
                            """,
                            (duplicate["id"],)
                        )

                if not historical:

                    self.connection.execute(
                        """
                        UPDATE messages
                        SET is_active = 1,
                            confidence = ?,
                            created_at = ?
                        WHERE id = ?
                        """,
                        (
                            confidence,
                            datetime.now().isoformat(timespec="seconds"),
                            keep_id
                        )
                    )

                    for row in rows:

                        if (
                            row["id"] == keep_id
                            or row["role"] != role
                            or not row["is_active"]
                        ):
                            continue

                        if self._should_supersede(
                            category,
                            content,
                            row["content"]
                        ):

                            self.connection.execute(
                                """
                                UPDATE messages
                                SET is_active = 0
                                WHERE id = ?
                                """,
                                (row["id"],)
                            )

                if not self._safe_commit():
                    raise RuntimeError("Database remained locked.")

                return keep_id

            if not historical:

                for row in rows:

                    if (
                        row["role"] != role
                        or not row["is_active"]
                    ):
                        continue

                    if self._should_supersede(
                        category,
                        content,
                        row["content"]
                    ):

                        self.connection.execute(
                            """
                            UPDATE messages
                            SET is_active = 0
                            WHERE id = ?
                            """,
                            (row["id"],)
                        )

            cursor = self.connection.execute(
                """
                INSERT INTO messages
                (
                    role,
                    content,
                    category,
                    confidence,
                    created_at,
                    is_active
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    role,
                    content,
                    category,
                    confidence,
                    datetime.now().isoformat(timespec="seconds"),
                    0 if historical else 1
                )
            )

            if not self._safe_commit():
                raise RuntimeError("Database remained locked.")

            return cursor.lastrowid

        except Exception:
            self.connection.rollback()
            raise

    # =====================================================
    # SAVE HISTORICAL MEMORY
    # =====================================================

    def save_historical_memory(
        self,
        content,
        category,
        confidence="high",
        role="user"
    ):

        category = self.validate_category(category)
        content = str(content).strip()

        if not content:
            return None

        normalized = self._normalize_content(content)
        confidence = str(confidence).strip().lower()

        try:

            self.connection.execute("BEGIN IMMEDIATE")

            rows = self.connection.execute(
                """
                SELECT id, content, is_active
                FROM messages
                WHERE category = ?
                  AND role = ?
                ORDER BY id ASC
                """,
                (category, role)
            ).fetchall()

            for row in rows:

                if self._normalize_content(row["content"]) == normalized:

                    if row["is_active"]:

                        self.connection.execute(
                            """
                            UPDATE messages
                            SET is_active = 0
                            WHERE id = ?
                            """,
                            (row["id"],)
                        )

                    if not self._safe_commit():
                        raise RuntimeError("Database remained locked.")

                    return row["id"]

            cursor = self.connection.execute(
                """
                INSERT INTO messages
                (
                    role,
                    content,
                    category,
                    confidence,
                    created_at,
                    is_active
                )
                VALUES (?, ?, ?, ?, ?, 0)
                """,
                (
                    role,
                    content,
                    category,
                    confidence,
                    datetime.now().isoformat(timespec="seconds"),
                )
            )

            if not self._safe_commit():
                raise RuntimeError("Database remained locked.")

            return cursor.lastrowid

        except Exception:
            self.connection.rollback()
            raise

    # =====================================================
    # RETIRE A FACT BY SUBJECT
    # =====================================================

    def retire_memory(
        self,
        keywords,
        category=None,
        role="user",
    ):
        """
        Archive active memories matching exact subject tokens.
        """

        matches = self.find_active_memories(
            keywords=keywords,
            category=category,
            role=role,
        )

        archived_ids = []

        for row in matches:

            if self.archive_memory(row["id"]):
                archived_ids.append(row["id"])

        return archived_ids

    # =====================================================
    # GET ALL MEMORIES
    # =====================================================

    def get_all_memories(
        self,
        include_history=False,
        role="user"
    ):

        query = """
            SELECT
                id,
                role,
                content,
                category,
                confidence,
                created_at
            FROM messages
            WHERE category IS NOT NULL
              AND category != ''
        """

        parameters = []

        if not include_history:
            query += " AND is_active = 1"

        if role is not None:
            query += " AND role = ?"
            parameters.append(role)

        query += " ORDER BY id ASC"

        return self.connection.execute(
            query,
            parameters
        ).fetchall()

    def get_all_messages(self):
        return self.get_all_memories(role=None)

    # =====================================================
    # GET HISTORICAL MEMORIES
    # =====================================================

    def get_historical_memories(
        self,
        category=None,
        limit=50,
        role="user"
    ):

        limit = max(0, int(limit))

        query = """
            SELECT
                id,
                role,
                content,
                category,
                confidence,
                created_at,
                is_active
            FROM messages
            WHERE category IS NOT NULL
              AND category != ''
              AND is_active = 0
        """

        parameters = []

        if category:
            category = self.validate_category(category)
            query += " AND category = ?"
            parameters.append(category)

        if role is not None:
            query += " AND role = ?"
            parameters.append(role)

        query += " ORDER BY id ASC LIMIT ?"
        parameters.append(limit)

        return self.connection.execute(
            query,
            parameters
        ).fetchall()

    # =====================================================
    # GET MEMORIES BY CATEGORY
    # =====================================================

    def get_memories_by_category(
        self,
        category,
        role="user"
    ):

        category = self.validate_category(category)

        query = """
            SELECT
                id,
                role,
                content,
                category,
                confidence,
                created_at
            FROM messages
            WHERE category = ?
              AND is_active = 1
        """

        parameters = [category]

        if role is not None:
            query += " AND role = ?"
            parameters.append(role)

        query += " ORDER BY id ASC"

        return self.connection.execute(
            query,
            parameters
        ).fetchall()

    # =====================================================
    # GET LATEST MEMORY
    # =====================================================

    def get_latest_memory(
        self,
        category=None,
        role="user"
    ):

        query = """
            SELECT
                id,
                role,
                content,
                category,
                confidence,
                created_at
            FROM messages
            WHERE category IS NOT NULL
              AND category != ''
              AND is_active = 1
        """

        parameters = []

        if category:
            category = self.validate_category(category)
            query += " AND category = ?"
            parameters.append(category)

        if role is not None:
            query += " AND role = ?"
            parameters.append(role)

        query += " ORDER BY id DESC LIMIT 1"

        return self.connection.execute(
            query,
            parameters
        ).fetchone()

    # =====================================================
    # SEARCH MEMORY
    # =====================================================

    def search_memory(
        self,
        query,
        limit=5,
        minimum_similarity=0.30,
        category=None,
        role="user"
    ):

        query = str(query).strip().lower()
        limit = max(0, int(limit))

        if not query or limit == 0:
            return []

        sql = """
            SELECT role, content, category
            FROM messages
            WHERE category IS NOT NULL
              AND category != ''
              AND is_active = 1
        """

        parameters = []

        if category:
            category = self.validate_category(category)
            sql += " AND category = ?"
            parameters.append(category)

        if role is not None:
            sql += " AND role = ?"
            parameters.append(role)

        sql += " ORDER BY id DESC"

        rows = self.connection.execute(
            sql,
            parameters
        ).fetchall()

        query_tokens = self._tokenize(query)
        results = []

        for row in rows:

            content = str(row["content"])
            content_tokens = self._tokenize(content)

            if not content_tokens:
                continue

            if query in content.lower():
                score = 1.0

            elif query_tokens:
                score = (
                    len(query_tokens & content_tokens)
                    / len(query_tokens)
                )

            else:
                score = 0.0

            if score >= minimum_similarity:

                results.append(
                    (
                        row["role"],
                        content,
                        score,
                        row["category"]
                    )
                )

        results.sort(
            key=lambda item: item[2],
            reverse=True
        )

        return results[:limit]

    # =====================================================
    # FIND ACTIVE MEMORIES FOR FORGETTING
    # =====================================================

    def find_active_memories(
        self,
        keywords=None,
        category=None,
        limit=20,
        role="user",
    ):

        limit = max(1, int(limit))

        query = """
            SELECT
                id,
                role,
                content,
                category,
                confidence,
                created_at,
                is_active
            FROM messages
            WHERE category IS NOT NULL
              AND category != ''
              AND is_active = 1
        """

        parameters = []

        if category:
            category = self.validate_category(category)
            query += " AND category = ?"
            parameters.append(category)

        if role is not None:
            query += " AND role = ?"
            parameters.append(role)

        query += " ORDER BY id DESC"

        rows = self.connection.execute(
            query,
            parameters
        ).fetchall()

        if not keywords:
            return rows[:limit]

        if isinstance(keywords, str):
            keywords = [keywords]

        cleaned_keywords = [
            str(word).strip().lower()
            for word in keywords
            if str(word).strip()
        ]

        if not cleaned_keywords:
            return []

        results = []

        for row in rows:

            content_tokens = self._tokenize(row["content"])
            normalized_content = self._normalize_content(
                row["content"]
            )

            matched = False

            for keyword in cleaned_keywords:

                keyword_tokens = self._tokenize(keyword)

                if not keyword_tokens:
                    continue

                # Single-word matching uses exact tokens.
                if len(keyword_tokens) == 1:

                    if next(iter(keyword_tokens)) in content_tokens:
                        matched = True
                        break

                # Multiword matching requires the complete phrase.
                else:

                    normalized_keyword = self._normalize_content(
                        keyword
                    )

                    pattern = (
                        r"(?<!\w)"
                        + re.escape(normalized_keyword)
                        + r"(?!\w)"
                    )

                    if re.search(pattern, normalized_content):
                        matched = True
                        break

            if matched:
                results.append(row)

            if len(results) >= limit:
                break

        return results

    # =====================================================
    # DELETE MEMORY BY ID
    # =====================================================

    def delete_memory(self, memory_id):

        try:

            cursor = self.connection.execute(
                """
                DELETE FROM messages
                WHERE id = ?
                """,
                (memory_id,)
            )

            if not self._safe_commit():
                raise RuntimeError("Database remained locked.")

            return cursor.rowcount > 0

        except Exception:
            self.connection.rollback()
            raise

    # =====================================================
    # ARCHIVE MEMORY BY ID
    # =====================================================

    def archive_memory(self, memory_id):

        try:

            cursor = self.connection.execute(
                """
                UPDATE messages
                SET is_active = 0
                WHERE id = ?
                  AND is_active = 1
                  AND category IS NOT NULL
                  AND category != ''
                """,
                (memory_id,)
            )

            if not self._safe_commit():
                raise RuntimeError("Database remained locked.")

            return cursor.rowcount > 0

        except Exception:
            self.connection.rollback()
            raise

    # =====================================================
    # CLEAR CATEGORIZED MEMORIES
    # =====================================================

    def clear_memories(self):

        try:

            self.connection.execute(
                """
                DELETE FROM messages
                WHERE category IS NOT NULL
                  AND category != ''
                """
            )

            if not self._safe_commit():
                raise RuntimeError("Database remained locked.")

            return True

        except Exception:
            self.connection.rollback()
            raise

    # =====================================================
    # CLEAR EVERYTHING
    # =====================================================

    def clear_all(self):

        try:

            self.connection.execute(
                "DELETE FROM messages"
            )

            if not self._safe_commit():
                raise RuntimeError("Database remained locked.")

            return True

        except Exception:
            self.connection.rollback()
            raise

    # =====================================================
    # COUNT ACTIVE MEMORIES
    # =====================================================

    def count_memories(self, role="user"):

        query = """
            SELECT COUNT(*)
            FROM messages
            WHERE category IS NOT NULL
              AND category != ''
              AND is_active = 1
        """

        parameters = []

        if role is not None:
            query += " AND role = ?"
            parameters.append(role)

        row = self.connection.execute(
            query,
            parameters
        ).fetchone()

        return int(row[0])

    def get_memory_count(self):
        return self.count_memories()

    # =====================================================
    # CLOSE DATABASE
    # =====================================================

    def close(self):

        try:
            if self.connection:
                self.connection.close()

        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
