from rag import answer_with_rag


question = "Where is Python commonly used?"

answer = answer_with_rag(question)

print("\nQuestion:")
print(question)

print("\nAnswer:")
print(answer)