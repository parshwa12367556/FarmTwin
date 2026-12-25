# FarmTwin – Backend

**Project:** FarmTwin – An IoT Enabled Farm Digital Twin  
**Domain:** Smart Agriculture | IoT | Robotics | Digital Twin | AI  
**Backend:** Python + FastAPI  
**ORM:** SQLAlchemy  
**Database Migrations:** Alembic  
**API Style:** REST API  
**Current API Version:** 0.4.0  
**Current Alembic Revision:** `c4d9a7e1f2b3`

---

## 1. Project Overview

The FarmTwin backend is the central software component responsible for managing communication between the farmer dashboard, agricultural robot, sensors, database and other system services.

It provides authenticated APIs, business logic, database operations, monitoring data management, robot management and dashboard information.

The backend is designed with modular architecture, security controls, data integrity, maintainability and future hardware integration in mind.

### Main Responsibilities

- User authentication and authorization.
- Robot and device registration and management.
- Soil monitoring and historical reading management.
- Dashboard data aggregation.
- Database operations and migrations.
- API validation and error handling.
- Security, audit logging and rate limiting.
- Future integration with IoT communication and AI services.

---

## 2. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Backend Framework | FastAPI |
| Database | Existing configured project database |
| ORM | SQLAlchemy |
| Database Migration | Alembic |
| API Format | REST / JSON |
| Authentication | M01 authentication system |
| Testing | Pytest |
| Security Analysis | Bandit |
| Dependency Audit | pip-audit |
| Secret Detection | Gitleaks |

The backend must use the existing approved database configuration. Modules must not introduce separate databases without an approved architectural decision.

---

## 3. Backend Architecture

The backend follows a modular layered architecture.

### Main Layers

1. **API Layer:** Handles HTTP requests, routing and response formatting.
2. **Schema Layer:** Validates incoming requests and outgoing responses.
3. **Service Layer:** Implements business logic and application rules.
4. **Repository Layer:** Handles database access and queries.
5. **Model Layer:** Defines database entities and relationships.
6. **Core Layer:** Provides authentication, authorization, configuration, logging and shared infrastructure.

### Request Flow

```text
Frontend Application
        |
        v
    FastAPI Router
        |
        v
   Authentication
        |
        v
   Authorization
        |
        v
    API Schemas
        |
        v
   Service Layer
        |
        v
  Repository Layer
        |
        v
     SQLAlchemy
        |
        v
      Database
```

The frontend communicates with the backend through APIs. It must not access the database or communicate directly with the ESP32 controller.

---

## 4. Backend Module Structure

FarmTwin backend development is divided into 22 independent functional modules.

| ID | Module | Description |
|---|---|---|
| M01 | Authentication and User Management | Login, users, roles, permissions and sessions |
| M02 | Robot and Device Management | Robot registration, device management and assignment |
| M03 | Main Dashboard | Aggregated dashboard information |
| M04 | Soil Monitoring | Soil sensor readings, calibration and crop profiles |
| M05 | Environmental Monitoring | Environmental sensor information |
| M06 | Robot Movement and Control | Robot movement and control operations |
| M07 | GPS Tracking and Mapping | Robot location and mapping |
| M08 | Smart Irrigation Management | Irrigation management |
| M09 | Water Tank and Flow Management | Tank levels and water flow monitoring |
| M10 | Battery and Solar Power Management | Battery and solar monitoring |
| M11 | Real-Time Digital Twin | Digital representation of the physical robot |
| M12 | IoT and Communication Management | IoT communication and MQTT integration |
| M13 | Alerts and Notification Management | Alerts and notifications |
| M14 | Historical Data and Analytics | Historical readings and analytics |
| M15 | Reports and Export | Reports and data exports |
| M16 | Settings and Configuration | System configuration |
| M17 | Safety and Fault Management | Robot safety and fault management |
| M18 | Testing and System Integration | System-level testing and integration |
| M19 | AI Crop Identification and Disease Detection | Crop and disease identification |
| M20 | AI Pest Identification and Risk Detection | Pest identification and risk analysis |
| M21 | AI Nutrient Deficiency and Fertilizer Recommendation | Nutrient analysis and recommendations |
| M22 | AI Pest and Disease Management Advisory | AI-based agricultural advisory |

### Current Backend Development Status

| Module | Status |
|---|---|
| M01 – Authentication | VERIFIED PASS |
| M02 – Robot and Device Management | VERIFIED PASS |
| M03 – Main Dashboard | VERIFIED PASS |
| M04 – Soil Monitoring | Completion verification reported; final integration evidence to be confirmed |
| M05 – Environmental Monitoring | Not yet verified |
| M06 – Robot Movement and Control | VERIFIED PASS |
| M07–M22 | Not yet verified |

A module status applies only to its documented and tested scope. It does not represent completion of the entire FarmTwin system.

