
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage,
)


class ConversationHistory:
    """
    Manages conversation history for an individual session.

    System messages are preserved separately.
    Conversation history is limited while keeping
    complete user-assistant exchanges whenever possible.
    """

    def __init__(self, max_messages=10):

        if not isinstance(max_messages, int) or isinstance(max_messages, bool):
            raise TypeError("max_messages must be an integer.")

        if max_messages < 2:
            raise ValueError("max_messages must be at least 2.")

        self.messages = []

        # Keep the limit even so complete exchanges fit.
        self.max_messages = (
            max_messages
            if max_messages % 2 == 0
            else max_messages - 1
        )

    # -------------------------------------------------
    # ADD SYSTEM MESSAGE
    # -------------------------------------------------

    def add_system_message(self, message):

        self.messages.append(
            SystemMessage(content=message)
        )

        self._limit_history()

    # -------------------------------------------------
    # ADD USER MESSAGE
    # -------------------------------------------------

    def add_user_message(self, message):

        self.messages.append(
            HumanMessage(content=message)
        )

        self._limit_history()

    # -------------------------------------------------
    # ADD AI RESPONSE
    # -------------------------------------------------

    def add_ai_message(self, message):

        self.messages.append(
            AIMessage(content=message)
        )

        self._limit_history()

    # -------------------------------------------------
    # LIMIT CONVERSATION HISTORY
    # -------------------------------------------------

    def _limit_history(self):

        # Preserve system messages independently.
        system_messages = [
            message
            for message in self.messages
            if isinstance(message, SystemMessage)
        ]

        # Keep conversation messages separately.
        conversation_messages = [
            message
            for message in self.messages
            if not isinstance(message, SystemMessage)
        ]

        # Retain only the most recent messages.
        conversation_messages = conversation_messages[
            -self.max_messages:
        ]

        # Avoid starting the retained history with
        # an AI response without its preceding question.
        while (
            conversation_messages
            and isinstance(conversation_messages[0], AIMessage)
        ):
            conversation_messages.pop(0)

        self.messages = (
            system_messages + conversation_messages
        )

    # -------------------------------------------------
    # GET CONVERSATION HISTORY
    # -------------------------------------------------

    def get_messages(self):

        # Return a copy of the list so callers cannot
        # accidentally modify the internal message list.
        return list(self.messages)
