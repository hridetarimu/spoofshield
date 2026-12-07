# SpoofShield

### Intelligent Message Protection

SpoofShield is a mobile-oriented security application
prototype designed to identify potentially fraudulent,
spam, phishing, smishing, and spoofed text messages
using rule-based threat analysis and risk classification.

Developed by **Team Betty (Victoria Li, Shree Meher, Samantha Qiu, Hrideta Rimu)** for **CS 487 – Software Engineering at Illinois Institute of Technology**.

## Project Overview

Fraudulent text messages are an increasingly common
cybersecurity concern. Attackers often impersonate
trusted organizations, create a false sense of urgency,
and encourage users to disclose sensitive information
or visit suspicious websites.

SpoofShield provides an interactive interface for
analyzing messages, identifying potential threats,
explaining risk indicators, and organizing suspicious
messages into appropriate folders.

## Key Features

- Rule-based message threat detection
- Numerical risk scoring
- LOW, MEDIUM, and HIGH risk classification
- Known spam sender detection
- Suspicious URL analysis
- Urgent language detection
- Sensitive information request detection
- Organization impersonation detection
- Reward and prize scam detection
- Automatic message categorization
- Detailed threat explanations
- Spam reporting
- Message unflagging and user feedback
- Configurable filtering preferences
- Persistent SQLite database
- Mobile-oriented user interface
- REST API with interactive documentation
- Automated unit and integration testing

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Backend Framework | FastAPI |
| API Validation | Pydantic |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript |
| UI Design | Figma |
| Testing | Pytest |
| Application Server | Uvicorn |
| Version Control | Git and GitHub |

## System Architecture

```mermaid
flowchart TD
    A[User] --> B[Frontend Interface]
    B --> C[FastAPI REST API]
    C --> D[Threat Detection Engine]
    D --> E[Risk Classification]
    E --> C
    C <--> F[(SQLite Database)]
    C --> B
    B --> G[Inbox]
    B --> H[Spam Folder]
    B --> I[Reports]
    B --> J[Settings]
```

The application separates presentation, API processing,
threat detection, and persistent data storage into
individual components to improve maintainability
and testability.

## Project Structure

```text
spoofshield/
├── data/
│   └── sample_messages.json
├── design/
│   ├── ui_designs/
│   └── figma_link.md
├── diagrams/
├── docs/
├── frontend/
│   ├── index.html
│   ├── script.js
│   └── style.css
├── screenshots/
│   ├── 01-inbox.png
│   ├── 02-spam.png
│   ├── 03-message-details.png
│   ├── 04-analyze-messge.png
│   ├── 05-reports.png
│   └── 06-settings.png
├── src/
│   ├── __init__.py
│   ├── database.py
│   ├── detector.py
│   ├── main.py
│   └── models.py
├── tests/
│   ├── test_api.py
│   ├── test_database.py
│   └── test_detector.py
├── .gitignore
├── README.md
└── requirements.txt
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/hridetarimu/spoofshield.git
cd spoofshield
```

During development, switch to the integration branch:

```bash
git checkout figma-ui-integration
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

Activate the environment on macOS or Linux:

```bash
source .venv/bin/activate
```

On Windows:

```bash
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the application

```bash
python -m uvicorn src.main:app --reload
```

### 5. Access the application

- Application: http://127.0.0.1:8000
- Swagger API documentation:
  http://127.0.0.1:8000/docs
- ReDoc documentation:
  http://127.0.0.1:8000/redoc

The SQLite database is initialized automatically
during application startup.

## Threat Detection Engine

SpoofShield uses a weighted, rule-based detection
engine to evaluate incoming message content.

### Risk Indicators

| Risk Indicator | Weight |
|---|---:|
| Known spam sender | 40 |
| Suspicious URL | 25 |
| Urgent language | 15 |
| Sensitive information request | 20 |
| Organization impersonation | 25 |
| Reward or prize scam | 25 |

The risk score is calculated by adding the weights
of the detected threat indicators.

### Risk Classification

| Risk Level | Classification |
|---|---|
| HIGH | Known spam sender, suspicious URL combined with another indicator, or score of at least 60 |
| MEDIUM | Suspicious URL alone or score of at least 30, unless classified as HIGH |
| LOW | No higher-priority classification rule is satisfied |

Under standard filtering, high-risk messages are
automatically categorized into the spam folder.

Medium-risk and low-risk messages remain in the inbox.

User filtering preferences can modify this behavior.

The numerical risk score is a heuristic score,
not a calibrated probability of fraud.

## Application Screenshots

### Inbox

