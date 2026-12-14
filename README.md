
# ClaimResolve AI

### AI-Powered Healthcare Claims Resolution Agent

A human-in-the-loop AI application designed to investigate rejected healthcare claims, identify billing errors, recommend evidence-based corrections, and execute authorized updates while maintaining an audit trail.

---

## 1. Problem Statement

Healthcare organizations frequently experience claim rejections due to billing errors, including incorrect service codes.

Resolving these errors requires billing specialists to manually:

- Identify rejected claims.
- Investigate the cause of rejection.
- Review payer-specific billing requirements.
- Determine the appropriate correction.
- Update billing records.
- Document resolution activities.

This process can be time-consuming, repetitive, and susceptible to human error.

ClaimResolve AI explores how AI agents can automate investigation and support billing specialists while maintaining human control over critical decisions.

---

## 2. Proposed Solution

ClaimResolve AI combines an AI reasoning model with deterministic Python tools to investigate and resolve simulated healthcare billing exceptions.

The agent retrieves rejected claims, examines simulated payer requirements, validates submitted service codes, and generates evidence-based recommendations.

Corrections are executed only after explicit human approval through the application interface.

---

## 3. Key Features

### AI-Powered Investigation

- Retrieves rejected healthcare claims.
- Identifies incorrect service codes.
- Retrieves simulated payer requirements.
- Generates evidence-based recommendations.
- Produces downloadable investigation reports.

### Human-in-the-Loop Authorization

- Displays submitted and recommended service codes.
- Requires explicit confirmation before approval.
- Supports approval and rejection decisions.
- Revalidates investigation results before correction.
- Separates AI investigation permissions from record modification.

### Claims Dashboard

- Total, accepted, rejected, and corrected claims.
- Outstanding rejected claim value.
- Corrected claim value.
- Claim status distribution.
- Color-coded billing records.

### Audit and Traceability

- Timestamped investigation events.
- AI tool execution records.
- Human approval and rejection decisions.
- Claim correction history.
- Filterable and downloadable audit logs.

---

## 4. System Architecture

```mermaid
flowchart TD
    A[Billing Specialist] --> B[Streamlit Interface]
    B --> C[AI Agent]
    C <--> D[OpenAI Model]
    C <--> E[Read-Only Investigation Tools]
    E --> F[(Synthetic Claims Data)]
    E --> G[(Simulated Payer Rules)]
    C --> H[Correction Recommendation]
    H --> I[Human Review]
    I --> J{Approved?}
    J -->|Yes| K[Python Validation and Correction]
    J -->|No| L[Claim Remains Unchanged]
    K --> F
    C --> M[(Audit Log)]
    I --> M
    K --> M
    L --> M
```

The AI model does not have direct access to claim modification tools.

The application separates investigation, authorization, and execution to reduce the risk of unauthorized record changes.

---

## 5. Agent Workflow

1. Retrieve rejected claims.
2. Identify eligible billing exceptions.
3. Retrieve applicable simulated payer rules.
4. Compare submitted and expected service codes.
5. Generate supporting evidence.
6. Recommend a correction.
7. Request human authorization.
8. Revalidate the proposed correction.
9. Execute the approved update.
10. Record the activity in the audit log.

---

## 6. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend logic and application development |
| OpenAI API | AI reasoning and tool calling |
| GPT-4.1 mini | Language model |
| Streamlit | Interactive user interface |
| Pandas | Data processing and validation |
| CSV | Simulated billing and payer datasets |
| JSONL | Audit event storage |
| Python-dotenv | Environment variable management |
| Git | Version control |
| GitHub | Project documentation and distribution |

---

## 7. Project Structure

```text
ClaimResolveAI/
├── agent/
│   ├── ai_agent.py
│   └── tools.py
├── data/
│   ├── claims.csv
│   ├── claims_backup.csv
│   └── payer_rules.csv
├── logs/
│   └── audit_log.jsonl
├── app.py
├── requirements.txt
├── .gitignore
├── .env
└── README.md
```

The environment file, virtual environment, Python cache,
and runtime audit logs are excluded from version control.

---

## 8. AI Agent Tools

| Tool | Responsibility |
|---|---|
| get_rejected_claims | Retrieves rejected claims |
| lookup_payer_rule | Retrieves applicable simulated payer requirements |
| investigate_claim | Investigates and validates a claim |

Additional backend functions handle authorization,
correction execution, and audit logging.

These modification functions are not exposed to the AI model.

---

## 9. Demonstration Scenario

The synthetic dataset contains five healthcare claims,
including two claims rejected for incorrect service codes.