---

## 5. Implemented Module Details

### M01 – Authentication and User Management

Provides:
- User authentication.
- Role-based access control.
- Permission enforcement.
- Session management.
- Token management.
- MFA-related functionality.
- Security controls and audit logging.

### M02 – Robot and Device Management

Provides:
- Robot registration and management.
- Device registration.
- Robot-device associations.
- Device assignment.
- Device credential management.
- Heartbeat processing.
- Device status and history.

### M03 – Main Dashboard

Provides 12 read-only dashboard endpoints under:

`/api/v1/dashboard/`

The dashboard requires authenticated access and the `dashboard:view` permission.

Dashboard sections include:
- Summary.
- Farm overview.
- Robot overview.
- Device overview.
- Soil overview.
- Environmental overview.
- Irrigation overview.
- Water overview.
- Power overview.
- Location overview.
- Alerts overview.
- Recent activities.

The soil overview integrates M04 soil-monitoring information. Other unavailable module integrations must return explicit unavailable or not-integrated states rather than fabricated readings.

### M04 – Soil Monitoring

Provides soil-monitoring functionality, including:
- Soil monitoring data management.
- Soil moisture and pH readings.
- Crop profiles.
- Sensor calibration.
- Reading freshness and stale-data identification.
- Historical soil information.
- Database-backed monitoring operations.
- Integration with the M03 soil overview.

Seven crop profiles are included in the M04 implementation.

Refer to the M04 documentation for exact endpoint contracts, model definitions, calibration rules and supported functionality.

---

## 6. API Documentation

The backend exposes REST APIs through FastAPI.

API documentation is available through the configured FastAPI documentation interface when the application is running.

Typical documentation routes:

- `/docs`
- `/redoc`
- `/openapi.json`

All protected endpoints must enforce the appropriate authentication and permissions.

Refer to individual module API documentation for endpoint details.

---

## 7. Database and Migrations

FarmTwin uses SQLAlchemy for database operations and Alembic for schema migrations.

### Current Migration Revision

`c4d9a7e1f2b3`

### Migration Responsibilities

- Maintain database schema versions.
- Create and update module tables.
- Maintain relationships and constraints.
- Manage indexes.
- Support controlled schema upgrades.
- Preserve data integrity.

### Common Migration Commands

Check the current migration revision:

```bash
alembic current
```

Display migration history:

```bash
alembic history
```

Display the latest migration head:

```bash
alembic heads
```

Apply migrations:

```bash
alembic upgrade head
```

**Important:** Run migrations only with the correct environment and database configuration. Protect existing data and follow the project's backup and recovery procedures.

---

## 8. Installation and Setup

### Prerequisites

- Python version supported by the project's dependency configuration.
- Git.
- Access to the configured database.
- Windows, Linux or macOS development environment.

### Step 1 – Open Backend Directory

```bash
cd backend
```

### Step 2 – Create Virtual Environment

```bash
python -m venv .venv
```

### Step 3 – Activate Virtual Environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, use the project's approved execution-policy workaround or activate the environment through another supported terminal.

### Step 4 – Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 5 – Configure Environment

Create the local environment file using the project's environment example.

Configure the required database, authentication and application settings.

Never commit real passwords, tokens, API keys or other credentials.

### Step 6 – Apply Database Migrations

```bash
alembic upgrade head
```

### Step 7 – Start the Backend

Use the existing application entry point and configured ASGI application.

Example, if the application exposes `app.main:app`:

```bash
uvicorn app.main:app --reload
```

Verify the actual application import path before running this command.

---

## 9. Testing

FarmTwin uses Pytest for automated testing.

Testing must cover:
- Unit tests.
- API tests.
- Service tests.
- Repository tests.
- Database tests.
- Authentication tests.
- Authorization tests.
- Security tests.
- Integration tests.
- Performance tests.
- Regression tests.

### Run Backend Tests

```bash
pytest
```

Run tests with detailed output:

```bash
pytest -v
```

Run a specific module's tests using its actual test directory:

```bash
pytest tests/
```

All tests must be executed against the intended test environment.

Never use production data for ordinary automated testing.

### Latest Reported Regression Evidence

After M04 completion work:

- M04 focused tests: 18 passed.
- Full backend regression: 117 passed.
- Failed tests: 0.
- Existing Starlette/httpx deprecation warning: documented.

These results describe the reported verification run, not a guarantee that every future code revision passes.

---

## 10. Security Verification

Security is a core requirement of FarmTwin.

The backend uses security controls for authentication, authorization, validation, access restrictions, logging and database operations.

### Security Tools

**Bandit**

```bash
bandit -r app
```

**pip-audit**

```bash
pip-audit
```

**Gitleaks**

Run the project's configured Gitleaks worktree and Git-history scans.

### Latest Reported Security Results

