from embeddings import get_embeddings


embeddings = get_embeddings()

text = "Python classes are blueprints for creating objects."

vector = embeddings.embed_query(text)

print("Vector length:", len(vector))
print("First 10 values:", vector[:10])