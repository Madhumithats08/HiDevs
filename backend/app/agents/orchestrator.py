from typing import TypedDict, List, Dict, Any, Optional
from langgraph.graph import StateGraph, END
from backend.app.agents.intent_agent import IntentAgent
from backend.app.agents.planner_agent import PlannerAgent
from backend.app.agents.task_agent import TaskAgent
from backend.app.agents.recommendation_agent import RecommendationAgent
from backend.app.agents.scheduler_agent import SchedulerAgent
from backend.app.agents.review_agent import ReviewAgent
from backend.app.models.schemas import StructuredIntent, ExecutionPlan

class AgentState(TypedDict):
    user_request: str
    intent: Optional[StructuredIntent]
    plan: Optional[ExecutionPlan]
    execution_output: Optional[dict]
    review_status: str  # "valid", "invalid", "warning"
    review_notes: List[str]
    agent_logs: List[Dict[str, Any]]
    final_response: str

# Node Functions
async def intent_node(state: AgentState) -> dict:
    intent = await IntentAgent.run(state["user_request"])
    log = {
        "agent": "IntentAgent",
        "input": state["user_request"],
        "output": f"Action: {intent.action}, Entities: {intent.entities}"
    }
    return {
        "intent": intent,
        "agent_logs": state.get("agent_logs", []) + [log]
    }

async def planner_node(state: AgentState) -> dict:
    intent = state["intent"]
    plan = await PlannerAgent.run(state["user_request"], intent)
    log = {
        "agent": "PlannerAgent",
        "input": f"Intent Action: {intent.action}",
        "output": f"Steps: {plan.steps}, Reasoning: {plan.reasoning}"
    }
    return {
        "plan": plan,
        "agent_logs": state.get("agent_logs", []) + [log]
    }

async def review_request_node(state: AgentState) -> dict:
    intent = state["intent"]
    val_result = ReviewAgent.validate_request(intent)
    
    plan = state["plan"]
    current_step = plan.current_step + 1
    
    # If invalid request, abort remaining execution and jump straight to review_output
    if not val_result["valid"]:
        current_step = len(plan.steps) - 1  # Point to the last step (review_output)
        execution_output = {"success": False, "message": "\n".join(val_result["notes"]), "data": None}
    else:
        execution_output = state.get("execution_output")
        
    log = {
        "agent": "ReviewAgent",
        "input": f"Validate Input: {intent.action}",
        "output": f"Valid: {val_result['valid']}, Notes: {val_result['notes']}"
    }
    
    new_plan = ExecutionPlan(steps=plan.steps, current_step=current_step, reasoning=plan.reasoning)
    
    return {
        "review_status": "valid" if val_result["valid"] else "invalid",
        "review_notes": state.get("review_notes", []) + val_result["notes"],
        "plan": new_plan,
        "execution_output": execution_output,
        "agent_logs": state.get("agent_logs", []) + [log]
    }

async def execute_task_management_node(state: AgentState) -> dict:
    intent = state["intent"]
    exec_result = await TaskAgent.execute(intent)
    
    plan = state["plan"]
    new_plan = ExecutionPlan(steps=plan.steps, current_step=plan.current_step + 1, reasoning=plan.reasoning)
    
    log = {
        "agent": "TaskManagementAgent",
        "input": f"Execute DB Action: {intent.action}",
        "output": exec_result.get("message", "Completed database operation")
    }
    
    return {
        "execution_output": exec_result,
        "plan": new_plan,
        "agent_logs": state.get("agent_logs", []) + [log]
    }

async def execute_recommendation_node(state: AgentState) -> dict:
    exec_result = await RecommendationAgent.generate()
    
    plan = state["plan"]
    new_plan = ExecutionPlan(steps=plan.steps, current_step=plan.current_step + 1, reasoning=plan.reasoning)
    
    log = {
        "agent": "RecommendationAgent",
        "input": "Generate recommendation report",
        "output": exec_result.get("message", "Generated focus suggestions")
    }
    
    return {
        "execution_output": exec_result,
        "plan": new_plan,
        "agent_logs": state.get("agent_logs", []) + [log]
    }

