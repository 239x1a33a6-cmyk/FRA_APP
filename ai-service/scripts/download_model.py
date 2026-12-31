"""Download the embedding model during the build, so the server starts without waiting for it."""

from app.embeddings import count_tokens

if __name__ == "__main__":
    count_tokens("warm up")
    print("Embedding model is ready")
