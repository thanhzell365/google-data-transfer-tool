import os
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/photoslibrary']

class GooglePhotosUploader:
    def __init__(self, client_secrets_path: str, token_path="token_photos.json"):
        self.client_secrets_path = client_secrets_path
        self.token_path = token_path
        self.creds = None
        self.service = None
        
    def authenticate(self):
        if os.path.exists(self.token_path):
            self.creds = Credentials.from_authorized_user_file(self.token_path, SCOPES)
            
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(self.client_secrets_path, SCOPES)
                self.creds = flow.run_local_server(port=0)
            with open(self.token_path, 'w') as token:
                token.write(self.creds.to_json())
                
        self.service = build('photoslibrary', 'v1', credentials=self.creds, static_discovery=False)
        
    def _create_album(self, album_name: str) -> str:
        # Kiểm tra xem album đã tồn tại chưa
        try:
            albums_result = self.service.albums().list(pageSize=50).execute()
            albums = albums_result.get('albums', [])
            for album in albums:
                if album.get('title') == album_name:
                    return album.get('id')
        except Exception:
            pass
                
        # Tạo album mới
        body = {'album': {'title': album_name}}
        album = self.service.albums().create(body=body).execute()
        return album.get('id')
        
    def upload_photo(self, image_path: str, album_name: str = None) -> str:
        if not self.service:
            self.authenticate()
            
        # 1. Upload bytes ảnh để lấy Upload Token
        upload_url = 'https://photoslibrary.googleapis.com/v1/uploads'
        headers = {
            'Authorization': f'Bearer {self.creds.token}',
            'Content-type': 'application/octet-stream',
            'X-Goog-Upload-Content-Type': 'image/jpeg', # Có thể tự động đổi mime-type sau
            'X-Goog-Upload-Protocol': 'raw',
        }
        
        with open(image_path, 'rb') as f:
            img_data = f.read()
            
        response = requests.post(upload_url, headers=headers, data=img_data)
        if response.status_code != 200:
            raise Exception(f"Failed to upload raw bytes: {response.text}")
            
        upload_token = response.content.decode('utf-8')
        
        # 2. Tạo Media Item trong Google Photos và gán vào album
        album_id = self._create_album(album_name) if album_name else None
        
        new_item = {
            'description': os.path.basename(image_path),
            'simpleMediaItem': {'uploadToken': upload_token}
        }
        
        body = {'newMediaItems': [new_item]}
        if album_id:
            body['albumId'] = album_id
            
        result = self.service.mediaItems().batchCreate(body=body).execute()
        results = result.get('newMediaItemResults', [])
        if results and results[0].get('status', {}).get('message') == 'Success':
            return results[0].get('mediaItem', {}).get('id')
        else:
            raise Exception(f"Batch create media item failed: {result}")
