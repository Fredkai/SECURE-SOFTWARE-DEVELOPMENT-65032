
Kayitare Fred
Album: 65032
Secure Software Development 
Secure Campus is a university course registration system that allows students to enroll in courses and view their schedules securely. Registrars can publish courses, manage academic information and review security logs.

Technologies Used

- Frontend: HTML and CSS
- Backend: Python
- Database: SQLite
- Version Control: Git and GitHub
- CI/CD: GitHub Actions

Security Measures Implemented

- Argon2id: Secure password hashing.
- Multi-Factor Authentication (MFA): Additional verification using an authenticator application.
- Role-Based Access Control (RBAC): Different permissions for students and registrars.
- Session Management: Automatic session expiration after 15 minutes.
- Rate Limiting: Restricts repeated failed login attempts.
- SQL Injection Prevention: Parameterized database queries.
- Input Validation: Rejects invalid user input.
- Audit Logging: Records security events and unauthorized access attempts.
- Automated Security Testing: Bandit, pip-audit and detect-secrets integrated with GitHub Actions.


Testing Results

- 35 automated tests passed.
- Zero reported Bandit findings.
- Zero detected secrets.
- No known vulnerabilities in audited Python dependencies.
- Successful GitHub Actions workflow.
SecureCampus demonstrates secure software development principles through authentication, authorization, data protection, automated testing and continuous security verification.
