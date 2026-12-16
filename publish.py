"""Upload a reviewed draft privately. Public scheduling is explicitly disabled."""
import os
import json
from pathlib import Path
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

def main():
    if os.environ.get("ENABLE_PRIVATE_UPLOAD") != "true":
        raise SystemExit("Private upload not enabled")
    root = Path("output")
    recipe = json.loads((root / "recipe.json").read_text(encoding="utf-8"))
    video = root / "short.mp4"
    if not video.is_file():
        raise SystemExit("Missing reviewed video")
    credentials = Credentials(token=None, refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token", client_id=os.environ["YOUTUBE_CLIENT_ID"], client_secret=os.environ["YOUTUBE_CLIENT_SECRET"], scopes=["https://www.googleapis.com/auth/youtube.upload"])
    if not credentials.valid:
        credentials.refresh(Request())
    youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)
    result = youtube.videos().insert(
        part="snippet,status",
        body={"snippet":{"title":recipe["title"][:100],"description":recipe["description"][:4500]+"\nAI-generated cooking visualization. #Shorts","categoryId":"26"},
              "status":{"privacyStatus":"private","selfDeclaredMadeForKids":False,"containsSyntheticMedia":True}},
        media_body=MediaFileUpload(str(video),mimetype="video/mp4",resumable=True)
    ).execute()
    print("Private video ID:",result["id"])

if __name__ == "__main__":
    main()
