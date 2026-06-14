import datetime
from sqlalchemy.orm import Session
from backend.app.db.session import SessionLocal
from backend.app.services.db_service import DBService

class SchedulerAgent:
    @staticmethod
    async def run_daily_planning() -> str:
        db = SessionLocal()
        try:
            tasks = DBService.get_tasks(db, status="pending")
            summary_lines = ["### Daily Plan Summary\n"]
            if not tasks:
                summary_lines.append("No pending tasks today. Enjoy your day!")
            else:
                summary_lines.append(f"There are {len(tasks)} pending tasks currently on the board.\n")
                for t in tasks:
                    assignee_name = t.assignee.name if t.assignee else "Unassigned"
                    deadline_str = t.deadline.strftime("%Y-%m-%d") if t.deadline else "No deadline"
                    summary_lines.append(f"- **{t.title}** (Priority: {t.priority}) - assigned to {assignee_name}, due {deadline_str}")
            
            summary = "\n".join(summary_lines)
            DBService.log_agent_action(db, "SchedulerAgent", "Trigger Daily Planning Check", summary)
            return summary
        finally:
            db.close()

    @staticmethod
    async def run_task_prioritization() -> str:
        db = SessionLocal()
        try:
            tasks = DBService.get_tasks(db, status="pending", priority="high")
            summary_lines = ["### High Priority Task Alerts\n"]
            if not tasks:
                summary_lines.append("No urgent high-priority tasks pending.")
            else:
                summary_lines.append(f"Found {len(tasks)} high-priority tasks that need focus:\n")
                for t in tasks:
                    assignee_name = t.assignee.name if t.assignee else "Unassigned"
                    deadline_str = t.deadline.strftime("%Y-%m-%d") if t.deadline else "No deadline"
                    summary_lines.append(f"- **{t.title}** (ID: {t.id}) - assigned to {assignee_name}, due: {deadline_str}")
            
            summary = "\n".join(summary_lines)
            DBService.log_agent_action(db, "SchedulerAgent", "Trigger Task Prioritization Check", summary)
            return summary
        finally:
            db.close()

    @staticmethod
    async def run_reminder_generation() -> str:
        db = SessionLocal()
        try:
            now = datetime.datetime.utcnow()
            tomorrow = now + datetime.timedelta(days=1)
            tasks = DBService.get_tasks(db, status="pending")
            
            upcoming_tasks = [t for t in tasks if t.deadline and now <= t.deadline <= tomorrow]
            
            summary_lines = ["### Upcoming Task Reminders (Due within 24h)\n"]
            if not upcoming_tasks:
                summary_lines.append("No tasks due within the next 24 hours.")
            else:
                for t in upcoming_tasks:
                    assignee_name = t.assignee.name if t.assignee else "Unassigned"
                    summary_lines.append(f"- **{t.title}** (ID: {t.id}) is due on {t.deadline.strftime('%Y-%m-%d %H:%M')}! Assignee: {assignee_name}")
            
            summary = "\n".join(summary_lines)
            DBService.log_agent_action(db, "SchedulerAgent", "Trigger Reminder Generation Check", summary)
            return summary
        finally:
            db.close()

    @staticmethod
    async def run_overdue_followup() -> str:
        db = SessionLocal()
        try:
            overdue_tasks = DBService.get_overdue_tasks(db)
            
            summary_lines = ["### Overdue Task Follow-ups\n"]
            if not overdue_tasks:
                summary_lines.append("No overdue tasks found.")
            else:
                summary_lines.append(f"ALERT: The following {len(overdue_tasks)} tasks are past their deadline:\n")
                for t in overdue_tasks:
                    assignee_name = t.assignee.name if t.assignee else "Unassigned"
                    deadline_str = t.deadline.strftime("%Y-%m-%d") if t.deadline else "No deadline"
                    summary_lines.append(f"- **{t.title}** (ID: {t.id}) - assigned to {assignee_name}, deadline was {deadline_str}")
            
            summary = "\n".join(summary_lines)
            DBService.log_agent_action(db, "SchedulerAgent", "Trigger Overdue Follow-up Check", summary)
            return summary
        finally:
            db.close()

    @classmethod
    async def execute_all(cls) -> str:
        p1 = await cls.run_daily_planning()
        p2 = await cls.run_task_prioritization()
        p3 = await cls.run_reminder_generation()
        p4 = await cls.run_overdue_followup()
        
        return f"{p1}\n\n{p2}\n\n{p3}\n\n{p4}"
