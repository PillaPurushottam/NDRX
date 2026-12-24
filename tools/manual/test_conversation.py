import sys
from pathlib import Path

repo_dir = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(repo_dir / "tools" / "legacy" / "prototype"))

from conversation_engine import start_conversation

result = start_conversation("DLV4225100000")
print(result)
