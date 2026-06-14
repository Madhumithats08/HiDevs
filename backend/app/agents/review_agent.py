from sqlalchemy.orm import Session
from backend.app.db.session import SessionLocal
from backend.app.services.db_service import DBService
from backend.app.models.schemas import StructuredIntent

class ReviewAgent:
    @staticmethod
    def validate_request(intent: StructuredIntent) -> dict:
        db = SessionLocal()
        action = intent.action
        entities = intent.entities
        
        result = {"valid": True, "notes": []}
        try:
            if action == "create_task":
                title = entities.get("title")
                if not title or str(title).strip() == "":
                    result["valid"] = False
                    result["notes"].append("Validation Error: Task title is missing.")
                
                assignee = entities.get("assignee")
                if assignee:
                    user = DBService.get_user_by_name(db, assignee)
                    if not user:
                        result["notes"].append(f"Validation Warning: Assignee '{assignee}' does not exist in the database. The task will be unassigned.")
                        
                priority = entities.get("priority")
                if priority and priority.lower() not in ["low", "medium", "high"]:
                    result["notes"].append(f"Validation Note: Invalid priority '{priority}' specified. Defaulting to 'medium'.")
                    
            elif action in ["update_task", "complete_task"]:
                task_id = entities.get("task_id")
                title = entities.get("title")
                if not task_id and not title:
                    result["valid"] = False
                    result["notes"].append("Validation Error: Must provide either task_id or title to identify target task.")
                elif task_id:
                    task = DBService.get_task(db, int(task_id))
                    if not task:
                        result["valid"] = False
                        result["notes"].append(f"Validation Error: Task with ID {task_id} not found in database.")
                        
            elif action == "get_tasks":
                filters = entities.get("filters", {})
                assignee = filters.get("assignee")
                if assignee and assignee.lower() != "currentuser":
                    user = DBService.get_user_by_name(db, assignee)
                    if not user:
                        result["notes"].append(f"Validation Warning: Filter assignee '{assignee}' does not exist.")
        finally:
            db.close()
            
        return result

    @staticmethod
    def validate_output(execution_result: dict, intent: StructuredIntent) -> dict:
        db = SessionLocal()
        result = {"valid": True, "notes": []}
        
        try:
            if not execution_result or not execution_result.get("success", False):
                result["valid"] = False
                result["notes"].append(f"Execution Error: {execution_result.get('message', 'No output message generated')}")
                return result
                
            if intent.action == "create_task" and execution_result.get("data"):
                task_data = execution_result["data"]
                title = task_data.get("title")
                
                matches = DBService.get_tasks(db, search=title)
                if len(matches) > 1:
                    result["notes"].append(f"Review Note: Multiple tasks exist with title '{title}'. Potential duplication detected.")
        finally:
            db.close()
            
        return result
