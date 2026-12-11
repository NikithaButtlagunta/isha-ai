from chatbot.memory import Memory

memory = Memory()

try:
    print("\n--- CURRENT SKILLS ---")
    for row in memory.get_memories_by_category("skills"):
        print(row["content"])

    print("\n--- HISTORICAL SKILLS ---")
    for row in memory.get_historical_memories("skills"):
        print(row["content"])

finally:
    memory.close()