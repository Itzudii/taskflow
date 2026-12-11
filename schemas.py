from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from models import Role, TaskStatus

class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: EmailStr
    role: Role
    is_active: bool
    created_at: datetime

class RoleUpdate(BaseModel):
    role: Role

class TaskCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=10000)
    assignee_id: int

class TaskStatusUpdate(BaseModel):
    status: TaskStatus

class CommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=5000)

class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    task_id: int
    author_id: int
    body: str
    created_at: datetime

class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str
    status: TaskStatus
    created_by_id: int
    assignee_id: int
    created_at: datetime
    updated_at: datetime
