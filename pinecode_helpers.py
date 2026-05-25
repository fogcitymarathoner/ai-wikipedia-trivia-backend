import os
from pinecone import Pinecone, ServerlessSpec


def delete_index(pc: Pinecone,del_index_name: str) -> None:
    if pc.has_index(del_index_name):
        pc.delete_index(del_index_name)
        print(f"Deleted index: {del_index_name}")


def create_index(pc: Pinecone,create_index_name: str) -> None:
    if not pc.has_index(create_index_name):
        pc.create_index(
            name=create_index_name,
            dimension=int(os.getenv('VECTOR_SIZE')),
            metric="cosine",
            spec=ServerlessSpec(
                cloud="aws",
                region="us-east-1"  # your free-tier region
            )
        )
        print(f"Created index: {create_index_name}")
    else:
        print(f"Index already exists: {create_index_name}")
