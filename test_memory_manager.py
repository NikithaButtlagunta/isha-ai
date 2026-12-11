from chatbot.memory_manager import (
    should_remember,
    get_memory_category,
    get_memory_confidence,
)


tests = [
    "I now work as a Data Scientist.",
    "I might work as a Data Scientist someday.",
    "I am currently learning LangChain.",
    "I completed my Master's degree in Computer Science.",
    "I know Python and SQL.",
    "I am building an AI chatbot project.",
    "I want to become a Data Scientist.",
    "I like working with Python.",
    "What is my current job?",
    "Can you explain Python decorators?",
]


for message in tests:
    print("\nMessage:", message)
    print("Remember:", should_remember(message))
    print("Category:", get_memory_category(message))
    print("Confidence:", get_memory_confidence(message))