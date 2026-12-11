from memory import Memory


memory = Memory()


# =========================================================
# SAVE TEST CONVERSATION
# =========================================================

memory.save_message(
    "user",
    "I really enjoy programming in Python."
)

memory.save_message(
    "ai",
    "That's great! Python is widely used in AI and data science."
)

memory.save_message(
    "user",
    "My favorite project is the AI chatbot I built using Ollama."
)

memory.save_message(
    "ai",
    "Your Ollama chatbot is a great project for learning AI agents."
)


# =========================================================
# SEMANTIC SEARCH
# =========================================================

print("\nSearching memory...")
print(
    "Question: What programming language do I like?\n"
)

results = memory.search_memory(
    "What programming language do I like?"
)

for role, content in results:

    print(
        f"{role}: {content}"
    )


print("\n")
print(
    "Question: What AI project did I build?\n"
)

results = memory.search_memory(
    "What AI project did I build?"
)

for role, content in results:

    print(
        f"{role}: {content}"
    )


memory.close()