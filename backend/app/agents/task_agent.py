import datetime
from sqlalchemy.orm import Session
from backend.app.db.session import SessionLocal
from backend.app.services.db_service import DBService
from backend.app.services.llm_service import LLMService
from backend.app.models.schemas import TaskCreate, TaskUpdate, StructuredIntent

def parse_relative_date(date_str: str) -> datetime.datetime:
    if not date_str:
        return None
    date_str = date_str.lower().strip()
    now = datetime.datetime.utcnow()
    
    def set_time(dt):
        return dt.replace(hour=18, minute=0, second=0, microsecond=0)
        
    if "today" in date_str:
        return set_time(now)
    elif "tomorrow" in date_str:
        return set_time(now + datetime.timedelta(days=1))
        
    weekdays = {
        "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
        "friday": 4, "saturday": 5, "sunday": 6
    }
    
    for day_name, day_num in weekdays.items():
        if day_name in date_str:
            days_ahead = day_num - now.weekday()
            if days_ahead <= 0:
                days_ahead += 7
            return set_time(now + datetime.timedelta(days=days_ahead))
            
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.datetime.strptime(date_str, fmt)
        except ValueError:
            continue
            
    # Default fallback: 3 days from now
    return set_time(now + datetime.timedelta(days=3))

class TaskAgent:
    @staticmethod
    async def execute(intent: StructuredIntent) -> dict:
        db = SessionLocal()
        action = intent.action
        entities = intent.entities
        result = {"success": False, "message": "", "data": None}
        
        try:
            if action == "create_task":
                title = entities.get("title", "New Task")
                description = entities.get("description", "")
                priority = entities.get("priority", "medium").lower()
                deadline_str = entities.get("deadline")
                assignee_name = entities.get("assignee")
                
                deadline = parse_relative_date(deadline_str) if deadline_str else None
                
                # Resolve assignee
                assigned_to_id = None
                if assignee_name:
                    user = DBService.get_user_by_name(db, assignee_name)
                    if user:
                        assigned_to_id = user.id
                    else:
                        result["message"] = f"Warning: Assignee '{assignee_name}' not found. Task created without assignee."
                
                task_in = TaskCreate(
                    title=title,
                    description=description,
                    priority=priority,
                    status="pending",
                    deadline=deadline,
                    assigned_to=assigned_to_id
                )
                
                db_task = DBService.create_task(db, task_in)
                result["success"] = True
                result["message"] = f"Task '{title}' created successfully (ID: {db_task.id})." + (f" Assigned to {assignee_name}." if assigned_to_id else "")
                result["data"] = {
                    "id": db_task.id,
                    "title": db_task.title,
                    "priority": db_task.priority,
                    "status": db_task.status,
                    "deadline": db_task.deadline.isoformat() if db_task.deadline else None,
                    "assignee": assignee_name if assigned_to_id else None
                }
                
            elif action == "update_task":
                task_id = entities.get("task_id")
                task_title = entities.get("title")
                
                db_task = None
                if task_id:
                    db_task = DBService.get_task(db, task_id)
                elif task_title:
                    tasks = DBService.get_tasks(db, search=task_title)
                    if tasks:
                        db_task = tasks[0]
                
                if not db_task:
                    result["message"] = f"Error: Task with ID/Title '{task_id or task_title}' not found."
                    return result
                
                # Setup updates
                update_fields = {}
                if "priority" in entities:
                    update_fields["priority"] = entities["priority"].lower()
                if "status" in entities:
                    update_fields["status"] = entities["status"].lower()
                if "deadline" in entities:
                    update_fields["deadline"] = parse_relative_date(entities["deadline"])
                if "assignee" in entities:
                    user = DBService.get_user_by_name(db, entities["assignee"])
                    if user:
                        update_fields["assigned_to"] = user.id
                    else:
                        result["message"] += f" Warning: Assignee '{entities['assignee']}' not found. Assigned_to field unchanged."
                
                updated_task = DBService.update_task(db, db_task.id, TaskUpdate(**update_fields))
                result["success"] = True
                result["message"] = f"Task '{updated_task.title}' (ID: {updated_task.id}) updated successfully."
                result["data"] = {
                    "id": updated_task.id,
                    "title": updated_task.title,
                    "priority": updated_task.priority,
                    "status": updated_task.status,
                    "deadline": updated_task.deadline.isoformat() if updated_task.deadline else None
                }
                
            elif action == "get_tasks":
                filters = entities.get("filters", {})
                status = filters.get("status")
                priority = filters.get("priority")
                assignee_name = filters.get("assignee")
                
                assigned_to_id = None
                if assignee_name:
                    if assignee_name.lower() == "currentuser":
                        # Seeding check or default to John
                        user = DBService.get_user_by_name(db, "John")
                    else:
                        user = DBService.get_user_by_name(db, assignee_name)
                    if user:
                        assigned_to_id = user.id
                
                tasks = DBService.get_tasks(
                    db,
                    status=status,
                    priority=priority,
                    assigned_to=assigned_to_id
                )
                
                task_list = []
                for t in tasks:
                    task_list.append({
                        "id": t.id,
                        "title": t.title,
                        "priority": t.priority,
                        "status": t.status,
                        "deadline": t.deadline.isoformat() if t.deadline else None,
                        "assignee": t.assignee.name if t.assignee else None
                    })
                
                result["success"] = True
                result["message"] = f"Found {len(task_list)} tasks matching search filters."
                result["data"] = task_list
                
            elif action == "complete_task":
                task_id = entities.get("task_id")
                task_title = entities.get("title")
                
                db_task = None
                if task_id:
                    db_task = DBService.get_task(db, task_id)
                elif task_title:
                    tasks = DBService.get_tasks(db, search=task_title)
                    if tasks:
                        db_task = tasks[0]
                        
                if not db_task:
                    result["message"] = f"Error: Task with ID/Title '{task_id or task_title}' not found."
                    return result
                
                completed_task = DBService.complete_task(db, db_task.id)
                result["success"] = True
                result["message"] = f"Task '{completed_task.title}' (ID: {completed_task.id}) marked as completed."
                result["data"] = {
                    "id": completed_task.id,
                    "title": completed_task.title,
                    "status": completed_task.status
                }
                
            elif action == "chat":
                # Regular conversation handler
                response_text = await LLMService.generate_text(
                    prompt=f"Respond naturally to: {intent.entities.get('chat_message', 'Hello')}",
                    system_prompt="You are a helpful AI coding assistant and task scheduler. Keep your answers short and friendly."
                )
                result["success"] = True
                result["message"] = response_text
                result["data"] = {"reply": response_text}
                
            else:
                result["message"] = "No matching task action could be determined."
                
            # Log agent activity
            DBService.log_agent_action(
                db, 
                agent="TaskManagementAgent", 
                input_data=str(entities), 
                output_data=result["message"]
            )
            
        except Exception as e:
            result["message"] = f"Error in TaskAgent execution: {str(e)}"
        finally:
            db.close()
            
        return result
