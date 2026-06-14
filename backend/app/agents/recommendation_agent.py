from sqlalchemy.orm import Session
from backend.app.db.session import SessionLocal
from backend.app.services.db_service import DBService
from backend.app.services.llm_service import LLMService

class RecommendationAgent:
    @staticmethod
    async def generate() -> dict:
        db = SessionLocal()
        try:
            tasks = DBService.get_tasks(db)
            
            # Format task data as text for the LLM
            task_lines = []
            for t in tasks:
                assignee_name = t.assignee.name if t.assignee else "Unassigned"
                deadline_str = t.deadline.strftime("%Y-%m-%d") if t.deadline else "None"
                task_lines.append(f"- ID: {t.id} | Title: {t.title} | Status: {t.status} | Priority: {t.priority} | Due: {deadline_str} | Assigned: {assignee_name}")
            
            task_context = "\n".join(task_lines) if task_lines else "No tasks currently registered."
            
            prompt = f"Tasks context:\n{task_context}\n\nBased on the above task data, provide a structured list of recommendations for the team: what high priority or overdue tasks should be focused on immediately today, and if there are workload bottlenecks."
            
            system_prompt = """You are the Recommendation Agent in a Multi-Agent Task Management System.
Analyze the task list provided by the user. Give a professional recommendation report:
1. Urgent Priorities: Identify overdue or upcoming high priority tasks.
2. Focus for Today: Suggest 2-3 specific tasks that should be prioritized.
3. Workload Balance: Mention if anyone is overloaded or if there are unassigned tasks.

Keep the response under 200 words, formatted using clean markdown."""
            
            # Local fallback generation
            import os
            from backend.app.config import settings
            groq_key = settings.GROQ_API_KEY or os.environ.get("GROQ_API_KEY")
            gemini_key = settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY")
            openai_key = settings.OPENAI_API_KEY or os.environ.get("OPENAI_API_KEY")
            
            if not (groq_key or gemini_key or openai_key):
                # Fallback rule-based recommendation
                overdue = [t for t in tasks if t.status == "overdue"]
                high_pending = [t for t in tasks if t.status == "pending" and t.priority == "high"]
                unassigned = [t for t in tasks if not t.assigned_to]
                
                rec = "### Urgent Priorities\n"
                if overdue:
                    for ot in overdue:
                        rec += f"- **Overdue**: {ot.title} (ID: {ot.id}) needs immediate completion!\n"
                elif high_pending:
                    for ht in high_pending:
                        rec += f"- **High Priority**: {ht.title} (ID: {ht.id}) needs attention.\n"
                else:
                    rec += "- No pressing overdue or high-priority items at the moment.\n"
                    
                rec += "\n### Focus for Today\n"
                today_focus = [t for t in tasks if t.status == "pending"][:3]
                if today_focus:
                    for tf in today_focus:
                        assignee = tf.assignee.name if tf.assignee else "Unassigned"
                        rec += f"- **{tf.title}** (ID: {tf.id}) - assigned to {assignee}\n"
                else:
                    rec += "- Create new tasks to start organizing your schedule.\n"
                    
                rec += "\n### Workload Balance\n"
                if unassigned:
                    rec += f"- There are {len(unassigned)} unassigned tasks. Assign them to keep tasks moving."
                else:
                    rec += f"- All tasks are assigned. Workload is balanced."
                    
                recommendations_text = rec
            else:
                recommendations_text = await LLMService.generate_text(prompt=prompt, system_prompt=system_prompt)
                
            # Log the action
            DBService.log_agent_action(
                db, 
                agent="RecommendationAgent", 
                input_data=f"Generate recommendations for {len(tasks)} tasks", 
                output_data=recommendations_text
            )
            
            return {
                "success": True,
                "message": recommendations_text,
                "data": recommendations_text
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Error in RecommendationAgent execution: {str(e)}",
                "data": None
            }
        finally:
            db.close()
