
import json
from datetime import datetime, timezone
from pathlib import Path
from contextvars import ContextVar

import pandas as pd


# ============================================================
# 1. FILE CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

PAYER_RULES_FILE = BASE_DIR / "data" / "payer_rules.csv"

WORKSPACE = ContextVar("workspace", default=BASE_DIR)


def configure_workspace(directory):
    workspace = Path(directory).resolve()

    (workspace / "data").mkdir(parents=True, exist_ok=True)
    (workspace / "logs").mkdir(parents=True, exist_ok=True)

    WORKSPACE.set(workspace)


def get_claims_file():
    return WORKSPACE.get() / "data" / "claims.csv"


def get_audit_file():
    return WORKSPACE.get() / "logs" / "audit_log.jsonl"


# ============================================================
# 2. RETRIEVE REJECTED CLAIMS
# ============================================================

def get_rejected_claims():
    claims = pd.read_csv(get_claims_file())

    rejected = claims[
        claims["claim_status"] == "Rejected"
    ]

    return rejected.fillna("").to_dict(orient="records")


# ============================================================
# 3. PAYER RULE LOOKUP
# ============================================================

def lookup_payer_rule(payer, service_description):
    rules = pd.read_csv(PAYER_RULES_FILE)

    result = rules[
        (rules["payer"] == payer) &
        (rules["service_description"] == service_description)
    ]

    return result.fillna("").to_dict(orient="records")


# ============================================================
# 4. SERVICE CODE VALIDATION
# ============================================================

def validate_service_code(submitted_code, correct_code):
    return submitted_code == correct_code


# ============================================================
# 5. CLAIM INVESTIGATION
# ============================================================

def investigate_claim(claim_id):

    log_action("INVESTIGATION_STARTED", {
        "claim_id": claim_id
    })

    claims = get_rejected_claims()

    matches = [
        claim for claim in claims
        if claim["claim_id"] == claim_id
    ]

    if len(matches) != 1:
        return {
            "error": "Rejected claim not found or ID is not unique"
        }

    claim = matches[0]

    reason = str(
        claim.get("rejection_reason", "")
    ).strip().lower()

    if reason != "incorrect service code":
        return {
            "error": "Rejection type is outside the assigned scope"
        }

    rules = lookup_payer_rule(
        claim["payer"],
        claim["service_description"]
    )

    if len(rules) != 1:
        return {
            "error": "Missing or ambiguous payer rule"
        }

    correct_code = rules[0]["correct_service_code"]

    if not str(correct_code).strip():
        return {
            "error": "Payer rule has no valid service code"
        }

    result = {
        "claim_id": claim_id,
        "submitted_code": claim["service_code"],
        "correct_code": correct_code,
        "is_valid": validate_service_code(
            claim["service_code"],
            correct_code
        )
    }

    log_action("INVESTIGATION_COMPLETED", result)

    return result


# ============================================================
# 6. AUDIT LOGGING
# ============================================================

def log_action(action, details):

    audit_file = get_audit_file()

    audit_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    entry = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "action": action,
        "details": details
    }

    with open(
        audit_file,
        "a",
        encoding="utf-8"
    ) as file:

        file.write(
            json.dumps(entry, default=str) + "\n"
        )


# ============================================================
# 7. HUMAN APPROVAL
# ============================================================

def record_approval(claim_id, approved):

    if approved is True:
        action = "CORRECTION_APPROVED"
    else:
        action = "CORRECTION_DECLINED"

    log_action(action, {
        "claim_id": claim_id
    })

    return approved is True


# ============================================================
# 8. AUTHORIZED CLAIM CORRECTION
# ============================================================

def correct_claim(claim_id, approved):

    if approved is not True:

        log_action("CORRECTION_BLOCKED", {
            "claim_id": claim_id,
            "reason": "Human approval required"
        })

        return {
            "error": "Human approval required"
        }

    result = investigate_claim(claim_id)

    if "error" in result:
        return result

    if result["is_valid"]:
        return {
            "error": "No correction required"
        }

    claims_file = get_claims_file()

    claims = pd.read_csv(claims_file)

    mask = claims["claim_id"] == claim_id

    if mask.sum() != 1:
        return {
            "error": "Claim ID is not unique"
        }

    claims.loc[mask, "service_code"] = (
        result["correct_code"]
    )

    claims.loc[mask, "claim_status"] = "Corrected"

    claims.loc[mask, "rejection_reason"] = ""

    temporary_file = claims_file.with_suffix(".tmp")

    claims.to_csv(
        temporary_file,
        index=False
    )

    temporary_file.replace(claims_file)

    log_action("CLAIM_CORRECTED", {
        "claim_id": claim_id,
        "submitted_code": result["submitted_code"],
        "correct_code": result["correct_code"],
        "status": "Corrected"
    })

    return {
        "claim_id": claim_id,
        "status": "Corrected",
        "new_service_code": result["correct_code"]
    }
