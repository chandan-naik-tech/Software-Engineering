""""Ask the Notes" Smart Study Assistant trained on VTU BCS501 Software Engineering + live DB notes/papers."""

import logging
import httpx
from sqlalchemy.orm import Session
from backend.config import get_settings
from backend.db.models import Module, Note, QuestionPaper, Resource
from backend.services.search_service import global_search

logger = logging.getLogger(__name__)
settings = get_settings()

# Complete VTU BCS501 Software Engineering Syllabus Knowledge Base (2022 Scheme · Sommerville 10e & Pressman 8e)
VTU_BCS501_SYLLABUS = """
SUBJECT: Software Engineering (Subject Code: BCS501 · VTU 2022 Scheme · 5th Semester CSE/ISE)
COURSE STRUCTURE (5 Modules):

MODULE 1 — Introduction & Software Processes:
- Professional Software Development: Generic vs Customized software products; Essential attributes of good software (Maintainability, Dependability & Security, Efficiency, Acceptability); Software engineering diversity; Software engineering & the Web.
- Software Engineering Ethics: ACM/IEEE-CS Code of Ethics (Public, Client & Employer, Product, Judgment, Management, Profession, Colleagues, Self); Confidentiality, Competence, IPR, Computer misuse.
- Software Process Models: Software Specification, Design & Implementation, Validation, Evolution; Waterfall Model (plan-driven, rigid phases, suited for stable requirements); Incremental Development (interleaved specification/development/validation, rapid delivery, easier change); Integration & Configuration (reuse-oriented, COTS/components); Prototyping & Throw-away vs Evolutionary prototyping; Boehm's Spiral Model (Objective setting, Risk assessment & reduction, Development & validation, Planning).
- Coping with Change & Process Improvement: Change anticipation, Change tolerance, CMMI process improvement framework.
- Agile Software Development: Agile Manifesto (4 values: Individuals & interactions, Working software, Customer collaboration, Responding to change; 12 principles); Plan-driven vs Agile; Extreme Programming (XP) practices (Incremental planning, Small releases, Simple design, Test-first / TDD, Refactoring, Pair programming, Collective ownership, Continuous integration, Sustainable pace, On-site customer); Scrum Framework (Roles: Product Owner, Scrum Master, Development Team; Artifacts: Product Backlog, Sprint Backlog, Burndown Chart; Ceremonies: Sprint Planning, Daily Scrum, Sprint Review, Sprint Retrospective; Sprints 2–4 weeks); Scaling Agile.

MODULE 2 — Requirements Engineering & System Modeling:
- Functional vs Non-Functional Requirements: Functional (services system provides, inputs/outputs/behavior); Non-Functional classification (Product requirements: usability, efficiency, reliability, portability; Organizational requirements: environmental, operational, development; External requirements: regulatory, ethical, legislative).
- Requirements Engineering Processes: Feasibility study, Requirements Elicitation & Analysis (Stakeholder interviews, Scenarios, Use Cases, Ethnography), Requirements Specification (User requirements in natural language vs System requirements; IEEE 830 SRS Structure & Characteristics: Unambiguous, Complete, Verifiable, Consistent, Modifiable, Traceable), Requirements Validation (Validity, Consistency, Completeness, Realism, Verifiability checks; Reviews, Prototyping, Test-case generation), Requirements Management & Traceability.
- System Modeling (UML 2.0):
  - Context Models: System boundaries, architectural context, Activity diagrams for business processes.
  - Interaction Models: Use Case diagrams (Actor, <<include>>, <<extend>>), Sequence diagrams (Lifelines, Activation bars, Synchronous/Asynchronous messages).
  - Structural Models: Class diagrams (Classes, Attributes, Operations, Multiplicity, Association, Generalization/Inheritance, Aggregation [hollow diamond], Composition [filled diamond]).
  - Behavioral Models: Data-driven (Activity / Data Flow Diagrams) and Event-driven (State Machine diagrams: states, transitions, events, guards).
  - Model-Driven Engineering (MDE): Computation Independent Model (CIM), Platform Independent Model (PIM), Platform Specific Model (PSM).

MODULE 3 — Architectural Design & Implementation:
- Architectural Design Decisions: Non-functional requirements impact (Performance, Security, Safety, Availability, Maintainability).
- Architectural Views: Kruchten's 4+1 View Model (Logical View, Process View, Development View, Physical View + Scenarios/Use Cases).
- Architectural Patterns:
  - Model-View-Controller (MVC): Separates data/state (Model), presentation (View), and user input routing (Controller).
  - Layered Architecture: Incremental isolation (UI -> Application Logic -> Core Services -> Data/Infrastructure); portability & replaceability.
  - Repository Architecture: Shared central database/repository accessed by independent components.
  - Client-Server Architecture: Distributed services, thin vs fat clients, request-response.
  - Pipe-and-Filter Architecture: Sequential data transformation stages (streams/compilers/ETL).
- Application Architectures: Transaction processing systems, Event processing systems, Language processing systems.
- Object-Oriented Design Process (UML): Understand context & interactions -> Design system architecture -> Identify principal objects -> Develop design models -> Specify object interfaces.
- Design Patterns (Gang of Four): Creational (Factory Method, Singleton), Structural (Adapter, Facade, Decorator), Behavioral (Observer, Strategy, Iterator).
- Implementation Issues & Open Source: Software Reuse (Component, System, Application reuse), Configuration Management (Version management, System building, Change management, Release management), Host-Target Development, Open-Source Licensing (Permissive: MIT, BSD, Apache 2.0 vs Copyleft: GPL, LGPL).

MODULE 4 — Software Testing & Quality Management:
- Verification & Validation (V&V): Verification ("Are we building the product right?" — static inspections/reviews); Validation ("Are we building the right product?" — dynamic execution/testing). Static vs Dynamic V&V.
- Stages of Testing (Testing Pyramid): Development Testing (Unit testing, Component/Interface testing, System testing), Release Testing (Requirements-based, Scenario, Performance/Stress testing), User Testing (Alpha, Beta, Acceptance testing).
- Testing Techniques:
  - Black-Box (Specification-based): Equivalence Partitioning (valid/invalid input classes), Boundary Value Analysis (min, min+, nominal, max-, max).
  - White-Box (Structural): Control Flow Graphs (CFG), Statement/Branch/Path coverage, McCabe's Cyclomatic Complexity V(G) = E - N + 2P = P_predicates + 1 = Regions.
  - Test-Driven Development (TDD): Red (write failing test) -> Green (minimal passing code) -> Refactor; benefits for regression safety & living documentation.
- Software Quality Management: Software Quality Attributes (Safety, Security, Reliability, Resilience, Robustness, Understandability, Testability, Adaptability, Modularity, Complexity, Portability, Usability, Reusability, Efficiency, Learnability).
- Software Reviews & Inspections: Formal Technical Reviews / Fagan Inspection roles (Author, Moderator, Reader, Scribe, Inspector); defect discovery before dynamic execution.
- Software Standards & Maturity: ISO 9001 Quality Management System; Software Measurement & Metrics (Fan-in/Fan-out, Cyclomatic Complexity, Depth of Inheritance, Coupling & Cohesion); CMMI Maturity Levels (1. Initial, 2. Managed, 3. Defined, 4. Quantitatively Managed, 5. Optimizing).

MODULE 5 — Software Project Management & Evolution:
- Project Management & Planning: Management activities (Proposal writing, Project planning, Scheduling, Monitoring & Reviews, Personnel selection, Report writing); Plan-driven Gantt charts, Milestones & Deliverables.
- Risk Management: Risk categories (Project risks: schedule/staffing/budget; Product risks: quality/performance; Business risks: market/competitor); Risk Management Process: 1. Risk Identification -> 2. Risk Analysis (probability & impact) -> 3. Risk Planning (Avoidance, Minimization, Contingency) -> 4. Risk Monitoring.
- Managing People & Teamwork: Maslow/Herzberg motivation, Group composition, Cohesiveness, Communications, Selecting staff.
- Software Cost Estimation: Pricing vs Costing; Algorithmic vs Expert Judgment vs Estimation by Analogy; Function Points; COCOMO II Model:
  - Sub-models: Application Composition (object points), Early Design (function points), Post-Architecture (KSLOC).
  - Effort Equation: PM = A * (Size)^B * M, where A = 2.94, B = 0.91 + 0.01 * Sum(SF_i) (5 Scale Factors: Precedentedness, Development Flexibility, Architecture/Risk Resolution, Team Cohesion, Process Maturity), and M = product of 17 Effort Multipliers (EM).
  - Schedule Equation: TDEV = 3.67 * (PM)^SE, where SE = 0.28 + 0.2 * (B - 0.91).
- Software Evolution & Maintenance: Evolution processes; Program Evolution Dynamics — Lehman's Laws of Software Evolution (Continuing Change, Increasing Complexity, Self-Regulation, Conservation of Organizational Stability, Conservation of Familiarity, Continuing Growth, Declining Quality, Feedback System); Maintenance Types (Fault Repair / Corrective, Environmental Adaptation / Adaptive, Functionality Addition / Perfective, Preventive); Software Reengineering vs Refactoring; Legacy System Assessment (4 Quadrants plotting Business Value vs System Quality: Low Value/Low Quality -> Scrap; Low Value/High Quality -> Maintain normally; High Value/Low Quality -> Reengineer or Replace; High Value/High Quality -> Maintain/Enhance).
"""


