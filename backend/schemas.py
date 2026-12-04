
from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional


class EmployeeCreate(BaseModel):
    name: str
    email: EmailStr
    department: Optional[str] = None
    role: Optional[str] = None


class EmployeeResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    department: Optional[str] = None
    role: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ConversationCreate(BaseModel):
    title: str
    employee_id: int
    guest_session_id: str | None = None


class ConversationResponse(BaseModel):
    id: int
    title: str
    employee_id: int | None = None

    model_config = ConfigDict(from_attributes=True)

class MessageCreate(BaseModel):
    conversation_id: int
    sender: str
    content: str


class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    sender: str
    content: str

    model_config = ConfigDict(from_attributes=True)
# Authentication schemas

class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"