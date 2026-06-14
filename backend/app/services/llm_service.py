import json
import re
from typing import Optional, Dict, Any, Type, TypeVar
from pydantic import BaseModel
from backend.app.config import settings

T = TypeVar('T', bound=BaseModel)

class LLMService:
    @staticmethod
    def clean_json_string(text: str) -> str:
        # Strip markdown json code block fences if present
        text = text.strip()
        match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return text

    @staticmethod
    def call_rule_based_fallback(prompt: str, system_prompt: str, schema: Type[T]) -> T:
        """
        Rule-based parser fallback when no API keys are present.
        Uses regex and keyword matching to parse intents and generate plans.
        """
        prompt_lower = prompt.lower()
        
        if schema.__name__ == "StructuredIntent":
            action = "chat"
            entities = {}
            
            # Match action: create_task
            if any(w in prompt_lower for w in ["create", "add", "new task", "assign"]):
                action = "create_task"
                
                # Extract priority
                priority = "medium"
                if "high" in prompt_lower:
                    priority = "high"
                elif "low" in prompt_lower:
                    priority = "low"
                entities["priority"] = priority
                
                # Extract assignee: e.g. "for Alice", "to Alice", "assign to Alice", "for John", etc.
                assignee = None
                assignee_match = re.search(r"(?:for|assign to|assigned to|to)\s+([A-Z][a-z]+)", prompt)
                if assignee_match:
                    val = assignee_match.group(1).strip()
                    if val.lower() not in ["task", "high", "medium", "low", "today", "tomorrow", "friday", "monday", "tuesday", "wednesday", "thursday", "saturday", "sunday"]:
                        assignee = val
                        entities["assignee"] = assignee
                
                # Extract deadline: e.g. "by Friday", "by tomorrow", etc.
                deadline = None
                deadline_match = re.search(r"by\s+([A-Za-z0-9\-]+)", prompt, re.IGNORECASE)
                if deadline_match:
                    deadline = deadline_match.group(1).strip()
                    entities["deadline"] = deadline
                elif "today" in prompt_lower:
                    entities["deadline"] = "today"
                elif "tomorrow" in prompt_lower:
                    entities["deadline"] = "tomorrow"
                elif "friday" in prompt_lower:
                    entities["deadline"] = "Friday"
                
                # Extract Title
                title = prompt
                # Remove prefixes like "create high priority task for Alice to"
                title = re.sub(r"^(?:create|add)(?:\s+a)?(?:\s+(?:high|medium|low))?(?:\s+priority)?(?:\s+task)?(?:\s+(?:for|assigned to|to)\s+[A-Za-z]+)?(?:\s+to)?\s+", "", title, flags=re.IGNORECASE)
                # Remove deadline suffixes
                title = re.sub(r"\s+by\s+([A-Za-z0-9\-]+).*$", "", title, flags=re.IGNORECASE)
                title = re.sub(r"\s+(?:today|tomorrow|friday|monday|tuesday|wednesday|thursday|saturday|sunday).*$", "", title, flags=re.IGNORECASE)
                title = title.strip().rstrip(".")
                if not title:
                    title = "New Task"
                entities["title"] = title
                
            # Match action: complete_task
            elif any(w in prompt_lower for w in ["complete", "mark completed", "done", "finish"]):
                action = "complete_task"
                id_match = re.search(r"(?:task|id)\s+(\d+)", prompt, re.IGNORECASE)
                if id_match:
                    entities["task_id"] = int(id_match.group(1))
                else:
                    title = prompt
                    title = re.sub(r"^(?:complete|mark completed|mark|done|finish)\s+", "", title, flags=re.IGNORECASE)
                    title = re.sub(r"\s+completed$", "", title, flags=re.IGNORECASE)
                    entities["title"] = title.strip().rstrip(".")

            # Match action: update_task
            elif any(w in prompt_lower for w in ["update", "change", "modify", "edit"]):
                action = "update_task"
                id_match = re.search(r"(?:task|id)\s+(\d+)", prompt, re.IGNORECASE)
                if id_match:
                    entities["task_id"] = int(id_match.group(1))
                
                if "high" in prompt_lower:
                    entities["priority"] = "high"
                elif "medium" in prompt_lower:
                    entities["priority"] = "medium"
                elif "low" in prompt_lower:
                    entities["priority"] = "low"
                
                status_match = re.search(r"status\s+to\s+(\w+)", prompt_lower)
                if status_match:
                    entities["status"] = status_match.group(1)
                elif "complete" in prompt_lower:
                    entities["status"] = "completed"
                    
                deadline_match = re.search(r"by\s+([A-Za-z0-9\s]+)$", prompt, re.IGNORECASE)
                if deadline_match:
                    entities["deadline"] = deadline_match.group(1).strip()
                    
            # Match action: get_tasks
            elif any(w in prompt_lower for w in ["show", "list", "get", "view", "find", "tasks", "pending", "overdue"]):
                action = "get_tasks"
                filters = {}
                if "pending" in prompt_lower:
                    filters["status"] = "pending"
                elif "completed" in prompt_lower or "complete" in prompt_lower:
                    filters["status"] = "completed"
                elif "overdue" in prompt_lower:
                    filters["status"] = "overdue"
                    
                if "high" in prompt_lower:
                    filters["priority"] = "high"
                elif "medium" in prompt_lower:
                    filters["priority"] = "medium"
                elif "low" in prompt_lower:
                    filters["priority"] = "low"
                
                assignee_match = re.search(r"(?:tasks for|tasks assigned to|for)\s+([A-Za-z]+)", prompt, re.IGNORECASE)
                if assignee_match:
                    filters["assignee"] = assignee_match.group(1).strip()
                elif "my tasks" in prompt_lower:
                    filters["assignee"] = "CurrentUser"
                    
                entities["filters"] = filters
                
            # Match action: recommendation
            elif any(w in prompt_lower for w in ["focus", "recommendation", "should i do", "prioritize", "what should I focus"]):
                action = "recommendation"
                
            # Match action: scheduler
            elif any(w in prompt_lower for w in ["plan today", "daily plan", "remind", "scheduler", "overdue notifications"]):
                action = "scheduler"
                
            return schema(action=action, entities=entities)
            
        elif schema.__name__ == "ExecutionPlan":
            if "create_task" in prompt_lower:
                steps = ["review_request", "execute_task_management", "review_output"]
                reasoning = "Create task detected. Validating input arguments, calling Task Management database insertions, and verifying results."
            elif "get_tasks" in prompt_lower or "complete_task" in prompt_lower or "update_task" in prompt_lower:
                steps = ["review_request", "execute_task_management", "review_output"]
                reasoning = "Task query/mutation detected. Validation followed by db processing and review."
            elif "recommendation" in prompt_lower:
                steps = ["execute_recommendation", "review_output"]
                reasoning = "Generating focus recommendations for active tasks based on importance and deadlines."
            elif "scheduler" in prompt_lower:
                steps = ["execute_scheduler", "review_output"]
                reasoning = "Invoking Scheduler Agent to generate notifications or summaries."
            else:
                steps = ["review_request", "execute_task_management", "review_output"]
                reasoning = "General chat handling node."
                
            return schema(steps=steps, current_step=0, reasoning=reasoning)
            
        return schema()

    @classmethod
    async def generate_structured_output(cls, prompt: str, system_prompt: str, schema: Type[T]) -> T:
        """
        General function to make LLM calls using available keys (Groq, Gemini, OpenAI).
        Falls back to rule-based fallback parsing if no keys are found.
        """
        import os
        
        groq_key = settings.GROQ_API_KEY or os.environ.get("GROQ_API_KEY")
        gemini_key = settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY")
        openai_key = settings.OPENAI_API_KEY or os.environ.get("OPENAI_API_KEY")
        
        if not (groq_key or gemini_key or openai_key):
            return cls.call_rule_based_fallback(prompt, system_prompt, schema)

        # 1. Try Groq
        if groq_key:
            try:
                from groq import Groq
                client = Groq(api_key=groq_key)
                chat_completion = client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": system_prompt + f"\nOutput your response as JSON matching this schema: {schema.model_json_schema()}"},
                        {"role": "user", "content": prompt}
                    ],
                    model="llama-3.1-8b-instant",
                    response_format={"type": "json_object"},
                    temperature=0.1
                )
                json_str = cls.clean_json_string(chat_completion.choices[0].message.content)
                return schema.model_validate_json(json_str)
            except Exception as e:
                print(f"Error calling Groq: {e}, attempting next provider...")

        # 2. Try Gemini
        if gemini_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=gemini_key)
                model = genai.GenerativeModel(
                    model_name="gemini-1.5-flash",
                    system_instruction=system_prompt + f"\nOutput your response as JSON matching this schema: {schema.model_json_schema()}"
                )
                response = model.generate_content(
                    prompt,
                    generation_config={"response_mime_type": "application/json"}
                )
                json_str = cls.clean_json_string(response.text)
                return schema.model_validate_json(json_str)
            except Exception as e:
                print(f"Error calling Gemini: {e}, attempting next provider...")

        # 3. Try OpenAI
        if openai_key:
            try:
                from openai import OpenAI
                client = OpenAI(api_key=openai_key)
                chat_completion = client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": system_prompt + f"\nOutput your response as JSON matching this schema: {schema.model_json_schema()}"},
                        {"role": "user", "content": prompt}
                    ],
                    model="gpt-4o-mini",
                    response_format={"type": "json_object"},
                    temperature=0.1
                )
                json_str = cls.clean_json_string(chat_completion.choices[0].message.content)
                return schema.model_validate_json(json_str)
            except Exception as e:
                print(f"Error calling OpenAI: {e}")

        # Final fallback
        return cls.call_rule_based_fallback(prompt, system_prompt, schema)

    @classmethod
    async def generate_text(cls, prompt: str, system_prompt: str) -> str:
        """
        Generate raw text response for general prompts.
        """
        import os
        
        groq_key = settings.GROQ_API_KEY or os.environ.get("GROQ_API_KEY")
        gemini_key = settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY")
        openai_key = settings.OPENAI_API_KEY or os.environ.get("OPENAI_API_KEY")
        
        if not (groq_key or gemini_key or openai_key):
            return f"System Action Fallback: Synthesizing details for user task queries."

        # 1. Try Groq
        if groq_key:
            try:
                from groq import Groq
                client = Groq(api_key=groq_key)
                chat_completion = client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    model="llama-3.1-8b-instant",
                    temperature=0.7
                )
                return chat_completion.choices[0].message.content
            except Exception as e:
                print(f"Error calling Groq text: {e}")

        # 2. Try Gemini
        if gemini_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=gemini_key)
                model = genai.GenerativeModel(
                    model_name="gemini-1.5-flash",
                    system_instruction=system_prompt
                )
                response = model.generate_content(prompt)
                return response.text
            except Exception as e:
                print(f"Error calling Gemini text: {e}")

        # 3. Try OpenAI
        if openai_key:
            try:
                from openai import OpenAI
                client = OpenAI(api_key=openai_key)
                chat_completion = client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    model="gpt-4o-mini",
                    temperature=0.7
                )
                return chat_completion.choices[0].message.content
            except Exception as e:
                print(f"Error calling OpenAI text: {e}")

        return f"Processed query using local fallback."
