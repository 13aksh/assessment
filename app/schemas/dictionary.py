from pydantic import BaseModel


class WordDefinition(BaseModel):
    word: str
    frequency: int
    definition: str | None  # None when the word is not found in dictionaryapi.dev


class DictionaryResponse(BaseModel):
    words: list[WordDefinition]  # always up to 10 items
