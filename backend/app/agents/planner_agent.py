from backend.app.services.llm_service import LLMService
from backend.app.models.schemas import ExecutionPlan, StructuredIntent

PLANNER_SYSTEM_PROMPT = """You are the Planner Agent in a Multi-Agent AI Task Management System.
Your job is to read the user request and the detected intent, decide the workflow, and output an execution plan.

The system has the following workflow execution nodes:
1. review_request: Runs the Review Agent to validate parameters.
2. execute_task_management: Runs the Task Management Agent to perform database operations.
3. execute_recommendation: Runs the Recommendation Agent to generate focus lists.
4. execute_scheduler: Runs the Scheduler Agent to perform summaries/alerts.
5. review_output: Runs the Review Agent to validate result outputs.

Based on the action, formulate the steps:
- For create_task, update_task, complete_task, get_tasks:
  steps: ["review_request", "execute_task_management", "review_output"]
- For recommendation:
  steps: ["execute_recommendation", "review_output"]
- For scheduler:
  steps: ["execute_scheduler", "review_output"]
- For chat or unknown:
  steps: ["review_request", "execute_task_management", "review_output"]

Provide output strictly in the requested JSON structure.
"""

class PlannerAgent:
    @staticmethod
    async def run(user_request: str, intent: StructuredIntent) -> ExecutionPlan:
        prompt = f"User Request: {user_request}\nDetected Intent Action: {intent.action}\nDetected Intent Entities: {intent.entities}"
        return await LLMService.generate_structured_output(
            prompt=prompt,
            system_prompt=PLANNER_SYSTEM_PROMPT,
            schema=ExecutionPlan
        )