| Tool | Result |
|---|---|
| Bandit | 0 issues |
| pip-audit | 0 vulnerabilities |
| Gitleaks worktree | 0 findings |
| Gitleaks Git history | 0 findings |

Security scans must be repeated after relevant code, dependency or configuration changes.

The project-wide Master Security Checklist contains 550 entries across 20 categories. Module-level scan results do not constitute complete project-wide security certification.

SEC-001 through SEC-300 remain subject to the documented BLK-01 blocker.

---

## 11. Configuration and Environment Variables

Environment-specific settings must be maintained in the project's environment configuration.

The `.env.example` file documents the supported configuration variables.

M04 includes four `FT_SOIL_*` configuration settings.

Rules:
- Never store production secrets in source code.
- Never commit the actual `.env` file.
- Validate required configuration during application startup.
- Use safe defaults only where explicitly approved.
- Document newly introduced configuration variables.

---

## 12. Development Guidelines

All backend modules must follow these rules:

1. Preserve the approved architecture.
2. Use modular and maintainable code.
3. Keep API, schema, service and repository responsibilities separate.
4. Enforce authentication and authorization.
5. Validate all incoming data.
6. Avoid fake sensor readings and fabricated results.
7. Maintain database integrity.
8. Use migrations for schema changes.
9. Write automated tests for new functionality.
10. Add negative security and failure tests.
11. Maintain module documentation.
12. Run full backend regression after relevant changes.
13. Preserve previously verified modules.
14. Do not introduce unrelated functionality.
15. Document known limitations and unresolved issues.

A module must not be marked VERIFIED PASS based only on successful basic API tests.

---

## 13. IoT and Hardware Integration

The backend is designed to integrate with the physical FarmTwin agricultural robot.

Planned communication flow:

```text
Physical Sensors
       |
       v
     ESP32
       |
       v
     Wi-Fi
       |
       v
     MQTT Broker
       |
       v
   FarmTwin Backend
       |
       v
     Database
       |
       v
  Farmer Dashboard
```

Robot-control flow:

```text
Farmer Dashboard
       |
       v
   FarmTwin Backend
       |
       v
     MQTT Broker
       |
       v
     ESP32
       |
       v
  Robot Actuators
```

IoT communication, firmware integration and hardware safety must be verified within their respective modules.

Backend authorization must never replace independent physical and firmware safety mechanisms.

---

## 14. Documentation Structure

Backend module documentation is maintained under:

`docs/backend/`

Each module should maintain appropriate documentation covering:

- Module specification.
- Technical architecture.
- API documentation.
- Database design.
- Security controls.
- Test results.
- Implementation record.

### M03 Documentation

- `M03_Module_Specification.md`
- `M03_Technical_Architecture.md`
- `M03_API.md`
- `M03_Database_Design.md`
- `M03_Security_Controls.md`
- `M03_Test_Results.md`
- `M03_Implementation_Record.md`

### M04 Documentation

- `M04_Module_Specification.md`
- `M04_Technical_Architecture.md`
- `M04_API.md`
- `M04_Database_Design.md`
- `M04_Security_Controls.md`
- `M04_Test_Results.md`
- `M04_Implementation_Record.md`

Refer to these documents as the authoritative module-specific implementation and verification records.

---

## 15. Production Readiness

Before production deployment, the backend must undergo complete verification covering:

- Application configuration.
- Database security.
- Authentication and authorization.
- API security.
- IoT communication security.
- Logging and monitoring.
- Backup and recovery.
- Performance and scalability.
- Error handling.
- Hardware integration.
- Deployment configuration.
- Disaster recovery.
- Security checklist completion.
- Field testing and acceptance.

Passing individual module tests does not automatically mean the complete FarmTwin system is production-ready.

---

## 16. Current Development Policy

FarmTwin is being developed as a production-level agricultural technology product.

Development follows a controlled module-by-module approach.

- Complete and verify the current module before starting the next.
- Preserve existing verified functionality.
- Avoid unnecessary architecture changes.
- Maintain implementation and test evidence.
- Do not commit or push without explicit authorization.
- Record blockers and unresolved decisions.
- Keep the approved project scope frozen unless formally changed.

---

## 17. Project Goal

The ultimate objective is to deliver an integrated smart agricultural system in which farmers can:

- Monitor soil and environmental conditions.
- Track agricultural robot location and condition.
- Control robot movement remotely.
- Manage irrigation and water usage.
- Monitor battery and solar power.
- View a real-time Digital Twin.
- Receive agricultural alerts and recommendations.
- Access historical monitoring information.
- Use AI-supported crop-health and agricultural advisory features.

FarmTwin aims to connect physical agricultural operations with a centralized digital monitoring and management platform.

---

**Project:** FarmTwin – An IoT Enabled Farm Digital Twin  
**Backend Documentation:** `backend/README.md`  
**Documentation Directory:** `docs/backend/`