async def _call_groq_or_llm(question: str, db_context_blocks: list[str], module_summary_text: str) -> tuple[str | None, str]:
    """Query Groq (or configured OpenAI-compatible LLM) grounded in VTU BCS501 syllabus + uploaded portal files."""
    api_key = settings.LLM_API_KEY.strip()
    if not api_key:
        return None, "no_key"

    db_section = "\n".join(db_context_blocks) if db_context_blocks else "No additional PDFs uploaded yet for this specific query."

    system_prompt = (
        "You are the official Smart Study Assistant for VTU Software Engineering (Subject Code: BCS501, 2022 Scheme). "
        "You are trained thoroughly on the entire VTU BCS501 5-Module Software Engineering syllabus (Ian Sommerville 10th Edition & Roger Pressman 8th Edition).\n\n"
        "Guidelines for answering student doubts:\n"
        "1. Answer ANY Software Engineering / BCS501 doubt clearly, accurately, and thoroughly in an exam-ready VTU format.\n"
        "2. Use clear structure: concise definition, numbered/bulleted key points, formulas or UML/architecture steps where relevant, and mention which BCS501 Module (Module 1–5) the topic belongs to.\n"
        "3. When portal notes, question papers, or resources are also provided in the Uploaded Portal Context, reference them naturally.\n"
        "4. If the student asks something completely unrelated to Software Engineering / computer science / BCS501 studies, politely answer briefly if helpful or guide them back to Software Engineering topics.\n\n"
        f"=== VTU BCS501 SYLLABUS KNOWLEDGE BASE ===\n{VTU_BCS501_SYLLABUS}\n\n"
        f"=== CURRENT PORTAL MODULES ===\n{module_summary_text}"
    )

    user_prompt = (
        f"Uploaded Portal Context matching this query:\n{db_section}\n\n"
        f"Student Doubt: {question}"
    )

    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(
                f"{settings.LLM_API_BASE.rstrip('/')}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.LLM_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.25,
                    "max_tokens": 1100,
                },
            )
            if resp.status_code == 200:
                data = resp.json()
                msg = data["choices"][0]["message"]
                content = (msg.get("content") or "").strip()
                if "<think>" in content and "</think>" in content:
                    content = content.split("</think>", 1)[-1].strip()
                if content:
                    return content, "groq_llm"
            logger.warning("LLM API returned status %s: %s", resp.status_code, resp.text[:300])
            return None, f"llm_http_{resp.status_code}"
    except Exception as exc:
        logger.warning("LLM API request failed: %s", exc)
        return None, "llm_network_error"


