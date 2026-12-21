import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("AI_ENABLED", "0")  # never call Claude from tests
# Each test run gets a throwaway database.
os.environ["DATABASE_PATH"] = os.path.join(tempfile.mkdtemp(prefix="eagle-test-"), "test.db")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