| Claim | Service | Submitted Code | Expected Code |
|---|---|---|---|
| CLM002 | Skilled Nursing | G0156 | G0299 |
| CLM004 | Home Health Aide | G0151 | G0156 |

The agent investigates both claims and recommends
corrections based on the simulated payer rules.

The billing specialist can approve or reject each
recommendation through the application.

### Demonstration Financial Metrics

| Metric | Amount |
|---|---:|
| Total billed claim value | $720 |
| Initial rejected claim value | $270 |
| Potential corrected claim value | $270 |

These figures represent synthetic billed amounts,
not actual payments or recovered revenue.

---

## 10. Safety and Governance

The application incorporates several safeguards:

- Synthetic healthcare data only.
- Restricted AI tool permissions.
- Explicit human authorization.
- Deterministic service-code validation.
- Revalidation before record modification.
- Timestamped audit logging.
- Environment-based API credential management.
- Exclusion of credentials from version control.

The AI model is responsible for investigation and
recommendation, while Python controls record modification.

---

## 11. Functional Testing

| Test | Result |
|---|---|
| Rejected claim retrieval | Passed |
| Payer rule lookup | Passed |
| Service-code mismatch detection | Passed |
| Live AI integration | Passed |
| AI investigation through the interface | Passed |
| Human approval requirement | Passed |
| Authorized claim correction | Passed |
| Human rejection event logging | Passed |
| Unauthorized correction request refusal | Passed |
| Audit trail recording | Passed |
| Upgraded dashboard loading | Passed |

Testing was conducted using synthetic healthcare records.

These results demonstrate prototype functionality,
not comprehensive production security or clinical validation.

---

## 12. Installation

### Prerequisites

- Python 3.10 or later
- Git
- OpenAI API key
- Available OpenAI API credits

### Clone the repository

```bash
git clone https://github.com/omwattiemotee/ClaimResolveAI.git
cd ClaimResolveAI
```

### Create a virtual environment

```bash
python3 -m venv .venv
```

### Activate the environment

macOS or Linux:

```bash
source .venv/bin/activate
```

Windows:

```bash
.venv\Scripts\activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Configure the environment

Create a `.env` file in the project root.

```env
OPENAI_API_KEY=your_api_key_here
```

Never commit or publicly share your API key.

### Initialize the runtime directory

```bash
mkdir -p logs
```

On Windows, create the logs folder manually if necessary.

### Launch the application

```bash
streamlit run app.py
```

Open the application in your browser:

http://localhost:8501

---

## 13. Running the Demonstration

1. Open the Claims Overview dashboard.
2. Navigate to AI Investigation.
3. Run the AI investigation.
4. Review the generated recommendations.
5. Navigate to the Approval Queue.
6. Review and authorize a correction.
7. Verify the updated claims dashboard.
8. Review the audit history.

To restore the original synthetic claims dataset on
macOS or Linux:

```bash
cp data/claims_backup.csv data/claims.csv
```

Stop the application before resetting the dataset.

---

## 14. Current Limitations

ClaimResolve AI is a proof-of-concept application.

- Supports incorrect service-code rejections only.
- Uses synthetic healthcare records.
- Uses simulated payer rules.
- Does not connect to live healthcare billing systems.
- Does not submit claims to insurance companies.
- Does not verify insurance acceptance or payment.
- Does not implement production user authentication.
- Uses local CSV storage rather than a transactional database.
- Uses local audit logs that are not tamper-resistant.
- AI-generated recommendations require human verification.
- Has not been evaluated for HIPAA compliance.

---

## 15. Future Enhancements

- Additional claim rejection categories.
- Eligibility and authorization verification.
- Integration with healthcare billing platforms.
- Database-backed claim management.
- Role-based access controls.
- Structured AI-generated investigation results.
- Automated evaluation and regression testing.
- Tamper-resistant audit storage.
- Operational performance monitoring.
- Secure claim resubmission workflows.

---

## 16. Project Objective

This project demonstrates the practical application of
AI agents to healthcare operations by combining:

- AI reasoning
- Tool calling
- Data validation
- Workflow automation
- Human oversight
- Responsible AI implementation
- Operational problem-solving

The objective is to reduce repetitive investigation work
while maintaining human accountability over critical
billing decisions.

---

## Author

**Omwattie Motee**

Data Specialist | AI Application Development |
Healthcare Data Analytics & Automation

Developed as an independent portfolio project for the
Hatz AI Fellowship — Forward Deployed Engineering Track.

2026
