# assumes data/presidents_clean_urls.json exists
# created by access_gdrive_by_service_account.py
import os
from typing import List
import hashlib
from datetime import datetime
from langchain_openai import OpenAIEmbeddings
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


def generate_chunk_id(chunk_text: str) -> str:
    return hashlib.md5(chunk_text.encode("utf-8")).hexdigest()


def process_chunk_metadata(chunk_text, title, url, namespace, customer_uid, scrape_version, chunk_position, links, page_numbers=None):
    if chunk_text is None:
        return None

    if not isinstance(chunk_text, str):
        try:
            chunk_text = str(chunk_text)
        except Exception:
            return None
    try:
        if len(chunk_text.split()) < 10:
            return None
    except Exception:
        return None
    try:
        chunk_id = generate_chunk_id(chunk_text)
        chunk_metadata = {
            'id': chunk_id,
            'text': chunk_text,
            'title': title or "Untitled",
            'url': url,
            'length': len(chunk_text),
            'chunk_position': chunk_position,
            'processed_timestamp': datetime.now().isoformat(),
            'customer_uid': customer_uid,
            'scrape_version': scrape_version,
            'links': links or []
        }
        if page_numbers:
            chunk_metadata['page_numbers'] = page_numbers
            chunk_metadata['Type'] = 'PDF'
        return chunk_metadata
    except Exception:
        traceback.print_exc()
        return None


def get_chunk_vector(chunk_text: str) -> List[float]:
    """
    Get vector embedding for a chunk of text.

    Args:
        chunk_text (str): The text to get vector embedding for

    Returns:
        List[float]: Vector embedding of the text, padded to 3072 dimensions
    """
    model = os.getenv('EMBEDDING_MODEL')
    open_ai_api_key = os.getenv('OPENAI_API_KEY')
    embedding_model = OpenAIEmbeddings(model=model, api_key=open_ai_api_key)

    vector = embedding_model.embed_query(chunk_text)
    return vector[:3072] + [0.0] * max(0, 3072 - len(vector))

client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

def embed(text):
    return client.embeddings.create(
        model=os.getenv('EMBEDDING_MODEL'),
        input=text
    ).data[0].embedding