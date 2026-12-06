# main_loop.py
import uuid
import datetime
from agents import teacher_agent, student_agent, tester_agent, principal_agent
from memory import reasoning_evolution
from tasks import task_builder, task_logger

def run_reasoning_cycle():
    cycle_id = str(uuid.uuid4())
    timestamp = datetime.datetime.utcnow().isoformat()

    print(f"\n🧠 Starting reasoning cycle: {cycle_id} at {timestamp}")

    # 🧑‍🏫 Step 1: Teacher generates a task
    task = teacher_agent.propose_task(cycle_id)

    # 👨‍🎓 Step 2: Student attempts to solve
    student_output = student_agent.solve(task)

    # 🧪 Step 3: Tester evaluates
    test_results = tester_agent.evaluate(task, student_output)

    # 🧠 Step 4: Principal updates learning state
    principal_agent.analyze_results(task, student_output, test_results)

    # 🧾 Step 5: Log and store
    task_logger.log(task, student_output, test_results, cycle_id, timestamp)
    reasoning_evolution.update(task, student_output, test_results)

    print(f"✅ Cycle complete: {cycle_id}")

if __name__ == "__main__":
    while True:
        run_reasoning_cycle()
