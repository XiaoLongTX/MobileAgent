from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .io_utils import load_test_case, save_test_case
from .planner import build_case_from_ticket, promote_trace_to_case
from .runner import RunEngine


def _default_case_id(text: str) -> str:
    slug = "".join(ch.lower() if ch.isalnum() else "-" for ch in text[:40]).strip("-")
    slug = "-".join(part for part in slug.split("-") if part)
    return slug or "draft-case"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Unified mobile app and web automation testing platform")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run a test case")
    run_parser.add_argument("--case", required=True, help="Path to a JSON/YAML test case")
    run_parser.add_argument("--output-dir", default="", help="Optional run output directory")

    draft_parser = subparsers.add_parser("draft-from-ticket", help="Generate a draft test case from a bug ticket")
    draft_parser.add_argument("--text", default="", help="Bug ticket text")
    draft_parser.add_argument("--ticket-file", default="", help="Read bug ticket text from a file")
    draft_parser.add_argument("--target", default="", choices=["", "android", "web"], help="Optional target override")
    draft_parser.add_argument("--case-id", default="", help="Generated case id")
    draft_parser.add_argument("--case-name", default="", help="Generated case name")
    draft_parser.add_argument("--output", default="", help="Where to save the generated case")

    promote_parser = subparsers.add_parser("promote-trace", help="Promote a successful trace into a DSL draft case")
    promote_parser.add_argument("--trace", required=True, help="Path to trace.json")
    promote_parser.add_argument("--case-id", required=True, help="Output case id")
    promote_parser.add_argument("--case-name", default="", help="Output case name")
    promote_parser.add_argument("--output", required=True, help="Where to save the promoted case")

    replay_parser = subparsers.add_parser("replay", help="Replay from a prior result or trace directory")
    replay_parser.add_argument("--result", required=True, help="Path to result.json or a run directory")
    replay_parser.add_argument("--output-dir", default="", help="Optional replay output directory")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "run":
        case = load_test_case(args.case)
        payload = RunEngine().run_case(case, args.output_dir or None)
        print(payload["output_dir"])
        print("PASSED" if payload["passed"] else "FAILED")
        return 0 if payload["passed"] else 1

    if args.command == "draft-from-ticket":
        if not args.text and not args.ticket_file:
            parser.error("draft-from-ticket requires --text or --ticket-file")
        raw_text = args.text or Path(args.ticket_file).read_text(encoding="utf-8")
        case_id = args.case_id or _default_case_id(raw_text)
        case = build_case_from_ticket(raw_text, case_id=case_id, case_name=args.case_name, target=args.target or None)
        output = args.output or str(Path("test_cases") / "drafts" / f"{case.id}.json")
        save_test_case(output, case)
        print(output)
        return 0

    if args.command == "promote-trace":
        case = promote_trace_to_case(args.trace, args.case_id, args.case_name)
        save_test_case(args.output, case)
        print(args.output)
        return 0

    if args.command == "replay":
        result_path = Path(args.result)
        if result_path.is_dir():
            result_path = result_path / "result.json"
        import json

        payload = json.loads(result_path.read_text(encoding="utf-8"))
        case_path = payload["case"].get("source_path") or payload["case"].get("metadata", {}).get("replay_case_path", "")
        if not case_path:
            parser.error("replay requires a result produced from a saved case file with source_path metadata.")
        case = load_test_case(case_path)
        replay_output = args.output_dir or str(Path(payload["output_dir"]).parent / f"{Path(payload['output_dir']).name}-replay")
        replay_payload = RunEngine().run_case(case, replay_output)
        print(replay_payload["output_dir"])
        print("PASSED" if replay_payload["passed"] else "FAILED")
        return 0 if replay_payload["passed"] else 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
