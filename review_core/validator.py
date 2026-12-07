
def validate_comments(result: dict, allowed_positions: list) -> list:
    """Validate LLM review comments before publishing."""

    if not isinstance(result, dict):
        raise ValueError("Review result must be an object")

    if set(result.keys()) != {"comments"}:
        raise ValueError("Unexpected output fields")

    comments = result["comments"]

    if not isinstance(comments, list):
        raise ValueError("comments must be a list")

    if len(comments) > 3:
        raise ValueError("Too many comments")

    allowed = {
        (p["path"], p["line"], p["side"])
        for p in allowed_positions
    }

    validated = []
    seen = set()

    for comment in comments:
        if not isinstance(comment, dict):
            raise ValueError("Invalid comment object")

        if set(comment.keys()) != {
            "path", "line", "side", "body"
        }:
            raise ValueError("Invalid comment fields")

        path = comment["path"]
        line = comment["line"]
        side = comment["side"]
        body = comment["body"]

        if not isinstance(path, str):
            raise ValueError("Invalid path")

        if type(line) is not int or line <= 0:
            raise ValueError("Invalid line")

        if side != "RIGHT":
            raise ValueError("Invalid side")

        if not isinstance(body, str) or not body.strip():
            raise ValueError("Invalid comment body")

        position = (path, line, side)

        if position not in allowed:
            raise ValueError(
                f"Comment position not allowed: {position}"
            )

        if position in seen:
            raise ValueError("Duplicate comment position")

        seen.add(position)
        validated.append(comment)

    return validated
