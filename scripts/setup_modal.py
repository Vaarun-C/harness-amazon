# Deploys the harness's Modal apps to the logged-in account, only those it doesn't have yet
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run as a script, harness/ is one level up

from harness import remote

remote.deploy_missing()
