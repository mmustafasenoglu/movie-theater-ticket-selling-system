"""Run the real Maven suite and record its output in arrival order for the demo."""

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "output/demo/maven_test_run.log"
TIMELINE = ROOT / "output/demo/maven_test_timeline.json"


def main() -> int:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    events = []
    with LOG.open("w") as log:
        process = subprocess.Popen(
            ["mvn", "clean", "package", "-DrecordDemo=true"], cwd=ROOT, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, bufsize=1,
        )
        assert process.stdout is not None
        for line in process.stdout:
            elapsed = round(time.monotonic() - start, 3)
            events.append({"seconds": elapsed, "line": line.rstrip("\n")})
            log.write(line)
            log.flush()
            if "Tests run:" in line or "BUILD SUCCESS" in line or "BUILD FAILURE" in line:
                print(line.rstrip(), flush=True)
        code = process.wait()
    TIMELINE.write_text(json.dumps(events, ensure_ascii=False, indent=2) + "\n")
    print(f"Recorded {len(events)} output lines over {time.monotonic() - start:.1f}s")
    return code


if __name__ == "__main__":
    sys.exit(main())
