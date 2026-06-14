from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime

class UserBase(BaseModel):
    name: str
    email: str

class UserCreate(UserBase):
    pass

class UserResponse(UserBase):
    id: int
    
    class Config:
        from_attributes = True

class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    priority: str = "medium"  # low, medium, high
    status: str = "pending"    # pending, completed, overdue
    deadline: Optional[datetime] = None
    assigned_to: Optional[int] = None

class TaskCreate(TaskBase):
    pass

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    deadline: Optional[datetime] = None
    assigned_to: Optional[int] = None

class TaskResponse(TaskBase):
    id: int
    created_at: datetime
    assignee: Optional[UserResponse] = None

    class Config:
        from_attributes = True

class AgentLogResponse(BaseModel):
    id: int
    agent: str
    input: str
    output: str
    created_at: datetime

    class Config:
        from_attributes = True

class ChatRequest(BaseModel):
    message: str
    user_id: Optional[int] = None

class ChatResponse(BaseModel):
    response: str
    agent_logs: List[Dict[str, Any]] = []

# Agent Structured Output Schemas
class StructuredIntent(BaseModel):
    action: str = Field(description="Detected action: e.g. create_task, update_task, get_tasks, complete_task, recommendation, scheduler, chat, unknown")
    entities: Dict[str, Any] = Field(default_factory=dict, description="Extracted entities like title, description, priority, status, deadline, assignee, task_id, filters")

class ExecutionPlan(BaseModel):
    steps: List[str] = Field(description="List of steps to execute: e.g. ['review_request', 'execute_task_management', 'review_output']")
    current_step: int = 0
    reasoning: str = Field(description="Explanation of the chosen workflow route")
