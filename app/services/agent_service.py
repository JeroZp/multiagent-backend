import requests
from app.config import N8N_WEBHOOK_URL

def call_requirements_agent(run_id: str, brief: dict):

    payload = {
        "run_id": run_id,
        "is_feedback": False,
        "feedback": "",
        "context": brief
    }

    response = requests.post(N8N_WEBHOOK_URL, json=payload)

    if response.status_code != 200:
        raise Exception("Error llamando agente n8n")

    return response.json()