from unittest.mock import patch, MagicMock
from src.core.rclone_wrapper import RcloneWrapper

@patch('subprocess.Popen')
def test_rclone_copy_progress(mock_popen):
    # Mock tiến trình subprocess trả ra stdout tiến trình rclone giả lập
    mock_process = MagicMock()
    mock_process.stdout.readline.side_effect = [
        b"Transferred:   10 GBytes / 100 GBytes, 10%, 10 MBytes/s, ETA 2h30m\n",
        b"Transferred:   50 GBytes / 100 GBytes, 50%, 15 MBytes/s, ETA 1h0m\n",
        b""
    ]
    mock_process.poll.return_value = 0
    mock_popen.return_value = mock_process
    
    wrapper = RcloneWrapper(rclone_path="rclone.exe")
    progress_updates = []
    
    def progress_callback(percentage, speed, transferred, eta):
        progress_updates.append((percentage, speed, transferred, eta))
        
    wrapper.copy_drive("source:", "dest:", callback=progress_callback)
    
    assert len(progress_updates) == 2
    assert progress_updates[0] == (10.0, "10 MBytes/s", "10 GBytes / 100 GBytes", "ETA 2h30m")
    assert progress_updates[1] == (50.0, "15 MBytes/s", "50 GBytes / 100 GBytes", "ETA 1h0m")
    
    # Kiểm tra xem subprocess.Popen được gọi với các cờ quan trọng
    mock_popen.assert_called_once()
    called_args = mock_popen.call_args[0][0]
    assert "--drive-server-side-across-configs" in called_args
    assert "--drive-stop-on-upload-limit" in called_args


@patch('subprocess.run')
def test_delete_remote(mock_run):
    mock_run.return_value.returncode = 0
    wrapper = RcloneWrapper(rclone_path="rclone.exe")
    success = wrapper.delete_remote("gdrive_src")
    assert success is True
    mock_run.assert_called_with(
        ["rclone.exe", "config", "delete", "gdrive_src"],
        stdout=-1,
        stderr=-1
    )


@patch('src.core.rclone_wrapper.suspend_process')
@patch('src.core.rclone_wrapper.resume_process')
@patch('subprocess.Popen')
def test_pause_resume_copy(mock_popen, mock_resume, mock_suspend):
    mock_process = MagicMock()
    mock_process.poll.return_value = None  # Process is running
    mock_process.pid = 1234
    mock_popen.return_value = mock_process
    
    mock_suspend.return_value = True
    mock_resume.return_value = True
    
    wrapper = RcloneWrapper(rclone_path="rclone.exe")
    wrapper.process = mock_process
    wrapper.is_paused = False
    
    # Test pause
    assert wrapper.pause_copy() is True
    assert wrapper.is_paused is True
    mock_suspend.assert_called_with(1234)
    
    # Test pause when already paused
    assert wrapper.pause_copy() is False
    
    # Test resume
    assert wrapper.resume_copy() is True
    assert wrapper.is_paused is False
    mock_resume.assert_called_with(1234)
    
    # Test resume when not paused
    assert wrapper.resume_copy() is False


@patch('subprocess.Popen')
def test_stop_copy(mock_popen):
    mock_process = MagicMock()
    mock_process.poll.return_value = None  # Process is running
    mock_popen.return_value = mock_process
    
    wrapper = RcloneWrapper(rclone_path="rclone.exe")
    wrapper.process = mock_process
    wrapper.is_paused = False
    
    assert wrapper.stop_copy() is True
    assert wrapper.is_stopped_by_user is True
    mock_process.kill.assert_called_once()


