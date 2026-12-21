import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import server  # noqa: E402

# Calls a bets tool without the MCP server: call.py <tool> '<json kwargs>' [out.json]
result = getattr(server, sys.argv[1])(**json.loads(sys.argv[2] if len(sys.argv) > 2 else "{}"))
text = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False, indent=1, default=str)
if len(sys.argv) > 3:
    Path(sys.argv[3]).write_text(text)
    print(sys.argv[3])
else:
    print(text)
