"""Run the PHP source examples with a fresh, isolated service per scenario."""
import subprocess
from pathlib import Path

from conformance.runner import CASES, FLOWS, OPS, Fixture, serve

HERE = Path(__file__).resolve().parent

with serve() as (server, origin):
    def run(name, account):
        server.state = Fixture()
        subprocess.run(
            ["php", str(HERE / "examples.php"), origin, name, account],
            check=True, timeout=10,
        )

    for operation, metadata in OPS.items():
        run(operation, metadata["access"])
        [(_, _, status, _, sent)] = server.state.calls
        assert status == metadata["statuses"][0], operation
        for field in ("query", "headers", "body"):
            assert sent[field] == CASES[operation].get(field, {}), operation
    for flow in FLOWS:
        run(flow["id"], {
            "flow.webhook-lifecycle": "installation",
            "flow.uniemr": "uniemr",
        }.get(flow["id"], "direct"))
    run("guides", "direct")
print("PHP examples passed for every operation, workflow and guide.")
