from apscheduler.schedulers.background import BackgroundScheduler
from backend.app.agents.scheduler_agent import SchedulerAgent
import asyncio

scheduler = BackgroundScheduler()

def trigger_scheduler_checks():
    """
    Synchronous wrapper to run async tasks in the background.
    """
    print("APScheduler triggering autonomous task checks...")
    try:
        # Create a new event loop for this background thread
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(SchedulerAgent.execute_all())
        loop.close()
        print("Autonomous checks complete.")
    except Exception as e:
        print(f"Error executing APScheduler job: {e}")

def start_scheduler():
    # Configured to run every hour, check overdue status, planning, reminders
    scheduler.add_job(trigger_scheduler_checks, 'interval', minutes=60, id='autonomous_agent_checks')
    scheduler.start()
    print("APScheduler started successfully.")

def shutdown_scheduler():
    if scheduler.running:
        scheduler.shutdown()
        print("APScheduler stopped.")
