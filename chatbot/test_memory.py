from memory import Memory


memory = Memory()


# =========================================================
# SAVE TEST DATA
# =========================================================

memory.save_message(
    "user",
    "My name is Nikki."
)

memory.save_message(
    "ai",
    "Nice to meet you, Nikki!"
)

memory.save_message(
    "user",
    "I am learning Python and Ollama."
)

memory.save_message(
    "ai",
    "Python and Ollama are useful for building AI applications."
)


# =========================================================
# SEARCH MEMORY
# =========================================================

print("\nSearching for: Python")

results = memory.search_memory(
    "Python"
)

for role, content in results:

    print(
        f"{role}: {content}"
    )


print("\nSearching for: Nikki")

results = memory.search_memory(
    "Nikki"
)

for role, content in results:

    print(
        f"{role}: {content}"
    )