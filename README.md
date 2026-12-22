# COMP2001 CW2 - Trail App ProfileService

Python Flask REST API, Microsoft SQL Server persistence, Authenticator-based login,
JWT authorisation, Swagger documentation and Docker packaging.

## Scope and assumptions

This repository implements **ProfileService only**, not TrailService, ReviewService,
ActivityService, RecommendationService or PaymentService. The brief requires a relational
database, CRUD stored procedures, a combined view, sample data and JSON REST endpoints.
The local roles are held in `CW2.Member`; passwords are verified by the existing
university Authenticator API and are never stored here.

The Figure 1 and Figure 2 images in the supplied coursework .docx are 1x1-pixel
placeholders, so the product backlog cannot be read from that copy. The endpoint scope is
therefore mapped to the textual requirements in the brief (see `docs/ENDPOINT_MAP.md`).
Check this against the original Figure 2 from the DLE before final submission.

## Repository layout

- `app/` Flask application, API, authentication, validation and SQL Server adapter.
- `sql/` CW2 schema, tables, triggers, view, stored procedures and seed/smoke-test SQL.
- `tests/` isolated unit tests for validation and Authenticator response parsing.
- `docs/` design notes (`DESIGN_NOTES.md`) and the endpoint-to-backlog mapping (`ENDPOINT_MAP.md`).
- `Dockerfile`, `docker-compose.yml` container build and local run configuration.

## Database deployment

Run these scripts in order against your allocated SQL Server database using SSMS or
Azure Data Studio. Use a backup/clean CW2 schema for the initial table script.

1. `sql/01_cw2_schema_tables.sql`
2. `sql/02_cw2_view_trigger.sql`
3. `sql/03_cw2_procedures.sql`
4. `sql/04_seed_and_smoke_tests.sql`
5. `sql/05_crud_trigger_tests.sql` (before/after CRUD and trigger evidence; run batch by batch)

The scripts create the `CW2` schema, separate from the CW1 schema. The `MemberActivity`
primary key is `(MemberID, ActivityTypeID)`. Each column is also a foreign key; neither
foreign key is labelled as an independent primary key in the child table.

## Configure and run locally

1. Install Python 3.12 and Microsoft ODBC Driver 18 for SQL Server.
2. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   # Windows: .venv\\Scripts\\activate
   # Linux/macOS: source .venv/bin/activate
   pip install -r requirements-dev.txt
   ```
3. Copy `.env.example` to `.env` and fill in your actual SQL Server database name,
   username, password and a randomly generated `JWT_SECRET` (32+ characters).
4. Load the environment variables, then run:

   ```bash
   flask --app wsgi run --host 0.0.0.0 --port 8000
   ```

5. Open `http://localhost:8000/api/v1/docs`. Health check: `/health`.

Do not put database credentials or JWT secrets in source code, GitHub or Docker Hub.

## API endpoints

All protected endpoints require `Authorization: Bearer <JWT>`.

| Method | Route | Access |
|---|---|---|
| POST | `/api/v1/auth/login` | Public; verifies with Authenticator |
| POST | `/api/v1/auth/register` | Public; verifies with Authenticator, creates a profile from a username |
| GET | `/api/v1/members` | Admin |
| POST | `/api/v1/members` | Admin |
| GET | `/api/v1/members/{member_id}` | Own profile or Admin |
| PUT | `/api/v1/members/{member_id}` | Own profile or Admin; partial update |
| DELETE | `/api/v1/members/{member_id}` | Own profile or Admin |
| GET | `/api/v1/members/{member_id}/activities` | Own profile or Admin |
| POST | `/api/v1/members/{member_id}/activities` | Own profile or Admin |
| DELETE | `/api/v1/members/{member_id}/activities/{activity_type_id}` | Own profile or Admin |
| GET | `/api/v1/lookups/activity-types` | Authenticated |
| GET | `/api/v1/lookups/locations` | Authenticated |

New users register with `/auth/register`, giving only a username plus their Authenticator
email and password. The email is taken from the verified account and the role is always
`Member`. Admins can create profiles with `POST /members`. A member cannot promote
themselves by submitting `accountRole`.

Email is the identifier that links a Trail App profile to an Authenticator account, so only
an Admin may change it. Members may update username, city and country, and PUT is a partial
update: send only the fields that change.

Seed roles: Grace Hopper and Tim Berners-Lee are `Member`; Ada Lovelace is `Admin` so that
the admin endpoints can be exercised. These roles are Trail App data, not Authenticator
attributes.

## Authenticator integration: mandatory verification before submission

The coursework supplies the endpoint URL and three existing accounts, but the supplied
brief does not document the HTTP method, request field names or exact response JSON.
`app/auth.py` currently uses a POST JSON body with `email` and `password`, and accepts
only explicit success responses shaped as `{ "verified": true }`, `{ "Verified": true }`,
`{ "success": true }`, or `["Verified", "True"]`. This response contract is an
implementation assumption, not a verified fact. Test the endpoint with the university's
documented method/response and update only `_authenticator_accepted` and the request
payload if needed. Do not place the coursework passwords in this repository.

## Tests

Three levels, run in this order:

1. **Unit and route tests (offline, no VPN needed):**
   ```bash
   pytest -q
   ```
   `tests/test_routes.py` exercises every endpoint group with the database and Authenticator
   replaced by fakes. `tests/test_validation.py`, `tests/test_auth.py` and `tests/test_db.py`
   cover validation, Authenticator response parsing and database error mapping.

2. **SQL evidence (VPN and SQL Server):** run `sql/05_crud_trigger_tests.sql` batch by batch and
   screenshot each result grid for the report.

3. **Live check (VPN, deployed API and database):** start the API, then run the script with the
   Table 2 passwords supplied in the environment. Keep the output for the Evaluation section.
   ```bash
   export BASE_URL=http://localhost:8000
   export GRACE_PASSWORD='...'
   export ADA_PASSWORD='...'
   python scripts/live_check.py | tee live_check_output.txt
   ```
   The script creates one test member, checks success and refusal cases across all endpoint
   groups, and deletes the test member at the end. Exit code 0 means every check passed.
   Don't commit the password exports or the output file if it contains anything sensitive.

## Docker

```bash
docker build -t YOUR_DOCKERHUB_USERNAME/trail-profile-service:1.0 .
docker run --env-file .env -p 8000:8000 YOUR_DOCKERHUB_USERNAME/trail-profile-service:1.0
docker login
docker push YOUR_DOCKERHUB_USERNAME/trail-profile-service:1.0
docker pull YOUR_DOCKERHUB_USERNAME/trail-profile-service:1.0
```

Use the exact pushed image name in the report. A successful local build is not evidence
that the image was pushed or pulled from Docker Hub; record those steps separately.

## Security controls included

- Parameterised ODBC calls; procedure identifiers are allow-listed.
- Input validation, bounded request size and JSON-only request parsing.
- Authenticator credential verification; local JWT expiry and signature checks.
- Member self-access checks and Admin role checks.
- Login rate limiting, non-secret environment configuration and no password storage.
- Generic error responses, transaction rollback and security response headers.
- Database constraints, foreign keys, composite primary key and audit logging.
- Container health check and a non-root container user.

This is a coursework-level mitigation set, not a claim of complete OWASP Top 10 compliance.
