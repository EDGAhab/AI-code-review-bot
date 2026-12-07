import re


HUNK_PATTERN = re.compile(
    r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@"
)


def get_allowed_positions(files: list) -> list:
    positions = []

    for file in files:
        filename = file["filename"]

        if not filename.endswith(".py"):
            continue

        patch = file.get("patch")

        if not patch:
            continue

        new_line = None

        for line in patch.splitlines():
            match = HUNK_PATTERN.match(line)

            if match:
                new_line = int(match.group(1))
                continue

            if new_line is None:
                continue

            if line.startswith("+"):
                positions.append({
                    "path": filename,
                    "line": new_line,
                    "side": "RIGHT",
                })
                new_line += 1

            elif line.startswith("-"):
                pass

            elif line.startswith(" "):
                new_line += 1

    return positions
