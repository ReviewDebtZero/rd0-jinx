import json
import pathlib
import sys

H = pathlib.Path(__file__).parent
sys.path.insert(0, str(H))
from ablate_v2 import run

repo = sys.argv[1]
out = run(repo)
pathlib.Path(f"ablate_v2_{repo.replace('/','__')}.json").write_text(json.dumps(out))
print("WROTE", repo, len(out))
