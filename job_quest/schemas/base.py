from pydantic import BaseModel, field_validator


class BlankToNullModel(BaseModel):
    # One representation for "no value": blank strings and empty lists are
    # stored as NULL. Only runs on fields the client actually sent.
    @field_validator('*', mode='before')
    @classmethod
    def blank_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        if value == []:
            return None
        return value
