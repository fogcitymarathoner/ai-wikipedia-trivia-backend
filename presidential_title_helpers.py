import os
import json
from typing import List

president_clean_url_list_json = "presidents_clean_urls.json"
president_clean_url_list_local_json = os.path.join("data", president_clean_url_list_json)

president_clean_title_list_json = "presidents_clean_titles.json"
president_clean_title_list_local_json = os.path.join("data", president_clean_title_list_json)

def get_president_titles() -> List[str]:
    with open(president_clean_title_list_local_json, "r") as f:
        president_content_titles_clean = json.load(f)
        return president_content_titles_clean