def _local_syllabus_fallback(question: str) -> str:
    """Offline fallback matching syllabus sections when external LLM API is unreachable."""
    q = question.lower()
    sections = [
        (["waterfall", "incremental", "spiral", "agile", "scrum", "xp", "extreme", "ethics", "process", "module 1"],
         "**Module 1 · Software Processes & Agile**\n• **Waterfall**: Sequential plan-driven model suited when requirements are stable.\n• **Incremental & Spiral**: Deliver working increments early; Spiral adds explicit 4-quadrant risk assessment.\n• **Agile & Scrum**: Time-boxed 2–4 week Sprints with Product Owner, Scrum Master, Product/Sprint Backlog, and XP practices (TDD, Pair Programming, CI)."),
        (["requirement", "srs", "ieee", "functional", "non-functional", "ethnography", "uml", "use case", "sequence", "class diagram", "state", "modeling", "module 2"],
         "**Module 2 · Requirements Engineering & System Modeling**\n• **Functional vs Non-Functional**: Functional specifies *what* the system does; Non-functional specifies *constraints* (product, organizational, external).\n• **IEEE 830 SRS**: Must be unambiguous, complete, verifiable, consistent, modifiable, and traceable.\n• **UML 2.0 Views**: Context (boundaries), Interaction (Use Case, Sequence), Structural (Class, Aggregation/Composition), Behavioral (Activity, State Machine)."),
        (["architecture", "mvc", "layered", "repository", "client-server", "pipe", "4+1", "kruchten", "pattern", "observer", "factory", "open source", "gpl", "mit", "module 3"],
         "**Module 3 · Architectural Design & Implementation**\n• **4+1 Views**: Logical, Process, Development, Physical + Scenarios.\n• **Patterns**: MVC (separates Model, View, Controller), Layered (isolates UI/Logic/Data), Repository (shared store), Client-Server, Pipe-and-Filter.\n• **Open Source**: Permissive (MIT/Apache/BSD) vs Copyleft (GPL)."),
        (["test", "verification", "validation", "black-box", "white-box", "equivalence", "boundary", "cyclomatic", "tdd", "quality", "cmmi", "iso", "inspection", "module 4"],
         "**Module 4 · Software Testing & Quality Management**\n• **V&V**: Verification checks conformance to spec (static reviews); Validation checks customer needs (dynamic testing).\n• **Black-Box**: Equivalence Partitioning & Boundary Value Analysis.\n• **White-Box**: Control Flow Graph & McCabe's Cyclomatic Complexity `V(G) = E - N + 2P`.\n• **CMMI Levels**: 1. Initial -> 2. Managed -> 3. Defined -> 4. Quantitatively Managed -> 5. Optimizing."),
        (["project", "risk", "cocomo", "estimation", "cost", "effort", "lehman", "legacy", "evolution", "maintenance", "reengineering", "module 5"],
         "**Module 5 · Project Management & Software Evolution**\n• **Risk Management**: Identify -> Analyze -> Plan (Avoidance, Minimization, Contingency) -> Monitor.\n• **COCOMO II**: `PM = 2.94 * (Size)^B * M`, where `B = 0.91 + 0.01 * Sum(SF)` and `TDEV = 3.67 * (PM)^SE`.\n• **Legacy Systems**: Assessed via Business Value vs System Quality (Scrap, Maintain, Reengineer, Replace)."),
    ]
    matched = [text for keys, text in sections if any(k in q for k in keys)]
    if matched:
        return "\n\n".join(matched)
    return (
        "Here are the 5 **VTU BCS501 Software Engineering** modules I can help you with:\n"
        "• **Module 1**: Software Processes, Waterfall, Spiral, Agile, Scrum & XP\n"
        "• **Module 2**: Functional/Non-functional Requirements, IEEE SRS & UML Modeling\n"
        "• **Module 3**: 4+1 Views, MVC, Layered Architecture & Design Patterns\n"
        "• **Module 4**: Verification/Validation, Black/White-box Testing, TDD & CMMI\n"
        "• **Module 5**: Risk Management, COCOMO II Cost Estimation & Legacy Evolution\n\n"
        "Ask any concept, diagram explanation, numerical formula, or VTU exam question!"
    )


