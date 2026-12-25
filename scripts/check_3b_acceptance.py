"""Validate the Phase 3B register from the repository root."""
import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ROADMAP = ROOT / "docs" / "roadmap"
STATUS = {"PENDING", "IN_PROGRESS", "IMPLEMENTED", "VERIFIED", "FAILED", "BLOCKED", "DEFERRED_BY_OWNER"}
REVIEW_ONLY = {"A34", "A35"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-closure", action="store_true")
    args = parser.parse_args()
    found = {}
    errors = []
    for line in (ROADMAP / "03B-acceptance.md").read_text().splitlines():
        if not re.match(r"^\| A\d+ \|", line):
            continue
        identity, _, _, status, evidence, reference = [cell.strip() for cell in line.strip("|").split("|")]
        if identity in found:
            errors.append(f"Duplicate {identity}")
        if status not in STATUS:
            errors.append(f"Unsupported status for {identity}")
        if status == "VERIFIED" and (evidence == "—" or reference == "—"):
            errors.append(f"Verified row lacks evidence or revision for {identity}")
        found[identity] = status, evidence
    expected = {f"A{index:02}" for index in range(1, 66)}
    if found.keys() != expected:
        errors.append(f"Missing {sorted(expected - found.keys())}, unexpected {sorted(found.keys() - expected)}")
    for name in ("README.md", "03-automation.md", "03-continuity.md"):
        text = (ROADMAP / name).read_text()
        if "(03B-closure.md)" not in text:
            errors.append(f"{name} lacks the active closure link")
        if re.search(r"^>.*(?:follow|use).*\]\(03B-corrections(?:-\d+)?\.md\)", text, re.M | re.I):
            errors.append(f"{name} contains a superseded continuation prompt")
    if "## Active checkpoint" not in (ROADMAP / "03-continuity.md").read_text():
        errors.append("Missing active continuity checkpoint")

    collected = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"],
                               cwd=ROOT, capture_output=True, text=True)
    if collected.returncode:
        errors.append(collected.stdout + collected.stderr)
    else:
        nodes = {line.strip() for line in collected.stdout.splitlines() if "::" in line}
        for identity, (_, evidence) in found.items():
            for node in re.findall(r"`(tests/[^ `]+::[^ `]+)`", evidence):
                if not any(value == node or value.startswith(node + "[") for value in nodes):
                    errors.append(f"Unknown test for {identity}: {node}")
        matrix = {line for line in nodes if "::test_observation_replay_matrix[" in line}
        if len(matrix) != 96:
            errors.append(f"Expected 96 replay cases, collected {len(matrix)}")

    unfinished = sorted(identity for identity, (status, _) in found.items()
                        if identity not in REVIEW_ONLY and status not in {"VERIFIED", "DEFERRED_BY_OWNER"})
    if args.require_closure and unfinished:
        errors.append("Unfinished implementation criteria: " + ", ".join(unfinished))
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Register checks passed. {len(unfinished)} implementation criteria remain open.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
