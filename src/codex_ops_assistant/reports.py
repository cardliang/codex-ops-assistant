from dataclasses import dataclass


@dataclass(frozen=True)
class OperatingNote:
    channel: str
    metric: str
    status: str
    action: str


def build_daily_summary(notes: list[OperatingNote]) -> str:
    """Create a concise operating summary from structured notes."""
    if not notes:
        return "No operating notes were provided."

    lines = ["Daily operating summary", ""]
    for note in notes:
        lines.append(
            f"- {note.channel}: {note.metric} is {note.status}. Next action: {note.action}."
        )
    return "\n".join(lines)