async def answer_student_question(db: Session, question: str) -> dict:
    search_res = global_search(db, question, limit=6)
    hits = search_res["results"]

    modules = db.query(Module).order_by(Module.module_number).all()
    module_summary_text = "\n".join(
        f"- Module {m.module_number}: {m.title} ({m.subtitle})" for m in modules
    )

    db_context_blocks: list[str] = []
    citations: list[dict] = []

    for hit in hits:
        if hit["kind"] == "note":
            n = db.query(Note).filter(Note.id == hit["id"]).first()
            if n:
                db_context_blocks.append(f"[Uploaded Note] {n.title}: {n.description}")
                citations.append({
                    "type": "note",
                    "title": n.title,
                    "url": hit["url"],
                })
        elif hit["kind"] == "paper":
            p = db.query(QuestionPaper).filter(QuestionPaper.id == hit["id"]).first()
            if p:
                db_context_blocks.append(f"[Uploaded PYQ] {p.title} ({p.session} {p.year}, {p.scheme})")
                citations.append({
                    "type": "paper",
                    "title": p.title,
                    "url": hit["url"],
                })
        elif hit["kind"] == "resource":
            r = db.query(Resource).filter(Resource.id == hit["id"]).first()
            if r:
                db_context_blocks.append(f"[Resource] {r.title}: {r.description}")
                citations.append({
                    "type": "resource",
                    "title": r.title,
                    "url": hit["url"],
                })

    llm_answer, mode = await _call_groq_or_llm(question, db_context_blocks, module_summary_text)

    if llm_answer:
        answer_text = llm_answer
    else:
        answer_text = _local_syllabus_fallback(question)
        mode = f"syllabus_fallback ({mode})"

    return {
        "question": question,
        "mode": mode,
        "answer": answer_text,
        "citations": citations[:5],
    }
