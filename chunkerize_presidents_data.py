# assumes data/presidents_clean_urls.json exists
# created by access_gdrive_by_service_account.py

import os

from dotenv import load_dotenv

from langchain_text_splitters import RecursiveCharacterTextSplitter
from openai import OpenAI
from pinecone import Pinecone

from chunk_helpers import generate_chunk_id, process_chunk_metadata, get_chunk_vector, embed
from pinecode_helpers import create_index, delete_index
from presidential_title_helpers import get_president_titles
from wiki_helpers import get_wiki_page

load_dotenv()


pc = Pinecone(api_key=os.getenv('PINECONE_API_TOKEN'))
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
index_name = os.getenv('PINECONE_INDEX_DEV')

embedding_vector_dimensions = os.getenv('VECTOR_SIZE')

if False:
    delete_index(pc, index_name)
    create_index(pc, index_name)
index = pc.Index(index_name)

president_content_titles_clean = get_president_titles()

def ingest_presidential_content() -> None:
    for president_content_title in president_content_titles_clean:
        print(president_content_title)

        page = get_wiki_page(president_content_title)

        print("Title:", page.title)
        print("Summary:", page.summary[:500])
        print("Full text:", page.text[:500])
        wikitext = page.text

        text_splitter = RecursiveCharacterTextSplitter(chunk_size=int(os.getenv('CHUNK_SIZE')),
                                                       chunk_overlap=int(os.getenv('CHUNK_OVERLAP')))

        print(f"DEBUG: Splitting text of length {len(wikitext)}")
        chunks = text_splitter.split_text(wikitext)
        print(f"DEBUG: Split text into {len(chunks)} chunks")


        # Initialize OpenAI embeddings

        for idx, chunk_text in enumerate(chunks):
            page_url = president_content_titles_clean[0]
            pinecone_namespace = "pinecode"
            customer_uid = "customer_uid"
            scrape_version = "scrape_version"
            idx = idx + 1
            links = []
            # FIXME: Where is chunk_metadata used.
            chunk_metadata = process_chunk_metadata(
                chunk_text,
                'Title',
                page_url,
                pinecone_namespace,
                customer_uid,
                scrape_version,
                idx,
                links,
                page_numbers=None
            )
            vector = embed(chunk_text)
            print(len(vector), idx)
            index.upsert(
                vectors=[
                    {
                        "id": generate_chunk_id(chunk_text),
                        "values": vector,
                        "metadata": {
                            "text": chunk_text,
                            "source": "document_name.pdf",  # optional extras
                            "page": 1  # optional extras
                        }
                    }
                ]
            )

ingest_presidential_content()
print("Done!")
