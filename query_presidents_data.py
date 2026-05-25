# assumes data/presidents_clean_urls.json exists
# created by access_gdrive_by_service_account.py
import os

from dotenv import load_dotenv
from openai import OpenAI
from pinecone import Pinecone

load_dotenv()


pc = Pinecone(api_key=os.getenv('PINECONE_API_TOKEN'))
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
index_name = os.getenv('PINECONE_INDEX_DEV')
model = os.getenv('EMBEDDING_MODEL')
debug = os.getenv('DEBUG', 'false').lower() == 'true'
index = pc.Index(index_name)

def query_pinecone(question :str):
    query_embedding = client.embeddings.create(
        model=model,
        input=question
    ).data[0].embedding

    result = index.query(
        vector=query_embedding,
        top_k=3,
        include_values=False,
        include_metadata=True
    )

    # print(result)

    if result['matches']:

        if debug:
            print(f"Top matches for '{question}':")
            for match in result['matches']:
                    print(match)
                    print(
                        f"ID: {match.id}\n"
                        f"Score: {match.score}\n"
                        f"Page: {match.metadata.get('page')}\n"
                        f"Source: {match.metadata.get('source')}\n"
                        f"Text (truncated): {match.metadata.get('text')[:200]}..."
                    )
        return result
    else:
        print(f"No matches found for '{question}'")
        return None


def get_answer(question: str, temperature: float = 0.0):
    result = query_pinecone(question)
    matches = result["matches"]

    context = "\n\n".join(
        match["metadata"]["text"] for match in matches
    )

    prompt = f"""
    You are a helpful assistant. Use ONLY the context below to answer the question. 
    
    Context:
    {context}
    
    Question:
    {question}
    
    If the answer is not in the context, say "I don't know based on the provided context."
    """

    response = client.chat.completions.create(
        model=os.getenv('CHAT_MODEL'),
        temperature=temperature,
        messages=[
            {"role": "system", "content": "You answer questions using provided context only."},
            {"role": "user", "content": prompt}
        ]
    )

    return response.choices[0].message.content

# Warm up
client.chat.completions.create(
    model=os.getenv('CHAT_MODEL'),
    messages=[{"role": "user", "content": "warmup"}]
)
temperature=0.0
question = "abraham lincoln birthdate"
print(f"Top matches for '{question}':")
print(get_answer(question, temperature))
#
question = "abraham lincoln's age at death"
print(f"Top matches for '{question}':")
print(get_answer(question, temperature))
#
question = "abraham lincoln's birthplace"
print(f"Top matches for '{question}':")
print(get_answer(question, temperature))
#
question = "what jobs did abraham lincoln jobs he had in his lifetime"
print(f"Top matches for '{question}':")
print(get_answer(question, temperature))

