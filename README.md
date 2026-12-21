# Student Management System on AWS

A containerized student management web application and cloud-computing project. It provides separate admin, teacher, and student portals for managing academic records, courses, subjects, enrollments, timetables, and leave requests.

> **AWS deployment note:** This repository includes Dockerfiles and a local Docker Compose definition, but does not include AWS infrastructure-as-code or ECS task definitions. The AWS design below is a recommended reference architecture, not a claim that those AWS resources are provisioned by this repository. Update this section with the actual AWS account setup and deployment evidence when available.

## Features

| Portal | Capabilities |
|---|---|
| Admin | Manage accounts, students, teachers, courses, subjects, course-subject assignments, timetables, dashboard statistics, and student/teacher leave decisions |
| Teacher | View assigned courses and timetable; update contact details and password; submit and track leave requests |
| Student | Browse and enroll in courses; view timetable; update contact details and password; submit and track leave requests |

The backend exposes a REST-style API and FastAPI's interactive API documentation at `/docs`. The React client uses session cookies when calling the API.

## Technology

- **Frontend:** React 18 and Vite
- **API:** Python 3.13, FastAPI, SQLAlchemy
- **Database:** PostgreSQL 16; SQLite is a fallback when `DATABASE_URL` is unset, intended for local startup rather than production
- **Containers:** Separate Docker images for the API and Nginx-served frontend
- **Local orchestration:** Docker Compose with PostgreSQL
- **CI:** GitHub Actions currently builds the backend and frontend images; it does not deploy them to AWS

## Application architecture

```text
Browser
  |
  | HTTPS
  v
Application Load Balancer
  |
  v
Frontend ECS service (Nginx + React)
  |                  \
  | static UI         \ /admin, /teacher, /student API requests
  |                    v
  |             Backend ECS service (FastAPI)
  |                    |
  |                    | PostgreSQL connection
  |                    v
  |             Amazon RDS for PostgreSQL
  |
  +-- ECS task images are pulled from Amazon ECR
       Logs go to Amazon CloudWatch
       Runtime secrets are supplied by AWS Secrets Manager
```

In the recommended design, the Application Load Balancer is public, while ECS tasks and RDS are in private subnets. Nginx serves the React application and proxies API paths to the private backend service. Configure ECS Service Connect or AWS Cloud Map so the frontend can resolve the backend service by an internal name. Do not expose the database publicly.

## Recommended AWS services

This is a suitable production-style baseline for a small containerized application and a cloud-computing demonstration. It can be adjusted to match the actual deployment.

| AWS service | Role in the reference design |
|---|---|
| **Amazon ECS with AWS Fargate** | Runs frontend and backend containers without managing EC2 hosts |
| **Amazon ECR** | Stores versioned backend and frontend container images |
| **Amazon RDS for PostgreSQL** | Managed relational database for application records |
| **Amazon VPC** | Isolates public load-balancer subnets from private application and database subnets |
| **Application Load Balancer** | Provides the public HTTPS entry point and forwards traffic to the frontend service |
| **AWS IAM** | Grants narrowly scoped permissions to ECS task execution and application tasks |
| **AWS Secrets Manager** | Stores the database connection string, session secret, and initial admin credentials |
| **Amazon CloudWatch** | Collects container logs and service/database metrics; supports alarms |
| **Amazon Route 53 + AWS Certificate Manager** | Optional DNS name and managed TLS certificate for the load balancer |
| **AWS Budgets** | Helps monitor spending in a student or demonstration account |

### Optional extensions

- **AWS WAF** in front of the load balancer for managed web traffic filtering.
- **Amazon S3** for future document uploads, exports, or backups; the current application does not implement S3 storage.
- **Amazon CloudFront** if the frontend is later hosted as static assets separately from the API.
- **AWS Backup** for centralized backup policies where required.
- **AWS CodePipeline/CodeBuild** or GitHub Actions with AWS OIDC for CI/CD. The workflow currently in the repository only builds images; it does not push to ECR or update ECS.

For a classroom-sized project, avoid adding services without a clear requirement: several AWS services have ongoing costs even when traffic is low.

## Container images

The repository builds two independent images:

```powershell
docker build -t student-management-backend:local .\backend
docker build -t student-management-frontend:local .\frontend
```

The backend image runs Uvicorn and listens on port `8080` by default (or the `PORT` environment variable). The frontend image serves the Vite production build through Nginx and also listens on port `8080`. Nginx proxies API paths to the backend using `BACKEND_URL`.

### Local development

1. Install Python 3.13+, Node.js, npm, and PostgreSQL.
2. Create a PostgreSQL database and configure the backend environment. Example values (replace placeholders and never commit real secrets):

   ```dotenv
   DATABASE_URL=postgresql+psycopg://<user>:<password>@localhost:5432/student_management_sys
   ENVIRONMENT=local
   SESSION_SECRET=<long-random-local-secret>
   ADMIN_USERNAME=<local-admin-name>
   ADMIN_PASSWORD=<strong-local-password>
   ADMIN_EMAIL=<admin-email>
   ```

3. Install and start the backend:

   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   cd app
   uvicorn main:app --reload --port 8000
   ```

4. In a separate terminal, install and start the frontend:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

   Vite runs on `http://localhost:5173` by default and proxies API requests to `http://127.0.0.1:8000`.

