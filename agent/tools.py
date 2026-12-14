import pandas as pd

def get_rejected_claims():
    claims = pd.read_csv("data/claims.csv")
    rejected = claims[claims["claim_status"] == "Rejected"]
    return rejected.to_dict(orient="records")

def lookup_payer_rule(payer, service_description):
    rules = pd.read_csv("data/payer_rules.csv")

    result = rules[
        (rules["payer"] == payer) &
        (rules["service_description"] == service_description)
    ]

    return result.to_dict(orient="records")

def validate_service_code(submitted_code, correct_code):
    return submitted_code == correct_code

def investigate_claim(claim_id):
    log_action("INVESTIGATION_STARTED", {"claim_id": claim_id})
    claims = get_rejected_claims()

    for claim in claims:
        if claim["claim_id"] == claim_id:
            rules = lookup_payer_rule(
                claim["payer"],
                claim["service_description"]
            )

            if len(rules) != 1:
                return {"error": "Missing or ambiguous payer rule"}

            correct_code = rules[0]["correct_service_code"]
            log_action("INVESTIGATION_COMPLETED", {
                "claim_id": claim_id,
                "submitted_code": claim["service_code"],
                "correct_code": correct_code
            })
            return {
                "claim_id": claim_id,
                "submitted_code": claim["service_code"],
                "correct_code": correct_code,
                "is_valid": validate_service_code(
                    claim["service_code"], correct_code
                )
            }

    return {"error": "Rejected claim not found"}

from datetime import datetime, timezone
import json

def log_action(action, details):
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "details": details
    }

    with open("logs/audit_log.jsonl", "a") as file:
        file.write(json.dumps(entry) + "\n")

def record_approval(claim_id, approved):
    if approved is True:
        action = "CORRECTION_APPROVED"
    else:
        action = "CORRECTION_DECLINED"

    log_action(action, {"claim_id": claim_id})

    return approved is True    

def correct_claim(claim_id, approved):
    if approved is not True:
        return {"error": "Human approval required"}

    result = investigate_claim(claim_id)

    if "error" in result:
        return result

    if result["is_valid"]:
        return {"error": "No correction required"}

    claims = pd.read_csv("data/claims.csv")
    mask = claims["claim_id"] == claim_id

    if mask.sum() != 1:
        return {"error": "Claim ID is not unique"}

    claims.loc[mask, "service_code"] = result["correct_code"]
    claims.loc[mask, "claim_status"] = "Corrected"
    claims.loc[mask, "rejection_reason"] = ""

    claims.to_csv("data/claims.csv", index=False)

    log_action("CLAIM_CORRECTED", result)

    return {
        "claim_id": claim_id,
        "status": "Corrected",
        "new_service_code": result["correct_code"]
    }    