"""Local subset evaluator for Mosquitto ACL files (not a broker replacement)."""


def _read_rules(path):
    rules = {}
    current_user = None
    with open(path, encoding="utf-8") as acl_file:
        for line_number, raw_line in enumerate(acl_file, 1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) == 2 and parts[0] == "user":
                current_user = parts[1]
                rules.setdefault(current_user, [])
                continue
            if (
                len(parts) == 3
                and parts[0] == "topic"
                and parts[1] in ("read", "write")
                and current_user is not None
                and "%" not in parts[2]
            ):
                rules[current_user].append((parts[1], parts[2]))
                continue
            raise ValueError(f"Unsupported ACL syntax at line {line_number}")
    return rules


def _topic_matches(pattern, topic):
    pattern_parts = pattern.split("/")
    topic_parts = topic.split("/")
    for index, part in enumerate(pattern_parts):
        if part == "#":
            return index == len(pattern_parts) - 1
        if index >= len(topic_parts):
            return False
        if part != "+" and part != topic_parts[index]:
            return False
    return len(pattern_parts) == len(topic_parts)


def _filter_is_covered(pattern, subscription):
    acl_parts = pattern.split("/")
    sub_parts = subscription.split("/")
    for index, sub_part in enumerate(sub_parts):
        if index >= len(acl_parts):
            return False
        acl_part = acl_parts[index]
        if sub_part == "#":
            return acl_part == "#" and index == len(acl_parts) - 1
        if acl_part == "#":
            return index == len(acl_parts) - 1
        if sub_part == "+" and acl_part != "+":
            return False
        if sub_part != "+" and acl_part not in ("+", sub_part):
            return False
    return len(acl_parts) == len(sub_parts)


def is_allowed(acl_path, username, operation, topic_or_filter):
    if operation not in ("read", "write"):
        raise ValueError("operation must be 'read' or 'write'")
    if not isinstance(topic_or_filter, str) or not topic_or_filter:
        raise ValueError("topic or filter must be a non-empty string")
    rules = _read_rules(acl_path)
    for access, pattern in rules.get(username, ()):
        if access != operation:
            continue
        if operation == "write" and _topic_matches(pattern, topic_or_filter):
            return True
        if operation == "read" and _filter_is_covered(pattern, topic_or_filter):
            return True
    return False
