import requests

BASE_URL = "http://127.0.0.1:8000"

class TokenAgentClient:
    def __init__(self, base_url=BASE_URL):
        self.base_url = base_url

    def run_task(self, task_id, role, user_goal):
        # Step 1: create token (Agent A)
        token_res = requests.post(
            f"{self.base_url}/agent-a/create-token",
            json={
                "task_id": task_id,
                "role": role,
                "user_goal": user_goal
            }
        ).json()

        token = token_res["token"]

        # Step 2: send to Agent B
        result_res = requests.post(
            f"{self.base_url}/agent-b/consume-token",
            json=token
        ).json()

        return {
            "token_size": token_res.get("approx_chars_sent"),
            "result": result_res.get("result")
        }