Displays analyzed messages, risk classifications,
protection status, and message statistics.

<img src="screenshots/01-inbox.png"
     alt="SpoofShield Inbox" width="350">

### Spam Folder

Displays messages classified as high risk under
standard filtering.

<img src="screenshots/02-spam.png"
     alt="SpoofShield Spam Folder" width="350">

### Message Details

Provides detailed risk assessments, detected
threat indicators, and safety recommendations.

<img src="screenshots/03-message-details.png"
     alt="Message Details" width="350">

### Analyze Message

Allows users to enter a sender and message
for threat analysis.

<img src="screenshots/04-analyze-messge.png"
     alt="Analyze Message" width="350">

### Reports

Provides an interface for reviewing reported
suspicious messages.

<img src="screenshots/05-reports.png"
     alt="Reports" width="350">

### Settings

Allows users to configure filtering preferences,
notification preferences, and text accessibility
settings.

<img src="screenshots/06-settings.png"
     alt="Settings" width="350">

## REST API

The FastAPI backend supports the following
application operations:

- Application health monitoring
- Message analysis
- Message retrieval
- Individual message details
- Suspicious message reporting
- Message unflagging
- Application statistics
- User settings retrieval and updates

Complete endpoint definitions and request schemas
are available through the interactive Swagger
documentation at `/docs`.

### Example Message Analysis

```bash
curl -X POST http://127.0.0.1:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "sender": "7735550182",
    "message": "Congratulations! You won a $500 gift card. Claim your prize now at https://claim-prize.example"
  }'
```

Expected detection results include:

```json
{
  "risk_score": 65,
  "risk_level": "HIGH",
  "indicators": [
    "suspicious_url",
    "urgent_language",
    "reward_scam"
  ],
  "folder": "spam",
  "flagged": true
}
```

The actual API response may contain additional fields.

## Database Design

SQLite provides persistent storage for application
data, including:

- Analyzed messages
- Known spam senders
- Suspicious message reports
- User feedback
- Application settings

Database operations use parameterized SQL queries
and transaction management.

Local database files are excluded from version
control.

## Testing and Quality Assurance

The project includes automated tests covering
the detection engine, database operations,
and REST API functionality.

Run the test suite:

```bash
python -m pytest -v
```

### Latest Verified Test Results

| Metric | Result |
|---|---:|
| Total tests | 36 |
| Passed | 36 |
| Failed | 0 |
| Test pass rate | 100% |

Testing includes:

- Legitimate message classification
- Known spam sender detection
- Suspicious URL detection
- Trusted domain validation
- Fake trusted domain detection
- Organization impersonation
- Sensitive information requests
- Reward scam detection
- Legitimate gift card messages
- Empty message validation
- Database persistence
- Message reporting and unflagging
- Filtering preferences
- API functionality

The test pass rate represents automated software
test results, not real-world fraud detection accuracy.

## Demonstration Results

The repository includes six synthetic messages
for demonstration and testing.

Under standard filtering, the updated detection
engine produced the following results:

| Classification | Messages |
|---|---:|
| LOW | 2 |
| MEDIUM | 1 |
| HIGH | 3 |
| Total | 6 |

These examples demonstrate the application's
classification and message organization workflow.

## Privacy and Security Considerations

- Demonstration messages use synthetic data.
- Local database files are excluded from Git.
- Suspicious URLs are analyzed without visiting them.
- User-submitted messages are stored locally.
- Risk indicators provide transparent explanations.
- Users are encouraged to verify suspicious messages
  independently.

## Current Limitations

SpoofShield is an academic software prototype.

- Detection relies on predefined heuristic rules.
- False positives and false negatives are possible.
- The application does not verify actual sender identity.
- Native mobile SMS interception is not implemented.
- Real-time external threat intelligence is not integrated.
- Machine learning models are not currently used.
- Production-grade authentication and data protection
  would require additional development.

## Future Enhancements

- Machine learning-based message classification
- Natural language processing for contextual analysis
- Real-time threat intelligence integration
- Advanced URL reputation analysis
- Native iOS and Android integration
- Multilingual scam detection
- Improved accessibility
- User authentication and encrypted data storage
- Continuous integration and automated deployment

## Development Team

**Victoria Li, Shree Meher, Samantha Qiu, Hrideta Rimu**

CS 487 – Software Engineering

Illinois Institute of Technology

Fall 2026

## Project Status

Functional academic prototype with an integrated
frontend, REST API, persistent database, rule-based
threat detection engine, and automated test suite.

---

**SpoofShield — Intelligent Message Protection**
