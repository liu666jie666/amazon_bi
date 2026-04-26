from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginData(BaseModel):
    access_token: str
    token_type: str = "Bearer"


class UserMeData(BaseModel):
    id: int
    username: str
    real_name: str | None
    roles: list[str]
