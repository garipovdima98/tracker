# backend/schemas.py
from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    login: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=6, max_length=100)
    hero_name: str = Field(min_length=1, max_length=50)
    hero_class: str = Field(default="warrior", max_length=30)


class LoginIn(BaseModel):
    login: str
    password: str
    
class UpdateProfileIn(BaseModel):
    hero_name: str = Field(min_length=1, max_length=50)

class ChangePasswordIn(BaseModel):
    old_password: str
    new_password: str = Field(min_length=6, max_length=100)