"""Turn fictional meeting requests into drafts or a human review queue."""

import json
from datetime import date


def triage(requests):
    actions = []
    review = []
    accepted = set()
    for request in requests:
        source = request["source"]
        task = request["task"].strip()
        owner = (request.get("owner") or "").strip()
        due = request.get("due")
        issues = []
        if not task:
            issues.append("missing task")
        if not owner:
            issues.append("missing owner")
        try:
            due = date.fromisoformat(due).isoformat()
        except (TypeError, ValueError):
            issues.append("missing or invalid due date")
        if issues:
            review.append({"source": source, "task": task, "issues": issues})
            continue
        words = " ".join(task.split()).casefold()
        key = (words, owner.casefold(), due)
        if key in accepted:
            review.append({"source": source, "task": task, "issues": ["possible duplicate"]})
            continue
        accepted.add(key)
        actions.append({"source": source, "task": task, "owner": owner, "due": due})
    return {"drafts": actions, "review": review}


EXAMPLE = [
    {"source": "meeting-demo/01", "task": "Draft the product brief",
     "owner": "Alex Example", "due": "2026-04-17"},
    {"source": "meeting-demo/02", "task": " Check the metrics "},
    {"source": "meeting-demo/03", "task": "draft the product brief",
     "owner": "alex example", "due": "2026-04-17"},
]


if __name__ == "__main__":
    print(json.dumps(triage(EXAMPLE), indent=2))
