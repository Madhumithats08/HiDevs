# Multi-Agent AI Task Management System

A production-ready, hiring assignment implementation of a **Multi-Agent AI Task Management System** built with **FastAPI (Python)**, **SQLAlchemy (SQLite)**, **LangGraph (Stateful Multi-Agent Orchestration)**, and **React + Tailwind CSS** (Vite compile).

The system integrates with **Google Chat** (two-way conversational app endpoint) and features a floating AI agent assistant sidebar to convert natural language commands into structured database actions.

---

## 🗺️ System Architecture Diagram

Below is the system architecture diagram. You can also view it at [architecture_diagram.png](architecture_diagram.png).

![System Architecture](architecture_diagram.png)

### Architectural Thinking & Dave (Architecture Copilot) Evaluation
As part of the assignment, the system architecture was designed and evaluated using the **Dave Architecture Copilot**. Here are our architectural considerations and evaluations:

#### 1. What We Liked
- **Separation of Concerns**: Dave correctly separated the execution flow into an API layer (FastAPI), a logic orchestration layer (Agents Graph), and a persistence layer (SQLite).
- **Specialized Multi-Agent Graph**: Having dedicated nodes for distinct duties (Intent, Planner, Task CRUD, Recommendation, Scheduler, and Reviewer) prevents single-prompt LLM overload, reducing context size and API cost.
- **Stateful Management**: Using LangGraph states rather than simple stateless chains ensures loops and validation retries can be handled naturally.

#### 2. What We Changed / Added
- **Bidirectional Communication Gateway**: In addition to standard REST APIs, we added the `/api/google-chat` POST webhook endpoint. This processes raw event payloads from Google Chat Spaces and DMs, matches bot handles safely via case-insensitive regex, and routes conversational queries directly to the orchestrator.
- **Dual-Purpose Review Nodes**: The Review Agent is positioned both as an input validator (checking if users/assignees exist before querying) and an output checker (detecting duplicate tasks and execution failures).
- **Proactive Cron Engine**: We embedded `APScheduler` directly inside FastAPI to drive the Scheduler Agent autonomously. This checks for overdue deadlines, schedules daily focus tasks, and logs system recommendations.

#### 3. What Could Be Improved
- **Distributed Event Broker**: In a high-traffic production setup, synchronous FastAPI HTTP requests to LLM/LangGraph APIs could block. Introducing a message broker like Redis or RabbitMQ with celery workers would queue tasks asynchronously.
- **State Persistence**: For multi-turn Google Chat conversations, storing graph state in Redis or Postgres (using LangGraph's SqliteSaver/PostgresSaver) instead of in-memory dictionaries would persist chat history across server restarts.

---

## ⚙️ Core Technical Specifications

### 1. Specialized Agent Interactions (LangGraph)
The LangGraph orchestrator passes a state object `{"user_request": str, "intent": dict, "plan": list, "execution_output": dict, "review_status": str, "review_notes": list, "agent_logs": list, "final_response": str}` through exactly six agents:
- **Intent Agent**: Uses Groq/Gemini/OpenAI (with regex-based regex fallback) to extract the action type and key entities.
- **Planner Agent**: Formulates a dynamic execution sequence (e.g. `['review_request', 'execute_task_management', 'review_output']`).
- **Review Agent (Input)**: Validates assignee existence and task details. If invalid, routes back to the user with corrections.
- **Task Management Agent**: Interacts with the repository layer (`DBService`) to create, update, or fetch tasks.
- **Review Agent (Output)**: Validates database results (e.g. checks if a duplicate task title exists).
- **Recommendation Agent**: Synthesizes focus actions (e.g. priority bottlenecks).
- **Scheduler Agent**: Marks overdue items, schedules daily reminders, and logs summaries.

### 2. Communication & Data Flow
```mermaid
sequenceDiagram
    participant User as Chat Client (Google Chat / UI)
    participant API as FastAPI Router
    participant Orchestrator as LangGraph Orchestrator
    participant Agents as Agent Graph Nodes
    participant DB as SQLite Database
    
    User->>API: POST /api/chat OR /api/google-chat (User Prompt)
    API->>Orchestrator: Invoke Graph State
    Orchestrator->>Agents: Route (Intent -> Planner -> Review -> Task)
    Agents->>DB: CRUD Queries (SQLAlchemy)
    DB-->>Agents: Return database records
    Agents->>Orchestrator: Collate final response & execution traces
    Orchestrator-->>API: Graph completion state
    API-->>User: JSON Response (Markdown Reply + Logs)
```

---

## 🚀 Setup & Execution Guide

### Prerequisites
- Python 3.10+
- Node.js v20.13.1+ (optional, for frontend recompiling)

### Installation
1. Install backend dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Configure LLM API keys in the `.env` file at the root:
   ```env
   GROQ_API_KEY=your-groq-key
   GEMINI_API_KEY=your-gemini-key
   OPENAI_API_KEY=your-openai-key
   DATABASE_URL=sqlite:///./tasks.db
   ```
   *Note: If no API keys are configured, the system uses a custom regex/keyword-based fallback parser to ensure out-of-the-box local execution.*

### Running the Server
Start the FastAPI backend server:
```bash
python -m uvicorn backend.app.main:app --reload --port 8000
```
- The React Frontend is compiled and served directly at **`http://localhost:8000`**.
- The API interactive docs are at **`http://localhost:8000/docs`**.

### Recompiling the React Frontend (Optional)
If you modify `frontend/dashboard/src/App.jsx`, prepend the MSBuild Node environment variable and rebuild:
```powershell
$env:Path += ";C:\Program Files\Microsoft Visual Studio\2022\Community\MSBuild\Microsoft\VisualStudio\NodeJs"
cd frontend/dashboard
npm run build
```

---

## 🛠️ API & Integration Endpoints

### 1. **`POST /api/google-chat`**
- **Purpose**: Integrates FastAPI directly with Google Chat Apps.
- **Payload Format**: Google Chat Event JSON.
- **Response Format**: `{"text": "Markdown reply string"}`.
- **Configuration**: Expose your dev server using `ngrok` (`ngrok http 8000`) and paste the HTTPS endpoint URL `https://<your-ngrok-subdomain>.ngrok-free.app/api/google-chat` into your Google Cloud Console Chat App Configuration under "App URL".

### 2. **`POST /api/chat`**
- **Purpose**: Handles messages from the React Dashboard.
- **Payload**: `{"message": "string"}`.
- **Returns**: `{"response": "string", "agent_logs": [...]}`.

### 3. **`GET /api/tasks`**
- **Purpose**: Query, search, and filter database tasks.
- **Parameters**: `status`, `priority`, `assigned_to`, `search`.

### 4. **`GET /api/recommendations`**
- **Purpose**: Generates focus suggestions from the Recommendation Agent.

---

## 🧪 Automated Testing
Run the automated system tests to verify all REST endpoints, DB seeding, multi-agent orchestrator, and Google Chat message handlers:
```bash
python backend/test_system.py
```
