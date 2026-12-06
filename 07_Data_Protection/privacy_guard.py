import re
import unicodedata
from collections.abc import Mapping


_PERSONAL_FIELD_TOKENS = {
    "nom",
    "prenom",
    "email",
    "mail",
    "eleve",
    "student",
    "students",
    "name",
    "surname",
    "firstname",
    "lastname",
    "person",
    "people",
    "participant",
    "user",
}
_AGGREGATE_COUNT_FIELDS = {
    frozenset(("student", "count")),
    frozenset(("students", "count")),
    frozenset(("eleve", "count")),
    frozenset(("eleves", "count")),
    frozenset(("nombre", "eleves")),
    frozenset(("effectif",)),
    frozenset(("effectifs",)),
    frozenset(("headcount",)),
}


def _normalized_tokens(field_name):
    separated = re.sub(r"(?<=[a-z])(?=[A-Z])", "_", str(field_name))
    decomposed = unicodedata.normalize("NFD", separated.casefold())
    without_accents = "".join(
        character
        for character in decomposed
        if unicodedata.category(character) != "Mn"
    )
    return set(re.findall(r"[a-z0-9]+", without_accents))


def _find_personal_field(value, path=""):
    if isinstance(value, Mapping):
        for field_name, nested_value in value.items():
            field_path = f"{path}.{field_name}" if path else str(field_name)
            tokens = _normalized_tokens(field_name)
            if (
                tokens & _PERSONAL_FIELD_TOKENS
                and frozenset(tokens) not in _AGGREGATE_COUNT_FIELDS
            ):
                return field_path
            found = _find_personal_field(nested_value, field_path)
            if found:
                return found
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            found = _find_personal_field(item, f"{path}[{index}]")
            if found:
                return found
    return None


def validate_record(record):
    if not isinstance(record, Mapping):
        return False, "enregistrement invalide: objet attendu"
    personal_field = _find_personal_field(record)
    if personal_field:
        return False, f"champ nominatif interdit: {personal_field}"
    return True, "aucun champ nominatif détecté"
