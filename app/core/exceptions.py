class ParagraphFetchError(Exception):
    """Raised when metaphorpsum.com is unreachable or returns an error."""


class DefinitionFetchError(Exception):
    """Raised when dictionaryapi.dev returns a 5xx or times out."""


class NoParagraphsError(Exception):
    """Raised when /search or /dictionary is called with no stored paragraphs."""
