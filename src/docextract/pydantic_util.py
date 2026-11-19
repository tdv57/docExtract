from pydantic import ValidationError


def format_validation_error(e: ValidationError) -> str:
    parts = []
    for err in e.errors(include_url=False, include_input=False, include_context=False):
        field = ".".join(str(p) for p in err["loc"])
        parts.append(f"{field}: {err['msg']}" if field else err["msg"])
    return "; ".join(parts)
