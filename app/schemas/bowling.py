from typing import Literal
from pydantic import BaseModel, Field, StrictInt
class Create(BaseModel):
    home: str=Field(min_length=1,max_length=100)
    away: str=Field(min_length=1,max_length=100)
class Change(BaseModel):
    expected_version: int=Field(ge=1)
    game: Literal['baker1','baker2','peterson1','peterson2']
    slot: int=Field(ge=0,le=4)
    side: Literal['home','away']='home'
    action: Literal['roll','undo','correct','opponent','lineup','frame','clear','baker_final','peterson_final']
    pins: StrictInt|None=None
    index: int|None=None
    frame: int|None=Field(default=None,ge=1,le=10)
    balls: list[StrictInt]|None=Field(default=None,max_length=3)
    name: str|None=Field(default=None,max_length=100)
