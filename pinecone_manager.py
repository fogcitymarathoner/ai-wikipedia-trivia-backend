import re
import os
import datetime
import concurrent.futures
import json
import time
from mopo.constants import *

from pinecone import Pinecone
from dotenv import load_dotenv
load_dotenv()

import sys


EMBEDDING_VECTOR_DIMENSIONS = 3072


class PineconeManager:
    def __init__(self, namespace: str, dev: bool = False):
        load_dotenv()
        self.api_key = os.getenv('conversation|pinecone_api_token')
        self.index_name = os.getenv('conversation|pinecone_index')
        self.index_name_dev = os.getenv('conversation|pinecone_index_dev')
        self.environment = os.getenv('conversation|pinecone_env')
        self.namespace = namespace
        self.init_pinecone(dev)

    def init_pinecone(self, dev):
        """Initializes the Pinecone vector database."""
        self.pinecone_client = Pinecone(api_key=self.api_key)

        # Debug: Check available indexes
        available_indexes = self.pinecone_client.list_indexes().names()
        print(f"Available Pinecone Indexes: {available_indexes}")

        # Check if it's a dev index or not
        selected_index = self.index_name_dev if dev else self.index_name

        if selected_index in available_indexes:
            print(f"Using existing Pinecone index: {selected_index}")
            self.index = self.pinecone_client.Index(selected_index)
        else:
            print(f"Creating a new index: {selected_index}")
            self.pinecone_client.create_index(
                name=selected_index,
                dimension=EMBEDDING_VECTOR_DIMENSIONS,
                metric='cosine',
                spec={'pod': {'environment': self.environment, 'pod_type': 'p2.x1'}}
            )
            self.index = self.pinecone_client.Index(selected_index)

        # Debug: Confirm self.index is set
        if hasattr(self, 'index'):
            print("✅ Pinecone index successfully initialized.")
        else:
            print("❌ ERROR: Pinecone index was not initialized.")

    def does_namespace_exist(self):
        index_stats = self.index.describe_index_stats()
        namespaces = list(index_stats['namespaces'].keys())
        print("ALL NAMESPACES: ", namespaces)
        return self.namespace in namespaces

    @staticmethod
    def remove_diacritics(input_str: str) -> str:
        return re.sub(r'[^\x00-\x7f]', r'', input_str)

    def save_to_pinecone(self, embedding, metadata):
        vector_id = self.remove_diacritics(f"{metadata['url']}_chunk_{metadata['id']}")
        self.index.upsert(vectors=[{'id': vector_id, 'values': embedding, 'metadata': metadata}],
                          namespace=self.namespace)

    def make_vector_id(self, url: str, chunk_id: str) -> str:
        return self.remove_diacritics(f"{url}_chunk_{chunk_id}")

    def save_batch(self, items):
        """
        items = [(vector_id, vector_values, metadata), …]
        Keeps the exact same ID format as save_to_pinecone().
        Returns whatever Pinecone's Index.upsert returns (usually a dict of IDs).
        """
        if not items:
            return None

        # Pinecone v3: each tuple is (id, values, metadata)
        return self.index.upsert(
            vectors=[{"id": vid, "values": vec, "metadata": meta} for vid, vec, meta in items],
            namespace=self.namespace
        )

    def check_chunk_exists(self, vector_id):
        """
        Checks if a chunk with a given vector ID already exists in the Pinecone index.
        """
        response = self.index.query(id=vector_id, top_k=1, namespace=self.namespace)
        return len(response['matches']) > 0

    def check_hours_ago_url_scraped(self, seed_url, hours=3):
        """
        Checks if a URL was scraped within the specified number of hours.
        """
        response = self.index.query(
            vector=[0.0] * EMBEDDING_VECTOR_DIMENSIONS,
            filter={"url": {"$eq": seed_url}},
            top_k=1,
            namespace=self.namespace,
            include_metadata=True
        )

        for match in response['matches']:
            if 'url' in match['metadata'] and seed_url in match['metadata']['url']:
                timeDelta = (datetime.datetime.now() - datetime.datetime.strptime(
                    match['metadata']['processed_timestamp'], '%Y-%m-%dT%H:%M:%S.%f')).total_seconds()
                if timeDelta < 3600 * hours:
                    return True

        return False

    def delete_chunks_by_url_in_namespace(self, url):
        """
        Deletes all chunks that have the specified URL in the metadata within a given namespace.
        """
        has_more = True
        page = 1
        size = 10  # Adjust based on what your system can handle per query
        deleted_count = 0

        while has_more:
            # Use a search query to find vectors by URL in metadata, adjust query as per your system's capabilities
            response = self.index.query(
                vector=[0.0] * EMBEDDING_VECTOR_DIMENSIONS,  # Assuming a placeholder vector, adjust as necessary
                filter={"url": {"$eq": url}},
                top_k=size,
                namespace=self.namespace,
                include_metadata=True,
                page=page
            )

            vector_ids_to_delete = [match['id'] for match in response['matches'] if
                                    'url' in match['metadata'] and match['metadata']['url'] == url]

            # Delete filtered vectors
            if vector_ids_to_delete:
                self.index.delete(ids=vector_ids_to_delete, namespace=self.namespace)
                deleted_count += len(vector_ids_to_delete)
                page += 1  # Prepare for next page, if any
            else:
                has_more = False  # No more vectors to process

            # Check if we received fewer vectors than requested, indicating we've reached the end
            if len(vector_ids_to_delete) < size:
                has_more = False

        return deleted_count == 0

    def delete_chunks_by_scrape_version_in_namespace(self, scrape_version):
        """
        Deletes all chunks that have a scrape version in the metadata less than the specified scrape version within a given namespace.
        """
        has_more = True
        page = 1
        size = 50  # Adjust based on what your system can handle per query
        deleted_count = 0

        while has_more:
            # Use a search query to find vectors by URL in metadata, adjust query as per your system's capabilities
            response = self.index.query(
                vector=[0.0] * EMBEDDING_VECTOR_DIMENSIONS,  # Assuming a placeholder vector, adjust as necessary
                filter={"scrape_version": {"$eq": scrape_version}},
                top_k=size,
                namespace=self.namespace,
                include_metadata=True,
                page=page
            )

            vector_ids_to_delete = [
                match['id'] for match in response['matches']
                # if 'scrape_version' in match['metadata'] and match['metadata']['scrape_version'] < scrape_version or 'scrape_version' not in match['metadata']
            ]
            print(f"Vector IDs to delete: {vector_ids_to_delete}")

            # Delete filtered vectors
            if vector_ids_to_delete:
                self.index.delete(ids=vector_ids_to_delete, namespace=self.namespace)
                deleted_count += len(vector_ids_to_delete)
                page += 1  # Prepare for next page, if any
            else:
                has_more = False  # No more vectors to process

            # Check if we received fewer vectors than requested, indicating we've reached the end
            if len(vector_ids_to_delete) < size:
                has_more = False

        return deleted_count

    def delete_chunk(self, vector_id):
        """
        Deletes a specific chunk based on its vector ID.
        """
        self.index.delete(ids=[vector_id], namespace=self.namespace)

    def get_index_info(self):
        """
        Retrieves information about the current state of the index.
        """
        return self.pinecone_client.describe_index(self.index_name)

    def update_chunk_metadata(self, vector_id, new_metadata=None):
        try:
            fetch_results = self.index.fetch(ids=[vector_id], namespace=self.namespace)
            if fetch_results:
                # Get the existing metadata
                existing_metadata = fetch_results["vectors"][vector_id]['metadata']

                # Merge the existing metadata with the new metadata
                updated_metadata = {**existing_metadata, **new_metadata}

                # Upsert the vector with the updated metadata
                self.index.update(
                    id=vector_id,
                    values=fetch_results["vectors"][vector_id]['values'],
                    set_metadata=updated_metadata,
                    namespace=self.namespace
                )
                print(f"Successfully updated metadata for vector_id: {vector_id}")

            else:
                print(f"No vector found with vector_id: {vector_id}")

        except Exception as e:
            print(f"Error while updating metadata: {str(e)}")

    def get_chunk_ids(self, filter=None):
        """
        Retrieves all chunk IDs for a specific URL.
        """
        chunk_ids = []
        has_more = True
        page = 1
        size = 400  # Adjust based on system capabilities
        if filter:
            while has_more:
                response = self.index.query(
                    vector=[0.0] * EMBEDDING_VECTOR_DIMENSIONS,
                    filter=filter,
                    top_k=size,
                    namespace=self.namespace,
                    include_metadata=True,
                    page=page
                )

                for match in response['matches']:
                    if 'url' in match['metadata'] and match['metadata']['url'] == url:
                        chunk_ids.append(match['id'])

                # Check if the last page of results was smaller than the maximum size, indicating the end
                if len(response['matches']) < size:
                    has_more = False
                else:
                    page += 1
        else:
            while has_more:
                response = self.index.query(
                    vector=[0.0] * EMBEDDING_VECTOR_DIMENSIONS,
                    top_k=size,
                    namespace=self.namespace,
                    include_metadata=True,
                    page=page
                )

                for match in response['matches']:
                    chunk_ids.append(match['id'])

                # Check if the last page of results was smaller than the maximum size, indicating the end
                if len(response['matches']) < size:
                    has_more = False
                else:
                    page += 1

        return chunk_ids

    def update_metadata_for_multiple_chunks(self, vector_ids, new_metadata):
        """
        Parallelizes the process of updating the metadata for a list of vector IDs.

        Parameters:
        - vector_ids: A list of vector IDs whose metadata needs to be updated.
        - new_metadata: A dictionary representing the new metadata to apply to each vector.
        """
        with concurrent.futures.ThreadPoolExecutor() as executor:
            # Prepare a list of futures by submitting update operations for each vector ID
            futures = [executor.submit(self.update_chunk_metadata, vector_id, new_metadata) for vector_id in vector_ids]

            # Collect the results to ensure all operations have completed
            results = [future.result() for future in concurrent.futures.as_completed(futures)]

        return results

    def duplicate_namespace(self, new_namespace_name):
        """
        Duplicates the current namespace's data into a new namespace with the specified name.
        Args:
        - new_namespace_name: The name for the new namespace where the data will be copied.
        """
        # First, check if the new namespace already exists
        index_stats = self.index.describe_index_stats()
        if new_namespace_name in index_stats['namespaces']:
            print(f"Namespace '{new_namespace_name}' already exists. Please choose a different name.")
            return

        # print(f"Successfully duplicated namespace '{self.namespace}' into '{new_namespace_name}'.")
        start_time = time.time()
        print(f"Starting duplication process at {time.ctime(start_time)}")

        # Check if the new namespace already exists
        index_stats = self.index.describe_index_stats()
        if new_namespace_name in index_stats['namespaces']:
            print(f"Namespace '{new_namespace_name}' already exists. Please choose a different name.")
            return

        chunk_ids = self.get_chunk_ids()
        print(f"Total chunks to process: {len(chunk_ids)}")

        # Use a single ThreadPoolExecutor for both fetching and upserting
        with concurrent.futures.ThreadPoolExecutor(max_workers=50) as executor:
            # Prepare future tasks for fetching vector details
            future_to_vector_id = {executor.submit(self.index.fetch, vector_id, self.namespace): vector_id for vector_id
                                   in chunk_ids}

            successes, failures = 0, 0
            # Process completed fetch tasks and immediately submit upsert tasks
            for future in concurrent.futures.as_completed(future_to_vector_id):
                vector_id = future_to_vector_id[future]
                try:
                    vector_data = future.result()
                    executor.submit(self.index.upsert, vector_data, new_namespace_name)
                    # self.index.upsert(vectors=[{'id': vector_id, 'values': embedding, 'metadata': metadata}], namespace=self.namespace)
                    successes += 1
                except Exception as exc:
                    print(f'Error processing vector ID {vector_id}: {exc}')
                    failures += 1

                # Print progress
                if (successes + failures) % 100 == 0:
                    print(f"Processed {successes + failures} chunks...")

        print(f"Finished duplication process at {time.ctime()}. Successes: {successes}, Failures: {failures}")
        print(f"Elapsed time: {time.time() - start_time} seconds")

    def get_unique_url_titles(self,
                              json_filepath='/home/oem/Hadi/Work/Natex/storeConverseFiles/JSON_Firebase/url_titles.json'):
        """
        Retrieves and saves a dictionary of all unique URLs along with their titles from the specified namespace,
        handling errors gracefully and using multithreading to improve performance.

        Args:
            json_filepath (str): Path to the JSON file where URL-title pairs will be stored and updated.
        """
        batch_size = 10
        # Load existing data if the file exists
        if os.path.exists(json_filepath):
            with open(json_filepath, 'r') as file:
                unique_urls = json.load(file)
        else:
            unique_urls = {}

        known_urls = list(unique_urls.keys())

        # Define size per page.
        current_page = 1
        new_data_added = False

        while True:
            print(f"Fetching page {current_page}...")
            with concurrent.futures.ThreadPoolExecutor() as executor:
                # Submit fetch tasks for the current batch of pages
                futures = {executor.submit(self.fetch_page, page, known_urls): page for page in
                           range(current_page, current_page + batch_size)}

                completed_any = False
                for future in concurrent.futures.as_completed(futures):
                    page = futures[future]
                    try:
                        matches = future.result()
                        if matches is None or not matches:
                            break  # If a fetch_page returns None or empty, stop fetching more pages
                        completed_any = True
                        for match in matches:
                            metadata = match.get('metadata', {})
                            url = metadata.get('url')
                            title = metadata.get('title')
                            if url and title and url not in unique_urls:
                                unique_urls[url] = title
                                new_data_added = True
                    except Exception as e:
                        print(f"Failed to process or save data for page {page}: {str(e)}")

                # Save the updated dictionary back to the JSON file after each batch
                if new_data_added:
                    with open(json_filepath, 'w') as file:
                        json.dump(unique_urls, file, indent=4)
                    known_urls = list(unique_urls.keys())
                    new_data_added = False  # Reset the flag after saving

                if not completed_any:
                    break  # Exit the loop if no pages were completed in the last batch

                current_page += batch_size  # Move to the next batch

        return unique_urls

    def fetch_page(self, page, excluded_urls):
        """
        Fetches a single page of results from Pinecone, excluding already detected URLs.
        """
        try:
            # Constructing a filter that excludes the URLs already in the list
            # Assuming Pinecone supports a 'not in' filter or similar functionality.
            filter_query = {"url": {"$nin": excluded_urls}}

            response = self.index.query(
                vector=[0.1] * EMBEDDING_VECTOR_DIMENSIONS,
                filter=filter_query,
                top_k=20,
                namespace=self.namespace,
                include_metadata=True,
                page=page
            )
            if not response['matches']:
                return None  # If no matches are returned, stop fetching more pages
            return response['matches']
        except Exception as e:
            print(f"Error fetching page {page}: {str(e)}")
            return []

    def save_url_titles_to_firebase(self,
                                    json_filepath='/home/oem/Hadi/Work/Natex/storeConverseFiles/JSON_Firebase/url_titles.json'):
        # _, firestore = firestore_init()
        # doc_ref = firestore.collection("embedded_url_titles").document(self.namespace)

        try:
            # Load the JSON data from the specified file
            with open(json_filepath, 'r') as file:
                url_titles_data = json.load(file)

            # doc_ref.set({
            #     self.namespace: url_titles_data,
            # }, merge=True)

            print(f"> Url titles for {self.namespace} Saved to Firestore")
        except Exception as e:
            print(f"Could not save metadata to Firestore: {str(e)}")