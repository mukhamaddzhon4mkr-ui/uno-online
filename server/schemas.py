from pydantic import BaseModel, Field

class UserIn(BaseModel):
    username: str = Field(min_length=2, max_length=30)
    password: str = Field(min_length=4, max_length=64)
    
class ProfileIn(BaseModel):
    nickname: str = Field(min_length=2, max_length=30)
    avatar: str | None = Field(default=None, max_length=800000)