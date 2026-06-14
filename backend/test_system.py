import sys
import os
import json
import asyncio
from fastapi.testclient import TestClient

# Add workspace folder to path to resolve imports correctly
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.app.main import app
from backend.app.db.session import engine, Base, SessionLocal
from backend.app.services.db_service import DBService
from backend.app.models.db_models import Task, User

client = TestClient(app)

def test_rest_endpoints():
    print("--- Testing REST Endpoints ---")
    
    # 1. Fetch Users (seeded at startup)
    response = client.get("/api/users")
    assert response.status_code == 200
    users = response.json()
    print(f"Fetch Users: SUCCESS. Users found: {[u['name'] for u in users]}")
    
    # Find John Miller
    john_user = next((u for u in users if 'John' in u['name']), None)
    assert john_user is not None, "Seed data must contain user John Miller"
    
    # 2. Create Task via POST /tasks
    task_payload = {
        "title": "REST Test Task",
        "description": "Task created from REST automated test",
        "priority": "high",
        "status": "pending",
        "deadline": None,
        "assigned_to": john_user['id']
    }
    response = client.post("/api/tasks", json=task_payload)
    assert response.status_code == 200
    created_task = response.json()
    assert created_task["title"] == "REST Test Task"
    assert created_task["assigned_to"] == john_user['id']
    print(f"Create Task: SUCCESS. Task ID: {created_task['id']}")
    
    # 3. Get Tasks
    response = client.get("/api/tasks")
    assert response.status_code == 200
    tasks = response.json()
    assert len(tasks) >= 1
    print(f"Get Tasks List: SUCCESS. Total tasks: {len(tasks)}")
    
    # 4. Complete Task via POST /tasks/complete
    complete_payload = {
        "task_id": created_task["id"]
    }
    response = client.post("/api/tasks/complete", json=complete_payload)
    assert response.status_code == 200
    completed_task = response.json()
    assert completed_task["status"] == "completed"
    print(f"Complete Task: SUCCESS. Status updated to: {completed_task['status']}")
    
    # 5. Get Recommendations
    response = client.get("/api/recommendations")
    assert response.status_code == 200
    rec = response.json()
    assert "recommendation" in rec
    print("Get Recommendations: SUCCESS.")

def test_chat_multi_agent():
    print("\n--- Testing Chat Multi-Agent Interface ---")
    
    # Send natural language instruction to create task for Alice
    chat_payload = {
        "message": "Create a high priority task for Alice to build api documentation by Friday."
    }
    response = client.post("/api/chat", json=chat_payload)
    assert response.status_code == 200
    res_data = response.json()
    
    print("Orchestrator Final Response:\n", res_data["response"])
    
    # Verify agent logs are returned and trace is populated
    logs = res_data["agent_logs"]
    assert len(logs) > 0, "Agent logs trace should be populated"
    print("\nAgent Traces Executed:")
    for log in logs:
        print(f"- Agent: {log['agent']}")
        print(f"  Input:  {log['input']}")
        print(f"  Output: {log['output']}\n")
        
    # Query database directly to verify TaskManagementAgent inserted task
    db = SessionLocal()
    try:
        tasks = db.query(Task).filter(Task.title.like("%build api%")).all()
        assert len(tasks) > 0, "Task should exist in database"
        inserted_task = tasks[0]
        print(f"Direct DB Verification: SUCCESS. Task '{inserted_task.title}' found in DB (Priority: {inserted_task.priority}).")
    finally:
        db.close()

def test_google_chat_integration():
    print("\n--- Testing Google Chat App Integration ---")
    
    # 1. ADDED_TO_SPACE Event
    add_payload = {
        "type": "ADDED_TO_SPACE",
        "space": {"type": "DM"},
        "user": {"displayName": "John Miller"}
    }
    response = client.post("/api/google-chat", json=add_payload)
    assert response.status_code == 200
    res_data = response.json()
    assert "Hello John Miller" in res_data["text"]
    print("Google Chat ADDED_TO_SPACE test: SUCCESS.")
    
    # 2. MESSAGE Event
    msg_payload = {
        "type": "MESSAGE",
        "message": {
            "text": "@AI Task Manager Create a low priority task for Alice Smith to run security audits by Friday.",
            "sender": {"displayName": "John Miller"}
        }
    }
    response = client.post("/api/google-chat", json=msg_payload)
    assert response.status_code == 200
    res_data = response.json()
    print("Google Chat Message response:\n", res_data["text"])
    assert "created" in res_data["text"].lower() or "success" in res_data["text"].lower() or "security" in res_data["text"].lower()
    print("Google Chat MESSAGE test: SUCCESS.")

if __name__ == "__main__":
    try:
        test_rest_endpoints()
        test_chat_multi_agent()
        test_google_chat_integration()
        print("\n=== ALL SYSTEM TESTS PASSED SUCCESSFULLY! ===")
    except Exception as e:
        print(f"\n=== TEST RUN FAILED ===\nError: {e}")
        sys.exit(1)
