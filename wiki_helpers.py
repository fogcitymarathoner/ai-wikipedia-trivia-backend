import requests
import wikipediaapi


wiki = wikipediaapi.Wikipedia(
    language="en",
    user_agent="MarcPythonScript/1.0 (https://example.com)"
)


def get_wiki_wikitext(title: str) -> str:
    url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "prop": "revisions",
        "rvprop": "content",
        "format": "json",
        "titles": title
    }
    headers = {"User-Agent": "MarcPythonScript/1.0"}

    resp = requests.get(url, params=params, headers=headers)
    data = resp.json()
    page = next(iter(data["query"]["pages"].values()))
    return page["revisions"][0]["*"]


def get_wiki_summary(title: str) -> str:
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{title}"
    headers = {"User-Agent": "MarcPythonScript/1.0"}
    resp = requests.get(url, headers=headers)
    return resp.json().get("extract", "")


def get_wiki_wikitext(title: str) -> str:
    url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "prop": "revisions",
        "rvprop": "content",
        "format": "json",
        "titles": title
    }
    headers = {"User-Agent": "MarcPythonScript/1.0"}

    resp = requests.get(url, params=params, headers=headers)
    data = resp.json()
    page = next(iter(data["query"]["pages"].values()))
    return page["revisions"][0]["*"]


def get_wiki_plaintext(title):
    url = f"https://en.wikipedia.org/api/rest_v1/page/plain/{title.replace(' ', '_')}"
    headers = {"User-Agent": "MarcPythonScript/1.0"}
    resp = requests.get(url, headers=headers)
    return resp.text


def get_wikitext(title):
    url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "prop": "revisions",
        "rvprop": "content",
        "format": "json",
        "titles": title
    }
    headers = {"User-Agent": "MarcPythonScript/1.0"}

    resp = requests.get(url, params=params, headers=headers)
    data = resp.json()
    page = next(iter(data["query"]["pages"].values()))
    return page["revisions"][0]["*"]


def get_plain_text(title):
    page = wiki.page(title)
    return page.text


def get_wiki_page(title):
    return wiki.page(title)
