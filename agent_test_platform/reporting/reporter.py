from __future__ import annotations

from pathlib import Path


def write_markdown_report(path: str | Path, payload: dict) -> None:
    report_path = Path(path)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        f"# {payload['case']['name']}",
        "",
        f"- Case ID: `{payload['case']['id']}`",
        f"- Target: `{payload['case']['target']}`",
        f"- Mode: `{payload['case']['mode']}`",
        f"- Final Status: `{'passed' if payload['passed'] else 'failed'}`",
        f"- Output Dir: `{payload['output_dir']}`",
        "",
        "## Summary",
        "",
        payload.get("summary", "No summary."),
        "",
        "## Assertion Results",
        "",
    ]

    for item in payload.get("assertions", []):
        lines.append(f"- `{'PASS' if item['passed'] else 'FAIL'}` `{item['type']}`: {item['detail']}")

    if payload.get("model_judge"):
        judge = payload["model_judge"]
        lines.extend(
            [
                "",
                "## Model Judge",
                "",
                f"- Ran: `{judge.get('ran', False)}`",
                f"- Passed: `{judge.get('passed', False)}`",
                f"- Reason: {judge.get('reason', '')}",
            ]
        )

    lines.extend(["", "## Trace", ""])
    for index, step in enumerate(payload.get("trace", {}).get("steps", []), start=1):
        lines.append(
            f"- Step {index}: `{step['action']}` | success=`{step['success']}` | screenshot=`{step.get('screenshot', '')}`"
        )

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
