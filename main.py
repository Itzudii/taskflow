from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import User, Role, Task, TaskStatus, TaskComment
from schemas import (RegisterIn, LoginIn, UserOut, RoleUpdate, TaskCreate,TaskStatusUpdate, TaskOut, CommentCreate, CommentOut)
from security import hash_password, verify_password, create_access_token
from dependencies import get_current_user, require_roles

Base.metadata.create_all(bind=engine)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8001",
        "http://127.0.0.1:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/health")
def health():
    return {"status": "ok"}

# check
@app.post("/auth/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    email = str(data.email).lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="Email is already registered")
    user = User(name=data.name, email=email, password_hash=hash_password(data.password),
                role=Role.EMPLOYEE)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

# check  
@app.post("/auth/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is inactive")
    token = create_access_token(user.id, user.role.value)
    return {"access_token": token, "token_type": "bearer"}


# check current user info
@app.get("/users/me", response_model=UserOut)
def my_profile(current_user: User = Depends(get_current_user)):
    return current_user


# check list all users 
@app.get("/admin/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(Role.ADMIN))
):
    return db.scalars(select(User).order_by(User.id)).all()

# check  shift role
@app.patch("/admin/users/{user_id}/role", response_model=UserOut)
def assign_role(
    user_id: int,
    data: RoleUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(Role.ADMIN))
):
    if data.role == Role.ADMIN:
        raise HTTPException(status_code=400, detail="This endpoint cannot promote users to admin")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = data.role
    db.commit()
    db.refresh(user)
    return user

# 
@app.patch("/admin/users/{user_id}/deactivate", response_model=UserOut)
def deactivate_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(Role.ADMIN))
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account")
    user.is_active = False
    db.commit()
    db.refresh(user)
    return user

# check assign and create task
@app.post("/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    data: TaskCreate,
    db: Session = Depends(get_db),
    manager: User = Depends(require_roles(Role.MANAGER))
):
    employee = db.get(User, data.assignee_id)
    if not employee or not employee.is_active or employee.role != Role.EMPLOYEE:
        raise HTTPException(status_code=400, detail="Assignee must be an active employee")
    task = Task(title=data.title, description=data.description,
                created_by_id=manager.id, assignee_id=employee.id)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


# check
@app.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    stmt = select(Task).order_by(Task.created_at.desc())
    if current_user.role == Role.MANAGER:
        stmt = stmt.where(Task.created_by_id == current_user.id)
    elif current_user.role == Role.EMPLOYEE:
        stmt = stmt.where(Task.assignee_id == current_user.id)
    return db.scalars(stmt).all()


@app.patch("/tasks/{task_id}/status", response_model=TaskOut)
def update_task_status(task_id: int,data: TaskStatusUpdate,db: Session = Depends(get_db),employee: User = Depends(require_roles(Role.EMPLOYEE))):
    task = db.get(Task, task_id)
    if not task or task.assignee_id != employee.id:
        raise HTTPException(status_code=404, detail="Task not found")
    task.status = data.status
    db.commit()
    db.refresh(task)
    return task

@app.post("/tasks/{task_id}/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def add_comment(task_id: int,data: CommentCreate,db: Session = Depends(get_db),employee: User = Depends(require_roles(Role.EMPLOYEE))):
    task = db.get(Task, task_id)
    if not task or task.assignee_id != employee.id:
        raise HTTPException(status_code=404, detail="Task not found")
    comment = TaskComment(task_id=task.id, author_id=employee.id, body=data.body)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment





@app.get("/tasks/{task_id}/comments", response_model=list[CommentOut])
def list_comments(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    allowed = (
        current_user.role == Role.ADMIN
        or (current_user.role == Role.MANAGER and task.created_by_id == current_user.id)
        or (current_user.role == Role.EMPLOYEE and task.assignee_id == current_user.id)
    )
    if not allowed:
        raise HTTPException(status_code=403, detail="You cannot view these comments")
    return db.scalars(
        select(TaskComment).where(TaskComment.task_id == task_id).order_by(TaskComment.created_at)
    ).all()


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app,port=8080)
