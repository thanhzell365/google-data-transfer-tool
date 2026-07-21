import os
from src.utils.disk_utils import check_free_space

def test_check_free_space():
    free = check_free_space(os.getcwd())
    assert isinstance(free, int)
    assert free > 0
