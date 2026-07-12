from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from codex_ops_assistant import OperatingNote, build_daily_summary


def main() -> None:
    notes = [
        OperatingNote(
            channel="Paid traffic",
            metric="conversion",
            status="below plan",
            action="review landing page offer and traffic quality",
        ),
        OperatingNote(
            channel="Repeat buyers",
            metric="follow-up",
            status="needs attention",
            action="prioritize subscription renewal outreach",
        ),
        OperatingNote(
            channel="Promotion budget",
            metric="spend pace",
            status="under review",
            action="confirm whether to hold or increase spend",
        ),
    ]
    print(build_daily_summary(notes))


if __name__ == "__main__":
    main()
