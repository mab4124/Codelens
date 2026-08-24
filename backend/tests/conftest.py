import pytest
import os
import shutil
import tempfile
from collections import namedtuple

# Use namedtuple instead of BaseSettings for a simple mock in tests if settings are missing
Settings = namedtuple('Settings', ['database_url', 'redis_url'])

@pytest.fixture
def settings():
    return Settings(
        database_url="sqlite:///./test.db",
        redis_url="redis://localhost:6379/0"
    )

@pytest.fixture
def sample_python_code():
    return """
class AuthService:
    def __init__(self):
        self.users = []
        
    def login(self, username, password):
        \"\"\"Authenticate a user.\"\"\"
        for u in self.users:
            if u.username == username and u.check_password(password):
                return True
        return False
"""

@pytest.fixture
def sample_js_code():
    return """
function add(a, b) {
    return a + b;
}

const obj = {
    value: 42,
    getValue() { return this.value; }
};
"""

@pytest.fixture
def tmp_repo_path(sample_python_code, sample_js_code):
    temp_dir = tempfile.mkdtemp()
    
    with open(os.path.join(temp_dir, "auth.py"), "w") as f:
        f.write(sample_python_code)
        
    with open(os.path.join(temp_dir, "utils.js"), "w") as f:
        f.write(sample_js_code)
        
    yield temp_dir
    
    shutil.rmtree(temp_dir)
