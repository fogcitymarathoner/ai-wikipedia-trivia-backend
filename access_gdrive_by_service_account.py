import os
import io
import json
import sys
from dotenv import load_dotenv

from googleapiclient.discovery import build
from google.oauth2 import service_account
from googleapiclient.http import MediaIoBaseDownload
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from langchain_text_splitters import RecursiveCharacterTextSplitter


# pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib

load_dotenv()

SCOPES = ['https://www.googleapis.com/auth/drive.readonly']
CLIENT_SECRET_FILE = os.getenv("CLIENT_SECRET_FILE_FOGCITYMARATHONER_LIST_FILES_2")


creds = service_account.Credentials.from_service_account_file(
    CLIENT_SECRET_FILE,
    scopes=["https://www.googleapis.com/auth/drive"]
)

drive = build("drive", "v3", credentials=creds)

# results = drive.files().list(pageSize=1000).execute()
# for f in results["files"]:
#     if f["name"].find("pres") > 0:
#         print(f["name"], f["id"])
#
# sys.exit(1)


def list_all_files():
    files = []
    page_token = None

    while True:
        response = drive.files().list(
            q="trashed=false",
            fields="nextPageToken, files(id, name, mimeType, parents)",
            pageToken=page_token,
            pageSize=1000  # max allowed
        ).execute()

        files.extend(response.get("files", []))
        page_token = response.get("nextPageToken")

        if not page_token:
            break

    return files


# all_files = list_all_files()
#
#
# for file in all_files:
#     print(file["name"], file["id"])
#     if file["name"].find("pres") > 0:
#         print(file["name"], file["id"])
#
# print("Total files:", len(all_files))
# sys.exit(1)
def download_file(file_id, destination_path):
    request = drive.files().get_media(fileId=file_id)
    fh = io.FileIO(destination_path, "wb")
    downloader = MediaIoBaseDownload(fh, request)

    done = False
    while not done:
        status, done = downloader.next_chunk()
        print(f"Download {int(status.progress() * 100)}%")

    print("Download complete:", destination_path)


def file_exists(file_id, drive):
    try:
        drive.files().get(fileId=file_id, fields="id").execute()
        return True
    except HttpError as e:
        if e.resp.status == 404:
            return False
        raise  # other errors should not be swallowed

president_content_list_gdrive_id = "1KrNhfjfLUjnQO3uMjgRbw2Awdmr4JQ8Y"
president_content_list_json = "presidents.json"
president_content_list_local_json = os.path.join("data", president_content_list_json)

president_content_list_exclude_gdrive_id = "1A77DgYIpUC-oK5F1nr8CjT-lBGY6ovux"
exists = file_exists(president_content_list_gdrive_id, drive)
print("Exists:", exists)
president_content_list_exclude_json = "presidents_exclude.json"
president_content_list_exclude_local_json = os.path.join("data", president_content_list_exclude_json)

# download files temporarily

download_file(president_content_list_gdrive_id, president_content_list_local_json)
download_file(president_content_list_exclude_gdrive_id, president_content_list_exclude_local_json)

president_brief_content_brief = None
with open(president_content_list_local_json, "r", encoding="utf-8") as f:
    president_brief_content_brief = json.load(f)

president_brief_content_exclude_brief = None
with open(president_content_list_exclude_local_json, "r", encoding="utf-8") as f:
    president_brief_content_exclude_brief = json.load(f)

exclude_urls = [ i["url"] for i in president_brief_content_exclude_brief]
president_content_urls_clean = []
president_content_titles_clean = []
# titles are more useful than urls
for president_content in president_brief_content_brief:
    if president_content["url"] not in exclude_urls:
        president_content_urls_clean.append(president_content["url"])
        president_content_titles_clean.append(president_content["title"])

# print(json.dumps(president_content_urls_clean, indent=2))

# delete files from gdrive
os.unlink(president_content_list_local_json)
os.unlink(president_content_list_exclude_local_json)

# write clean url list to local file

president_clean_url_list_json = "presidents_clean_urls.json"
president_clean_title_list_json = "presidents_clean_titles.json"
president_clean_url_list_local_json = os.path.join("data", president_clean_url_list_json)
president_clean_title_list_local_json = os.path.join("data", president_clean_title_list_json)
with open(president_clean_url_list_local_json, "w", encoding="utf-8") as f:
    json.dump(president_content_urls_clean, f, indent=2)
with open(president_clean_title_list_local_json, "w", encoding="utf-8") as f:
    json.dump(president_content_titles_clean, f, indent=2)
gdrive_wikipedia_folder_id = "1f6mQQjgkRPKQwDt3a4Ab4QcDPDEsD_c_"

# upload cleaned url file back to gdrive
# FIXME: service account cannot upload to gdrive
# either use oauth or move everything to a team drive
file_metadata = {
    "name": president_clean_url_list_json,
    "parents": gdrive_wikipedia_folder_id
}

media = MediaFileUpload(president_clean_url_list_local_json, resumable=True)

# uploaded = drive.files().create(
#     body=file_metadata,
#     media_body=media,
#     fields="id"
# ).execute()
#
# print("Uploaded file ID:", uploaded["id"])