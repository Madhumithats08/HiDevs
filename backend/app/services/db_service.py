import datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_
from backend.app.models.db_models import User, Task, AgentLog
from backend.app.models.schemas import TaskCreate, TaskUpdate

class DBService:
    @staticmethod
    def get_user_by_id(db: Session, user_id: int):
        return db.query(User).filter(User.id == user_id).first()

    @staticmethod
    def get_user_by_name(db: Session, name: str):
        # Case insensitive lookup supporting partial matches
        return db.query(User).filter(or_(User.name.ilike(name), User.name.ilike(f"%{name}%"))).first()

    @staticmethod
    def get_user_by_email(db: Session, email: str):
        return db.query(User).filter(User.email == email).first()

    @staticmethod
    def create_user(db: Session, name: str, email: str):
        db_user = User(name=name, email=email)
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user

    @staticmethod
    def get_all_users(db: Session):
        return db.query(User).all()

    @staticmethod
    def seed_default_users(db: Session):
        default_users = [
            {"name": "John Miller", "email": "john.miller@example.com"},
            {"name": "Alice Smith", "email": "alice.smith@example.com"},
            {"name": "Robert Brown", "email": "robert.brown@example.com"},
            {"name": "Emily Davis", "email": "emily.davis@example.com"},
            {"name": "Sarah Jenkins", "email": "sarah.jenkins@example.com"},
            {"name": "Michael Chang", "email": "michael.chang@example.com"},
            {"name": "David Patel", "email": "david.patel@example.com"}
        ]
        seeded_users = []
        for user_data in default_users:
            existing = DBService.get_user_by_email(db, user_data["email"])
            if not existing:
                seeded_users.append(DBService.create_user(db, user_data["name"], user_data["email"]))
            else:
                seeded_users.append(existing)
        return seeded_users

    @staticmethod
    def seed_default_tasks(db: Session):
        if db.query(Task).count() > 0:
            return
            
        users = {u.name: u.id for u in db.query(User).all()}
        now = datetime.datetime.utcnow()
        import datetime as dt_module
        
        main_tasks = [
            {
                "title": "Deploy frontend to production",
                "description": "Deploy the compiled React frontend application to the production server and verify caching rules.",
                "priority": "high",
                "status": "overdue",
                "deadline": now - dt_module.timedelta(days=1),
                "assigned_to": users.get("John Miller")
            },
            {
                "title": "CRM system migration",
                "description": "Migrate client relationship management database tables to the new schema and run data parity checks.",
                "priority": "medium",
                "status": "in_progress",
                "deadline": now + dt_module.timedelta(days=2),
                "assigned_to": users.get("Alice Smith")
            },
            {
                "title": "Write API documentation",
                "description": "Generate OpenAPI specs and write endpoint details for all multi-agent FastAPI services.",
                "priority": "low",
                "status": "pending",
                "deadline": now + dt_module.timedelta(days=4),
                "assigned_to": users.get("Robert Brown")
            },
            {
                "title": "Team meeting with clients",
                "description": "Discuss project milestones, deliverable status updates, and gather feedback on AI agent capabilities.",
                "priority": "medium",
                "status": "completed",
                "deadline": now - dt_module.timedelta(days=7),
                "assigned_to": users.get("John Miller")
            },
            {
                "title": "Database performance review",
                "description": "Run EXPLAIN query analysis on slow routes, add indexes where needed, and tune SQLite cache size.",
                "priority": "high",
                "status": "overdue",
                "deadline": now - dt_module.timedelta(days=2),
                "assigned_to": users.get("Emily Davis")
            }
        ]
        
        for t in main_tasks:
            db_task = Task(
                title=t["title"],
                description=t["description"],
                priority=t["priority"],
                status=t["status"],
                deadline=t["deadline"],
                assigned_to=t["assigned_to"],
                created_at=now - dt_module.timedelta(days=10)
            )
            db.add(db_task)
            
        completed_titles = [
            ("Refactor multi-agent orchestrator", "John Miller", "high"),
            ("Optimize prompt templates", "Emily Davis", "medium"),
            ("Design dashboard layout", "Sarah Jenkins", "low"),
            ("Run integration tests", "Michael Chang", "medium"),
            ("Setup developer env", "John Miller", "low"),
            ("Analyze requirements", "Alice Smith", "high"),
            ("Initialize git repo", "Robert Brown", "low"),
            ("Configure SQLite DB", "David Patel", "medium"),
            ("Setup linting rules", "Sarah Jenkins", "low"),
            ("Write unit tests", "Robert Brown", "medium"),
            ("Deploy staging build", "John Miller", "high")
        ]
        for title, name, prio in completed_titles:
            db_task = Task(
                title=title,
                description=f"Completed task: {title}",
                priority=prio,
                status="completed",
                deadline=now - dt_module.timedelta(days=5),
                assigned_to=users.get(name),
                created_at=now - dt_module.timedelta(days=15)
            )
            db.add(db_task)
            
        pending_titles = [
            ("Implement security audit logs", "Alice Smith", "medium", now + dt_module.timedelta(days=15)),
            ("Configure backup cron jobs", "David Patel", "low", now + dt_module.timedelta(days=20)),
            ("Setup Sentry error tracking", "John Miller", "high", now + dt_module.timedelta(days=10)),
            ("Performance stress test", "Michael Chang", "high", now + dt_module.timedelta(days=12)),
            ("Create user feedback form", "Sarah Jenkins", "low", None),
            ("Write user onboarding guide", "Robert Brown", "low", None),
            ("API key rotation service", "John Miller", "medium", now + dt_module.timedelta(days=30)),
            ("Setup SSL certificates", "Emily Davis", "high", now + dt_module.timedelta(days=8))
        ]
        for title, name, prio, deadline in pending_titles:
            db_task = Task(
                title=title,
                description=f"Pending task: {title}",
                priority=prio,
                status="pending",
                deadline=deadline,
                assigned_to=users.get(name),
                created_at=now - dt_module.timedelta(days=2)
            )
            db.add(db_task)
            
        db.commit()

    @staticmethod
    def create_task(db: Session, task_in: TaskCreate):
        status = task_in.status
        if task_in.deadline and task_in.deadline < datetime.datetime.utcnow() and status in ["pending", "open", "in_progress"]:
            status = "overdue"
            
        db_task = Task(
            title=task_in.title,
            description=task_in.description,
            priority=task_in.priority,
            status=status,
            deadline=task_in.deadline,
            assigned_to=task_in.assigned_to,
            created_at=datetime.datetime.utcnow()
        )
        db.add(db_task)
        db.commit()
        db.refresh(db_task)
        return db_task

    @staticmethod
    def update_task(db: Session, task_id: int, task_in: TaskUpdate):
        db_task = db.query(Task).filter(Task.id == task_id).first()
        if not db_task:
            return None
        
        update_data = task_in.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_task, key, value)
            
        if db_task.deadline and db_task.deadline < datetime.datetime.utcnow() and db_task.status in ["pending", "open", "in_progress"]:
            db_task.status = "overdue"
            
        db.commit()
        db.refresh(db_task)
        return db_task

    @staticmethod
    def get_task(db: Session, task_id: int):
        return db.query(Task).filter(Task.id == task_id).first()

    @staticmethod
    def get_tasks(db: Session, status: str = None, priority: str = None, assigned_to: int = None, search: str = None):
        query = db.query(Task)
        
        now = datetime.datetime.utcnow()
        overdue_tasks = db.query(Task).filter(Task.status.in_(["pending", "open", "in_progress"]), Task.deadline < now).all()
        if overdue_tasks:
            for ot in overdue_tasks:
                ot.status = "overdue"
            db.commit()

        if status:
            query = query.filter(Task.status == status)
        if priority:
            query = query.filter(Task.priority == priority)
        if assigned_to:
            query = query.filter(Task.assigned_to == assigned_to)
        if search:
            query = query.filter(
                or_(
                    Task.title.ilike(f"%{search}%"),
                    Task.description.ilike(f"%{search}%")
                )
            )
        return query.all()

    @staticmethod
    def complete_task(db: Session, task_id: int):
        db_task = db.query(Task).filter(Task.id == task_id).first()
        if not db_task:
            return None
        db_task.status = "completed"
        db.commit()
        db.refresh(db_task)
        return db_task

    @staticmethod
    def get_overdue_tasks(db: Session):
        now = datetime.datetime.utcnow()
        overdue_tasks = db.query(Task).filter(Task.status.in_(["pending", "open", "in_progress"]), Task.deadline < now).all()
        if overdue_tasks:
            for ot in overdue_tasks:
                ot.status = "overdue"
            db.commit()
            
        return db.query(Task).filter(Task.status == "overdue").all()

    @staticmethod
    def log_agent_action(db: Session, agent: str, input_data: str, output_data: str):
        log = AgentLog(agent=agent, input=input_data, output=output_data, created_at=datetime.datetime.utcnow())
        db.add(log)
        db.commit()
        db.refresh(log)
        return log

    @staticmethod
    def get_agent_logs(db: Session, limit: int = 50):
        return db.query(AgentLog).order_by(AgentLog.created_at.desc()).limit(limit).all()
