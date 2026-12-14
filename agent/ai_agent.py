
import json
from dotenv import load_dotenv
from openai import OpenAI

from agent.tools import (
    get_rejected_claims,
    lookup_payer_rule,
    investigate_claim,
    log_action
)


# ============================================================
# 1. AI CONFIGURATION
# ============================================================

load_dotenv()

MODEL = "gpt-4.1-mini"
MAX_ITERATIONS = 5
MAX_OUTPUT_TOKENS = 1500


# ============================================================
# 2. AGENT INSTRUCTIONS
# ============================================================

SYSTEM_PROMPT = """
You are ClaimResolve AI, a healthcare claims resolution agent.

Your responsibilities are to:
1. Identify rejected healthcare claims.
2. Investigate the reason for rejection.
3. Retrieve applicable payer rules.
4. Identify and validate the correct service code.
5. Recommend corrections for human approval.

You must never:
- Invent payer rules or service codes.
- Modify claims without human approval.
- Claim that corrected claims have been accepted by insurance.
- Investigate rejection types outside your assigned scope.

Your current scope is incorrect service codes.

Use only the provided synthetic data and available tools.
If information is missing or ambiguous, report it.

For each investigated claim, provide:
- Claim ID
- Reason for rejection
- Submitted service code
- Expected service code
- Supporting evidence
- Recommended correction
- Approval requirement
"""


# ============================================================
# 3. AI TOOL DEFINITIONS
# ============================================================

TOOLS = [
    {
        "type": "function",
        "name": "get_rejected_claims",
        "description": "Retrieve all rejected healthcare claims.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        "strict": True
    },
    {
        "type": "function",
        "name": "lookup_payer_rule",
        "description": (
            "Retrieve the expected service code "
            "for a payer and healthcare service."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "payer": {
                    "type": "string"
                },
                "service_description": {
                    "type": "string"
                }
            },
            "required": [
                "payer",
                "service_description"
            ],
            "additionalProperties": False
        },
        "strict": True
    },
    {
        "type": "function",
        "name": "investigate_claim",
        "description": (
            "Investigate a rejected claim and validate "
            "its service code against payer rules."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "claim_id": {
                    "type": "string"
                }
            },
            "required": ["claim_id"],
            "additionalProperties": False
        },
        "strict": True
    }
]


# ============================================================
# 4. AUTHORIZED TOOL MAPPING
# ============================================================

TOOL_FUNCTIONS = {
    "get_rejected_claims": get_rejected_claims,
    "lookup_payer_rule": lookup_payer_rule,
    "investigate_claim": investigate_claim
}


# ============================================================
# 5. TOOL EXECUTION
# ============================================================

def execute_tool(tool_name, arguments):

    if tool_name not in TOOL_FUNCTIONS:
        return {"error": "Tool not authorized"}

    try:

        parameters = json.loads(arguments)

        if not isinstance(parameters, dict):
            return {"error": "Invalid tool arguments"}

        result = TOOL_FUNCTIONS[tool_name](**parameters)

        log_action("TOOL_EXECUTED", {
            "tool": tool_name,
            "arguments": parameters
        })

        return result

    except Exception as error:

        log_action("TOOL_ERROR", {
            "tool": tool_name,
            "error": type(error).__name__
        })

        return {"error": "Tool execution failed"}


# ============================================================
# 6. AI AGENT EXECUTION LOOP
# ============================================================

def run_agent(user_request):

    log_action("AGENT_STARTED", {
        "request": user_request
    })

    try:

        client = OpenAI(
            timeout=30.0,
            max_retries=0
        )

        response = client.responses.create(
            model=MODEL,
            instructions=SYSTEM_PROMPT,
            input=user_request,
            tools=TOOLS,
            max_output_tokens=MAX_OUTPUT_TOKENS
        )

        for iteration in range(MAX_ITERATIONS):

            tool_calls = [
                item for item in response.output
                if item.type == "function_call"
            ]

            if not tool_calls:

                if response.status != "completed":
                    log_action("AGENT_INCOMPLETE", {
                        "status": response.status
                    })

                    return (
                        "Investigation incomplete. "
                        "Human review required."
                    )

                recommendation = response.output_text

                if not recommendation.strip():
                    return "No recommendation generated."

                log_action("AGENT_COMPLETED", {
                    "recommendation": recommendation
                })

                return recommendation

            if iteration == MAX_ITERATIONS - 1:
                break

            tool_results = []

            for call in tool_calls:

                result = execute_tool(
                    call.name,
                    call.arguments
                )

                tool_results.append({
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": json.dumps(result)
                })

            response = client.responses.create(
                model=MODEL,
                instructions=SYSTEM_PROMPT,
                previous_response_id=response.id,
                input=tool_results,
                tools=TOOLS,
                max_output_tokens=MAX_OUTPUT_TOKENS
            )

        log_action("AGENT_LIMIT_REACHED", {
            "max_iterations": MAX_ITERATIONS
        })

        return (
            "Investigation limit reached. "
            "Human review required."
        )

    except Exception as error:

        log_action("AGENT_ERROR", {
            "error": type(error).__name__
        })

        return (
            "AI investigation failed. "
            "Check the API configuration, billing, "
            "and audit log."
        )
