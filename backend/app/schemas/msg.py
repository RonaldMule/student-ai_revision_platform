from pydantic import BaseModel


class Msg(BaseModel):
    """
    Schema for simple message responses.
    Used for API endpoints that return a simple message to the client.
    """
    msg: str
