import fitz  # PyMuPDF

from .exceptions import ResumeParsingError


def extract_text_from_pdf(file_field) -> str:
    """Read all text out of an uploaded PDF resume using PyMuPDF."""
    try:
        file_field.open('rb')
        raw_bytes = file_field.read()
    finally:
        file_field.close()

    try:
        document = fitz.open(stream=raw_bytes, filetype='pdf')
        text = '\n'.join(page.get_text() for page in document)
        document.close()
    except Exception as exc:
        raise ResumeParsingError(f'Could not read PDF resume: {exc}') from exc

    text = text.strip()
    if not text:
        raise ResumeParsingError('The uploaded PDF appears to contain no extractable text.')
    return text


def fill_missing_keys(data: dict, required_keys: list) -> dict:
    """Ensure every required key exists in the dict, defaulting missing ones to None."""
    result = dict(data or {})
    for key in required_keys:
        result.setdefault(key, None)
    return result


def chunked(items, size):
    """Split a list into consecutive chunks of at most `size` items each.

    Used to keep AI calls that embed a list of DB records (candidates, existing
    profiles, etc.) under the provider's per-request token limit, instead of
    sending an unbounded list in a single call.
    """
    items = list(items)
    for start in range(0, len(items), size):
        yield items[start:start + size]
