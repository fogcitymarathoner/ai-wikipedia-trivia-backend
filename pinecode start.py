import os
from pinecone import Pinecone, ServerlessSpec
from openai import OpenAI

"""
chunk_size = 1000
chunk_overlap = 50
"""
from langchain_text_splitters import RecursiveCharacterTextSplitter
from dotenv import load_dotenv
load_dotenv()

index_name = os.getenv('conversation|pinecone_index_dev')


pc = Pinecone(api_key=os.getenv('conversation|pinecone_api_token'))
client = OpenAI(api_key=os.getenv('conversation|openai_api_key'))
text = "hello world"

embedding = client.embeddings.create(
    # model="text-embedding-3-small",
    model="text-embedding-3-large",
    input=text
).data[0].embedding
#  print(len(embedding))  # 3072
#  exit(1)
EMBEDDING_VECTOR_DIMENSIONS = 3072

if pc.has_index(index_name):
    pc.delete_index(index_name)
if not pc.has_index(index_name):
    pc.create_index(
        name=index_name,
        # dimension=1536,
        dimension=EMBEDDING_VECTOR_DIMENSIONS,
        metric="cosine",
        spec=ServerlessSpec(
            cloud="aws",
            region="us-east-1"  # your free-tier region
        )
    )

print(pc.list_indexes())
index = pc.Index(index_name)

index.upsert(
    vectors=[
        {
            "id": "id1",
            "values": embedding,
            "metadata": {
                "text": text,
                "source": "document_name.pdf",  # optional extras
                "page": 1  # optional extras
            }
        }
    ]
)

query_embedding = client.embeddings.create(
    model="text-embedding-3-large",
    input=text
).data[0].embedding

result = index.query(
    vector=query_embedding,
    top_k=3,
    include_values=False,
    include_metadata=True
)

# print(result)
for match in result.matches:
    print(f"ID: {match.id}")
    print(f"Score: {match.score}")
    print(f"Text: {match.metadata['text']}")

# pc.delete_index(index_name)