async def execute_scheduler_node(state: AgentState) -> dict:
    summary = await SchedulerAgent.execute_all()
    exec_result = {"success": True, "message": summary, "data": summary}
    
    plan = state["plan"]
    new_plan = ExecutionPlan(steps=plan.steps, current_step=plan.current_step + 1, reasoning=plan.reasoning)
    
    log = {
        "agent": "SchedulerAgent",
        "input": "Run background checks",
        "output": "Completed daily planner and overdue follow-up check"
    }
    
    return {
        "execution_output": exec_result,
        "plan": new_plan,
        "agent_logs": state.get("agent_logs", []) + [log]
    }

async def review_output_node(state: AgentState) -> dict:
    intent = state["intent"]
    exec_result = state["execution_output"]
    
    val_result = ReviewAgent.validate_output(exec_result, intent)
    
    plan = state["plan"]
    new_plan = ExecutionPlan(steps=plan.steps, current_step=plan.current_step + 1, reasoning=plan.reasoning)
    
    output_message = exec_result.get("message", "") if exec_result else "No execution output found."
    all_notes = state.get("review_notes", []) + val_result["notes"]
    
    final_response_parts = []
    if all_notes:
        final_response_parts.append("### Review Agent Validation:")
        for note in all_notes:
            final_response_parts.append(f"- {note}")
        final_response_parts.append("\n### Result Summary:")
        
    final_response_parts.append(output_message)
    final_response = "\n".join(final_response_parts)
    
    log = {
        "agent": "ReviewAgent",
        "input": "Validate Output Results",
        "output": f"Valid: {val_result['valid']}, Notes: {val_result['notes']}"
    }
    
    return {
        "review_notes": all_notes,
        "final_response": final_response,
        "plan": new_plan,
        "agent_logs": state.get("agent_logs", []) + [log]
    }

# Router logic
def router(state: AgentState) -> str:
    plan = state.get("plan")
    if not plan or plan.current_step >= len(plan.steps):
        return "end"
        
    next_step = plan.steps[plan.current_step]
    return next_step

# Build Graph
builder = StateGraph(AgentState)
builder.add_node("intent", intent_node)
builder.add_node("planner", planner_node)
builder.add_node("review_request", review_request_node)
builder.add_node("execute_task_management", execute_task_management_node)
builder.add_node("execute_recommendation", execute_recommendation_node)
builder.add_node("execute_scheduler", execute_scheduler_node)
builder.add_node("review_output", review_output_node)

builder.set_entry_point("intent")
builder.add_edge("intent", "planner")

# Conditional edges from nodes
builder.add_conditional_edges(
    "planner",
    router,
    {
        "review_request": "review_request",
        "execute_task_management": "execute_task_management",
        "execute_recommendation": "execute_recommendation",
        "execute_scheduler": "execute_scheduler",
        "review_output": "review_output",
        "end": END
    }
)
builder.add_conditional_edges(
    "review_request",
    router,
    {
        "review_request": "review_request",
        "execute_task_management": "execute_task_management",
        "execute_recommendation": "execute_recommendation",
        "execute_scheduler": "execute_scheduler",
        "review_output": "review_output",
        "end": END
    }
)
builder.add_conditional_edges(
    "execute_task_management",
    router,
    {
        "review_output": "review_output",
        "end": END
    }
)
builder.add_conditional_edges(
    "execute_recommendation",
    router,
    {
        "review_output": "review_output",
        "end": END
    }
)
builder.add_conditional_edges(
    "execute_scheduler",
    router,
    {
        "review_output": "review_output",
        "end": END
    }
)
builder.add_conditional_edges(
    "review_output",
    router,
    {
        "end": END
    }
)

orchestrator_graph = builder.compile()
