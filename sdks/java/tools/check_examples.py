"""Execute every documented operation through the built JAR against the local test server."""
import json
import os
import subprocess
import sys
from pathlib import Path

sdk = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(sdk.parents[1]))

from conformance.fixture import Fixture
from conformance.runner import CASES, execute
from conformance.server import serve


def main():
    java = str(Path(os.environ["JAVA_HOME"]) / "bin/java") if os.getenv("JAVA_HOME") else "java"
    with serve() as (server, origin), subprocess.Popen(
        [java, "-cp", "target/tools:target/uniscript-sender-0.1.0.jar:target/gson.jar",
         "Driver", "--examples"],
        cwd=sdk, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as proc:
        def call(cmd):
            print(json.dumps(cmd), file=proc.stdin, flush=True)
            return json.loads(proc.stdout.readline())

        for key in CASES:
            server.state = Fixture()
            execute(server, origin, call, {"id": key})
        proc.stdin.close()
        if proc.wait(timeout=5):
            raise RuntimeError("Example runner failed")
        print(f"{len(CASES)} Java operation examples passed")


if __name__ == "__main__":
    main()
