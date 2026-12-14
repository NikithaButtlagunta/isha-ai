
import re


class MemoryManager:
    """Detect, classify, and categorize long-term memory statements."""

    CATEGORIES = {
        "identity",
        "work",
        "education",
        "skills",
        "projects",
        "goals",
        "preferences",
        "learning",
    }

    UNCERTAIN_PATTERNS = [
        r"\bi might\b",
        r"\bmaybe i\b",
        r"\bperhaps i\b",
        r"\bi may\b",
        r"\bi could\b",
        r"\bsomeday\b",
        r"\bin the future\b",
        r"\bone day\b",
        r"\bpossibly\b",
        r"\bif i\b",
        r"\bi'm thinking about\b",
        r"\bi am thinking about\b",
        r"\bi am considering\b",
        r"\bi'm considering\b",
    ]

    CORRECTION_PATTERNS = [
        r"\bi no longer\b",
        r"\bi don't use\b",
        r"\bi do not use\b",
        r"\bi stopped using\b",
        r"\bi no longer know\b",
        r"\bi don't know\b",
        r"\bi do not know\b",
        r"\bi am no longer\b",
        r"\bi'm no longer\b",
        r"\bi meant\b",
        r"\bthat is incorrect\b",
        r"\bthat was incorrect\b",
        r"\binstead of\b",
        r"\brather than\b",
        r"\bnot anymore\b",
        r"^\s*actually\b",
        r"^\s*correction\b",
        r"^\s*to clarify\b",
        r"^\s*update\b",
        r"\bswitched from\b",
        r"\bswitched to\b",
        r"\bchanged from\b",
        r"\bchanged to\b",
        r"\bmoved from\b",
        r"\btransitioned from\b",
        r"\breplaced\b",
        r"\bswitching from\b",
        r"\btransitioning from\b",
    ]

    HISTORICAL_PATTERNS = [
        r"\bpreviously\b",
        r"\bformerly\b",
        r"\bused to\b",
        r"\bin the past\b",
        r"\bprevious job\b",
        r"\bformer job\b",
        r"\bprevious role\b",
        r"\bformer role\b",
        r"\bworked before\b",
        r"\bpreviously worked\b",
        r"\bused to work\b",
        r"\bpreviously used\b",
        r"\bused to use\b",
        r"\bpreviously knew\b",
        r"\bused to know\b",
        r"\bno longer work\b",
        r"\bno longer working\b",
        r"\bstopped working\b",
        r"\bleft my job\b",
        r"\bquit my job\b",
    ]

    FORGET_PATTERNS = [
        r"^\s*(?:please\s+)?forget\b",
        r"^\s*(?:please\s+)?remove\b.*\bmemory\b",
        r"^\s*(?:please\s+)?delete\b.*\bmemory\b",
        r"^\s*(?:please\s+)?clear\s+my\s+memory\b",
        r"^\s*(?:please\s+)?stop\s+remembering\b",
        r"^\s*i don't want you to remember\b",
        r"^\s*i do not want you to remember\b",
        r"^\s*don't remember\b",
        r"^\s*do not remember\b",
    ]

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
        "change", "switched", "switching", "transitioned",
        "transitioning", "instead", "replaced", "correction",
        "update", "new", "forget", "remember", "remove",
        "delete", "memory", "please", "stop", "remembering",
    }

    # -------------------------------------------------
    # NORMALIZATION
    # -------------------------------------------------

    @staticmethod
    def normalize(message):
        return re.sub(
            r"\s+",
            " ",
            str(message or "").strip().lower(),
        )

    @staticmethod
    def remove_correction_prefix(message):
        return re.sub(
            r"^\s*(?:actually,?\s*|correction:?\s*|"
            r"to clarify,?\s*|update:?\s*)",
            "",
            str(message or "").strip(),
            flags=re.IGNORECASE,
        )

    # -------------------------------------------------
    # SKILL TRANSITIONS
    # -------------------------------------------------

    def extract_skill_transition(self, message):
        """
        Extract an explicit transition between two skills.

        Examples:
        - I switched from Java to Python.
        - I changed from Java to Python.
        - I replaced Java with Python.
        - I use Python instead of Java.
        - I transitioned from Java to Python.

        Returns:
            {
                "old_skill": "java",
                "new_skill": "python"
            }

        Returns None if no supported transition is found.
        """

        text = self.normalize(message)

        skill = r"([a-z][a-z0-9+#.]*)"

        patterns = [
            (
                rf"\b(?:switched|switching|changed|moving|moved|"
                rf"transitioned|transitioning)\s+from\s+{skill}"
                rf"\s+to\s+{skill}\b"
            ),
            (
                rf"\breplaced\s+{skill}\s+with\s+{skill}\b"
            ),
            (
                rf"\b(?:use|using)\s+{skill}"
                rf"\s+instead\s+of\s+{skill}\b"
            ),
            (
                rf"\b(?:switched|changed|moved)\s+to\s+{skill}"
                rf"\s+from\s+{skill}\b"
            ),
        ]

        for index, pattern in enumerate(patterns):
            match = re.search(pattern, text)

            if not match:
                continue

            first, second = match.groups()

            if index in (2, 3):
                new_skill = first
                old_skill = second
            else:
                old_skill = first
                new_skill = second

            old_skill = old_skill.rstrip(".")
            new_skill = new_skill.rstrip(".")

            if old_skill and new_skill and old_skill != new_skill:
                return {
                    "old_skill": old_skill,
                    "new_skill": new_skill,
                }

        return None

    # -------------------------------------------------
    # STATEMENT SPLITTING
    # -------------------------------------------------

    def split_statements(self, message):
        if not message:
            return []

        statements = re.split(
            r"(?<=[.!?])\s+",
            str(message).strip(),
        )

        return [
            item.strip().rstrip(".!")
            for item in statements
            if item.strip().rstrip(".!")
        ]

    # -------------------------------------------------
    # INTENT DETECTION
    # -------------------------------------------------

    def is_forgetting_request(self, message):
        text = self.normalize(message)

        return bool(text) and any(
            re.search(pattern, text)
            for pattern in self.FORGET_PATTERNS
        )

    def is_uncertain_statement(self, message):
        text = self.normalize(message)

        return any(
            re.search(pattern, text)
            for pattern in self.UNCERTAIN_PATTERNS
        )

    def is_correction(self, message):
        text = self.normalize(message)

        if self.extract_skill_transition(text):
            return True

        return any(
            re.search(pattern, text)
            for pattern in self.CORRECTION_PATTERNS
        )

    def is_historical_statement(self, message):
        text = self.normalize(message)

        return any(
            re.search(pattern, text)
            for pattern in self.HISTORICAL_PATTERNS
        )

    # -------------------------------------------------
    # CATEGORY DETECTION
    # -------------------------------------------------

    def get_memory_category(self, message):
        if not message:
            return "general"

        # Explicit skill transitions always belong to skills.
        if self.extract_skill_transition(message):
            return "skills"

        text = self.remove_correction_prefix(message).lower()

        if re.search(
            r"\b(my name is|i am called|i'm called)\b",
            text,
        ):
            return "identity"

        if re.search(
            r"\b(i prefer|i like|i love|i dislike|i enjoy|"
            r"my favorite|my favourite|my preference is)\b",
            text,
        ):
            return "preferences"


        if re.search(
            r"\b(i work as|i now work as|i currently work as|"
            r"i am working as|i'm working as|i work at|"
            r"i now work at|i currently work at|i work for|"
            r"i no longer work at|i no longer work for|"
            r"i no longer working at|i no longer working for|"
            r"i stopped working at|i stopped working for|"
            r"i left my job at|i left my job with|"
            r"i quit my job at|i quit my job with|"
            r"i previously worked|i used to work|i formerly worked|"
            r"my current job is|my current role is|my job is|"
            r"my role is|my profession is|i am no longer working as|"
            r"i'm no longer working as)\b",
            text,
        ):
            return "work"

        if re.search(
            r"\bi(?:'m| am) (?:a|an)\b.*"
            r"\b(developer|engineer|analyst|scientist|manager)\b",
            text,
        ):
            return "work"

        if re.search(
            r"\b(i am learning|i'm learning|i am currently learning|"
            r"i'm currently learning|i am studying|i'm studying|"
            r"i am currently studying|i'm currently studying)\b",
            text,
        ):
            return "learning"

        if re.search(
            r"\b(i am pursuing|i'm pursuing|i study|i studied|"
            r"i completed my|i graduated|i have a degree|"
            r"my degree is|my education is|i earned a degree|"
            r"i am a student|i'm a student|university|college|"
            r"bachelor|master|phd|doctorate)\b",
            text,
        ):
            return "education"

        if re.search(
            r"\b(i know|i can program|i can code|"
            r"i have experience with|i am experienced in|"
            r"i'm experienced in|i am skilled in|i'm skilled in|"
            r"my skills include|my skills are|i can work with|"
            r"i use|i am proficient in|i'm proficient in|"
            r"i previously used|i used to use|i previously knew|"
            r"i used to know|i no longer use|i don't use|"
            r"i do not use|i stopped using|i no longer know|"
            r"i don't know|i do not know)\b",
            text,
        ):
            return "skills"

        if re.search(
            r"\b(i am working on a project|i'm working on a project|"
            r"my project is|my project involves|i built|i created|"
            r"i developed|i am developing|i'm developing|"
            r"i am building|i'm building)\b",
            text,
        ):
            return "projects"

        if re.search(
            r"\b(i want to become|i want to work as|"
            r"i want to work in|my goal is|my goal|"
            r"my career goal is|i plan to|"
            r"i am interested in|i'm interested in)\b",
            text,
        ):
            return "goals"

        return "general"

    # -------------------------------------------------
    # CONFIDENCE
    # -------------------------------------------------

    def get_memory_confidence(self, message):
        if not message:
            return "none"

        text = self.normalize(message)

        question_patterns = [
            r"^(what|which|who|whom|whose|when|where|why|how)\b",
            r"^(do|does|did|is|are|am|was|were|will|would|"
            r"could|can|should|have|has|had)\b",
        ]

        if "?" in text or any(
            re.search(pattern, text)
            for pattern in question_patterns
        ):
            return "none"

        if self.is_forgetting_request(text):
            return "none"

        if self.is_uncertain_statement(text):
            return "low"

        if self.get_memory_category(text) == "general":
            return "none"

        return "high"

    # -------------------------------------------------
    # FORGET KEYWORDS
    # -------------------------------------------------

    def extract_forget_keywords(self, message):
        text = self.normalize(message)

        prefixes = [
            r"^please\s+",
            r"^forget\s+(?:that\s+)?",
            r"^remove\s+(?:from\s+memory\s+)?",
            r"^delete\s+(?:from\s+memory\s+)?",
            r"^stop\s+remembering\s+",
            r"^i don't want you to remember\s+",
            r"^i do not want you to remember\s+",
            r"^don't remember\s+",
            r"^do not remember\s+",
        ]

        for pattern in prefixes:
            text = re.sub(pattern, "", text, count=1)

        text = re.sub(
            r"^(?:that|my|about)\s+",
            "",
            text,
        )

        tokens = re.findall(
            r"[a-zA-Z0-9+#.]+",
            text,
        )

        keywords = []

        for token in tokens:
            cleaned = token.strip(".").lower()

            if (
                cleaned
                and cleaned not in self.STOP_WORDS
                and cleaned not in keywords
            ):
                keywords.append(cleaned)

        return keywords

    # -------------------------------------------------
    # CLASSIFICATION
    # -------------------------------------------------

    def classify_statement(self, message):
        text = str(message or "").strip()

        result = {
            "action": "skip",
            "category": "",
            "confidence": "none",
            "content": text,
            "keywords": [],
            "reason": "",
        }

        if not text:
            result["reason"] = "empty_message"
            return result

        # Forgetting requests take priority.
        if self.is_forgetting_request(text):
            result.update({
                "action": "forget",
                "keywords": self.extract_forget_keywords(text),
                "reason": "forgetting_request",
            })
            return result

        # Explicit skill transitions are handled separately.
        transition = self.extract_skill_transition(text)

        if transition:
            result.update({
                "action": "correction",
                "category": "skills",
                "confidence": "high",
                "reason": "skill_transition",
                "transition": transition,
            })
            return result

        # Uncertain statements must not become confirmed memories.
        if self.is_uncertain_statement(text):
            result.update({
                "confidence": "low",
                "reason": "uncertain_statement",
            })
            return result

        confidence = self.get_memory_confidence(text)

        if confidence != "high":
            result["reason"] = "not_a_confirmed_statement"
            return result

        category = self.get_memory_category(text)

        if category == "general":
            result["reason"] = "category_not_recognized"
            return result

        result["category"] = category
        result["confidence"] = confidence

        if self.is_correction(text):
            result["action"] = "correction"
            result["reason"] = "correction_detected"
            return result

        if self.is_historical_statement(text):
            result["action"] = "historical"
            result["reason"] = "historical_fact"
            return result

        result["action"] = "save"
        result["reason"] = "confirmed_fact"

        return result

    # -------------------------------------------------
    # SHOULD REMEMBER
    # -------------------------------------------------

    def should_remember(self, message):
        return any(
            self.classify_statement(statement)["action"] == "save"
            for statement in self.split_statements(message)
        )


# =====================================================
# GLOBAL INSTANCE AND PUBLIC FUNCTIONS
# =====================================================

_memory_manager = MemoryManager()


def should_remember(message: str) -> bool:
    return _memory_manager.should_remember(message)


def get_memory_category(message: str) -> str:
    return _memory_manager.get_memory_category(message)


def get_memory_confidence(message: str) -> str:
    return _memory_manager.get_memory_confidence(message)


def split_statements(message: str) -> list:
    return _memory_manager.split_statements(message)


def is_forgetting_request(message: str) -> bool:
    return _memory_manager.is_forgetting_request(message)


def is_correction(message: str) -> bool:
    return _memory_manager.is_correction(message)


def is_historical_statement(message: str) -> bool:
    return _memory_manager.is_historical_statement(message)


def extract_forget_keywords(message: str) -> list:
    return _memory_manager.extract_forget_keywords(message)


def classify_statement(message: str) -> dict:
    return _memory_manager.classify_statement(message)


def extract_skill_transition(message: str):
    return _memory_manager.extract_skill_transition(message)
