from unittest.mock import patch, MagicMock
from src.core.photo_uploader import GooglePhotosUploader

@patch('google_auth_oauthlib.flow.InstalledAppFlow')
@patch('googleapiclient.discovery.build')
def test_photo_upload_flow(mock_build, mock_flow):
    # Thiết lập mock
    mock_service = MagicMock()
    mock_build.return_value = mock_service
    
    uploader = GooglePhotosUploader("client_secrets.json")
    uploader.service = mock_service
    
    # Mock creds
    uploader.creds = MagicMock()
    uploader.creds.token = "mock-token-123"
    
    # Giả lập upload ảnh
    with patch('builtins.open', MagicMock()):
        with patch('requests.post') as mock_post:
            mock_post.return_value.status_code = 200
            mock_post.return_value.content = b"upload-token-abc"
            
            mock_service.mediaItems().batchCreate().execute.return_value = {
                "newMediaItemResults": [{"status": {"message": "Success"}, "mediaItem": {"id": "photo-id-123"}}]
            }
            
            photo_id = uploader.upload_photo("image.jpg", "My Album")
            assert photo_id == "photo-id-123"
