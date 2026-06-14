from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel

from backend.app.db.session import get_db
from backend.app.services.db_service import DBService
from backend.app.models.schemas import (
    TaskCreate, TaskUpdate, TaskResponse, 
    ChatRequest, ChatResponse, UserResponse
)
from backend.app.agents.orchestrator import orchestrator_graph
from backend.app.agents.recommendation_agent import RecommendationAgent

router = APIRouter()

class CompleteTaskRequest(BaseModel):
    task_id: int

@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    state_input = {
        "user_request": request.message,
        "intent": None,
        "plan": None,
        "execution_output": None,
        "review_status": "valid",
        "review_notes": [],
        "agent_logs": [],
        "final_response": ""
    }
    
    try:
        output_state = await orchestrator_graph.ainvoke(state_input)
        return ChatResponse(
            response=output_state["final_response"],
            agent_logs=output_state["agent_logs"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Orchestrator error: {str(e)}")

@router.post("/google-chat")
async def google_chat_endpoint(event: dict):
    """Google Chat App integration endpoint. Receives asynchronous messaging events."""
    event_type = event.get("type")
    
    if event_type == "ADDED_TO_SPACE":
        space_type = event.get("space", {}).get("type")
        display_name = event.get("user", {}).get("displayName", "User")
        greeting = f"Hello {display_name}! Thanks for adding me to this space. "
        if space_type == "ROOM":
            greeting += "Mention me (e.g. @AI Task Manager Create high priority task for John Miller) to interact."
        else:
            greeting += "You can chat with me directly to manage tasks, retrieve recommendations, or check overdue items."
        return {"text": greeting}
        
    elif event_type == "MESSAGE":
        message_obj = event.get("message", {})
        user_request = message_obj.get("text", "")
        sender_name = message_obj.get("sender", {}).get("displayName", "User")
        
        # Strip bot mention pattern (e.g. "@AI Task Manager ")
        import re
        cleaned_request = re.sub(r"^@AI Task Manager\s*", "", user_request, flags=re.IGNORECASE).strip()
        if not cleaned_request:
            return {"text": f"Hi {sender_name}, how can I assist you with your tasks today?"}
            
        state_input = {
            "user_request": cleaned_request,
            "intent": None,
            "plan": None,
            "execution_output": None,
            "review_status": "valid",
            "review_notes": [],
            "agent_logs": [],
            "final_response": ""
        }
        
        try:
            output_state = await orchestrator_graph.ainvoke(state_input)
            return {"text": output_state["final_response"]}
        except Exception as e:
            return {"text": f"Sorry {sender_name}, orchestrator error: {str(e)}"}
            
    return {"text": "Event received."}

@router.post("/tasks", response_model=TaskResponse)
def create_task(task_in: TaskCreate, db: Session = Depends(get_db)):
    task = DBService.create_task(db, task_in)
    return task

@router.get("/tasks", response_model=List[TaskResponse])
def get_tasks(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    assigned_to: Optional[int] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    tasks = DBService.get_tasks(db, status=status, priority=priority, assigned_to=assigned_to, search=search)
    return tasks

@router.get("/tasks/overdue", response_model=List[TaskResponse])
def get_overdue_tasks(db: Session = Depends(get_db)):
    tasks = DBService.get_overdue_tasks(db)
    return tasks

@router.get("/tasks/{id}", response_model=TaskResponse)
def get_task(id: int, db: Session = Depends(get_db)):
    task = DBService.get_task(db, id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.put("/tasks/{id}", response_model=TaskResponse)
def update_task(id: int, task_in: TaskUpdate, db: Session = Depends(get_db)):
    task = DBService.update_task(db, id, task_in)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.post("/tasks/complete", response_model=TaskResponse)
def complete_task(req: CompleteTaskRequest, db: Session = Depends(get_db)):
    task = DBService.complete_task(db, req.task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.get("/recommendations")
async def get_recommendations():
    res = await RecommendationAgent.generate()
    if not res["success"]:
        raise HTTPException(status_code=500, detail=res["message"])
    return {"recommendation": res["message"]}

@router.get("/users", response_model=List[UserResponse])
def get_users(db: Session = Depends(get_db)):
    return DBService.get_all_users(db)

@router.get("/logs")
def get_agent_logs(db: Session = Depends(get_db)):
    logs = DBService.get_agent_logs(db)
    return [{"id": l.id, "agent": l.agent, "input": l.input, "output": l.output, "created_at": l.created_at.isoformat()} for l in logs]
