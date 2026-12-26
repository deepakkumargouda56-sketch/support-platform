from google import genai
from google.genai import types

from app.database import settings

client = genai.Client(api_key=settings.gemini_api_key)


def embed(texts: list[str], task_type: str) -> list[list[float]]:
    vectors = []
    for i in range(0, len(texts), 100):  # send in batches
        result = client.models.embed_content(
            model="gemini-embedding-001",
            contents=texts[i:i + 100],
            config=types.EmbedContentConfig(task_type=task_type, output_dimensionality=768),
        )
        vectors += [e.values for e in result.embeddings]
    return vectors


FALLBACK = "I don't know that. Let me connect you to a person."


MODELS = ["gemini-4-hydrogen", "gemini-3.8-flash"]


def generate_answer(question: str, context: list[str]) -> str:
    rules = (
        "You are a customer support assistant. Answer only from the context. "
        f"If the context does not contain the answer, reply exactly: {FALLBACK}"
    )
    joined = "\n---\n".join(context)

    last_error = None
    for model in MODELS:
        try:
            response = client.models.generate_content(
                model=model,
                contents=f"Context:\n{joined}\n\nQuestion: {question}",
                config=types.GenerateContentConfig(system_instruction=rules),
            )
            return response.text or FALLBACK
        except Exception as error:
            print(f"{model} failed:", error)
            last_error = error

    raise last_error