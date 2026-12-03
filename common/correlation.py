from uuid import UUID, uuid4


REQUEST_KEY = "lumi_request_id"


def new_request_id():
    return str(uuid4())


def validate_request_id(value):

    if not isinstance(value, str):
        raise ValueError("Request ID invalido")

    return str(UUID(value))


def request_id(message):

    context = getattr(message, "context", None)

    if not isinstance(context, dict):
        return None

    try:
        return validate_request_id(
            context.get(REQUEST_KEY)
        )

    except (ValueError, TypeError):
        return None


def request_context(value, source):

    return {
        REQUEST_KEY: validate_request_id(value),
        "source": source,
        "lang": "pt-br",
    }


def matches_request(message, expected):

    return (
        expected is not None
        and request_id(message) == expected
    )
