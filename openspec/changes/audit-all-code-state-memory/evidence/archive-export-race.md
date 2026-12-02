# Current catalog export race

The current tools/refresh_catalog.py export branch checks destination bytes only when its first exists call returns true. Its second exists call selects exclusive creation or a read-only open. If a concurrent exporter creates a different complete file between those calls, the first invocation opens that file read-only and reports its own candidate as exported.

The bounded reproduction exercises owner.main with actual temporary filesystem operations. Revision, GitState, Publisher and collector ports are controlled to isolate destination ownership. It invokes no remote Git, metadata provider, browser or SDK. The first attempt used the obsolete bounded_git test seam and was refused by the newly repaired tracked_executing_revision dirty-runtime guard. That failure was preserved in the task tool history. The guard remains unchanged. The successful unit probe below explicitly supplies the trusted revision and metadata ports.

```sh
python3 -B - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from tools import refresh_catalog as owner

class Store:
    def __init__(self, *args, **kwargs):
        pass
    def close(self):
        pass

class Collector:
    def __init__(self, *args, **kwargs):
        pass
    def current(self):
        return {'candidate': 'A'}

with TemporaryDirectory() as temporary:
    target = Path(temporary) / 'export.json'
    expected = owner._canonical({'candidate': 'A'})
    other = owner._canonical({'candidate': 'B'})
    real_exists = Path.exists
    observations = []
    def exists(path):
        if path != target:
            return real_exists(path)
        observations.append('target-exists')
        if len(observations) == 1:
            return False
        if len(observations) == 2:
            target.write_bytes(other)
        return real_exists(path)
    with patch.object(owner, 'tracked_executing_revision', return_value='a' * 40), patch.object(owner, 'GitState', Store), patch.object(owner, 'Publisher', lambda *args: SimpleNamespace(head='a' * 40)), patch.object(owner, 'CatalogRefresh', Collector), patch.object(Path, 'exists', exists):
        result = owner.main(['export', '--remote', 'https://fixture.invalid/repo', '--output', str(target)])
    print('exit', result)
    print('expected', expected.decode().strip())
    print('actual', target.read_text().strip())
    print('same_bytes', target.read_bytes() == expected)
    print('exist_observations', len(observations))
PY
```

The observed owner.main output had status exported, bytes17 and exit0. Its temporary output path is deliberately ephemeral. The discriminating output was as follows.

```text
exit 0
expected {"candidate":"A"}
actual {"candidate":"B"}
same_bytes False
exist_observations 2
```

Root owns the current repair and regression. Preserve the existing file when it differs, and ensure the success decision comes from the actual exclusively created file or verified opened handle. A partial write failure must preserve its failure evidence and give the next invocation an explicit consistent outcome. The historical source groups 697 and 30 retain their original bytes and observed boundary.