5. Open `http://localhost:5173`. FastAPI docs are available at `http://localhost:8000/docs`; the API status endpoint is `http://localhost:8000/api-root`.

The Compose file is intended for local multi-container development and expects `POSTGRES_PASSWORD` in a root `.env.docker` file. Compose does not automatically use that filename for variable interpolation, so pass it explicitly:

```powershell
docker compose --env-file .env.docker up --build
```

In Docker Compose, the backend and frontend listen on container port `8080`, mapped to host ports `8000` and `3000` respectively. The frontend's Nginx proxy reaches the backend at `http://backend:8080`. This is separate from local Vite development, which proxies to `http://127.0.0.1:8000`. Never commit `.env.docker`.

## AWS deployment workflow (reference)

The following is a deployment outline, not an automated script included in this repository:

1. **Network:** Create a VPC with at least two Availability Zones. Place the ALB in public subnets; place ECS tasks and RDS in private subnets. Configure security groups so only the ALB accepts public web traffic, the backend accepts traffic from the frontend service, and RDS accepts PostgreSQL connections only from the backend.
2. **Database:** Create an RDS PostgreSQL instance in private subnets, enable backups, and configure database credentials in Secrets Manager. Set the backend's `DATABASE_URL` to the RDS connection string.
3. **Images:** Create ECR repositories for the backend and frontend. Build and push both images for the target ECS architecture. Use immutable/versioned tags rather than relying on `latest`.
4. **Runtime configuration:** Define ECS task definitions and Fargate services for the frontend and backend. Configure the frontend's `BACKEND_URL` to the internal backend service name and port `8080`. Inject secrets from Secrets Manager; do not put credentials in the image or source control.
5. **Ingress and TLS:** Configure an ALB target group for the frontend container on port `8080`, an HTTPS listener with an ACM certificate, and (optionally) an HTTP-to-HTTPS redirect. Add a Route 53 record if using a custom domain.
6. **Observability:** Send container logs to CloudWatch Logs, add health checks and alarms, and monitor ECS service and RDS health.
7. **Release process:** Deploy a new image tag by updating the ECS service. If automating this, grant CI short-lived AWS access with GitHub OIDC or a dedicated deployment role rather than storing long-lived AWS access keys.
8. **Verify:** Check the ALB health checks, `/api-root`, login, and role-specific workflows. Confirm the application can reach RDS and that session cookies work over HTTPS.

## Configuration and security

The backend reads these environment variables:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLAlchemy database connection string |
| `SESSION_SECRET` | Signs session data; must be a high-entropy secret in AWS |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `ADMIN_EMAIL` | Credentials/contact details used by the initial admin seeding helper |
| `ENVIRONMENT` | Use `local` for local development, `docker` for Compose, and `production` in AWS |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins |
| `PORT` | Backend listen port; defaults to `8080` |

The frontend image uses `BACKEND_URL` for its Nginx API proxy. Keep all database and session secrets on the server side.

Before using real student or staff data:

- Set `ENVIRONMENT=production` in AWS. Production startup requires `DATABASE_URL` and `SESSION_SECRET`; it does not fall back to SQLite or the development session secret.
- Provide `ADMIN_USERNAME`, `ADMIN_PASSWORD`, and `ADMIN_EMAIL` through Secrets Manager if the initial admin should be created. Production skips initial-admin seeding when any are missing.
- The `/admin/seed-default` endpoint is available only in local or Docker development, not in production.
- Verify password hashing and authorization behavior for every protected API route.
- Use HTTPS, least-privilege IAM, private database networking, security groups, and Secrets Manager.
- Enable RDS backups and test recovery. Keep production schema changes in reviewed migrations; the application currently calls SQLAlchemy `create_all()` at startup, which does not migrate existing tables.
- Set explicit allowed origins and review cookie/CORS settings for the final frontend domain.
- Avoid logging passwords, session secrets, database URLs, or sensitive personal information.

## Repository layout

```text
backend/
  app/
    main.py                 FastAPI setup and router registration
    database.py             SQLAlchemy engine and session setup
    models/                 Users, students, teachers, courses, and academic records
    routes/                 Admin, teacher, student, timetable, and leave APIs
  Dockerfile                Backend image
  requirements.txt
frontend/
  src/
    App.jsx                 Session restoration and role-based portal selection
    api.js                  Shared API client
    components/             Portal dashboards and feature screens
  Dockerfile                React build and Nginx runtime image
  nginx.conf                SPA serving and API reverse proxy
docker-compose.yaml         Local PostgreSQL + application services
.github/workflows/ci.yml    Container image build checks
```

## Project status and next steps

- Core admin, teacher, and student workflows are implemented.
- Dockerfiles and a local Compose definition are present.
- GitHub Actions builds the two container images; it does not publish or deploy them.
- AWS infrastructure definitions, ECS task/service configuration, and automated AWS deployment are not present in this repository.
- The backend package metadata and Docker image both target Python `3.13`.
- Add database migrations, automated application tests, deployment health checks, and infrastructure-as-code (for example AWS CDK or CloudFormation) before treating the AWS reference design as reproducible.
