# Universal Software Security Framework V1.0 – 300 Security Requirements (Checklist)

| Field | Value |
|---|---|
| Document ID | SEC-CHK |
| Title | Universal Security Checklist |
| Version | 1.0.0 |
| Status | Approved baseline – source text received |
| Date | 2026-12-25 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Placeholder created; checklist text not received (BLK-01) |
| 1.0.0 | 2026-12-25 | Developer | Replaced placeholder with the exact Universal Software Security Framework V1.0 checklist (25 categories, 300 requirements). BLK-01 resolved for the checklist text. |

## 1. Rules

1. The 300 requirements below come from the owner-provided Universal Software
   Security Framework V1.0. Their wording is preserved.
2. Control IDs map directly to checklist item numbers: SEC-001 is item 1,
   SEC-300 is item 300.
3. Applicability and verification are recorded in
   `03_SECURITY_CONTROL_REGISTER.csv`. A control is not verified only because
   it appears in this checklist.
4. FarmTwin-specific controls SEC-301..SEC-363 are in
   `02_FARMTWIN_SECURITY_REQUIREMENTS.md`.

## 2. Secure architecture and project planning

| ID | Requirement |
|---|---|
| SEC-001 | Follow security-by-design principles. |
| SEC-002 | Follow privacy-by-design principles. |
| SEC-003 | Perform application threat modelling. |
| SEC-004 | Identify critical assets and sensitive information. |
| SEC-005 | Document application trust boundaries. |
| SEC-006 | Identify all external integrations. |
| SEC-007 | Follow the principle of least privilege. |
| SEC-008 | Apply deny-by-default security policies. |
| SEC-009 | Implement defense-in-depth. |
| SEC-010 | Separate development, testing, staging and production environments. |
| SEC-011 | Define security acceptance criteria before development. |
| SEC-012 | Maintain security architecture and data flow documentation. |

## 3. Authentication security

| ID | Requirement |
|---|---|
| SEC-013 | Implement server-side authentication. |
| SEC-014 | Protect every endpoint that requires authentication. |
| SEC-015 | Hash passwords using Argon2id or appropriately configured bcrypt. |
| SEC-016 | Never store passwords in plain text. |
| SEC-017 | Enforce appropriate password strength and screen for compromised passwords. |
| SEC-018 | Implement secure email verification where applicable. |
| SEC-019 | Implement secure password reset with expiring, single-use tokens. |
| SEC-020 | Prevent account enumeration. |
| SEC-021 | Prevent brute-force and credential stuffing attacks. |
| SEC-022 | Implement multi-factor authentication for privileged accounts. |
| SEC-023 | Require re-authentication for sensitive operations. |
| SEC-024 | Implement secure account recovery and account deactivation. |

## 4. Authorization and access control

| ID | Requirement |
|---|---|
| SEC-025 | Implement role-based access control (RBAC). |
| SEC-026 | Enforce permissions on the backend. |
| SEC-027 | Protect administrative routes. |
| SEC-028 | Implement object-level authorization. |
| SEC-029 | Implement function-level authorization. |
| SEC-030 | Implement field-level authorization where required. |
| SEC-031 | Validate ownership of requested records. |
| SEC-032 | Prevent insecure direct object references (IDOR/BOLA). |
| SEC-033 | Prevent horizontal privilege escalation. |
| SEC-034 | Prevent vertical privilege escalation. |
| SEC-035 | Never trust client-supplied permissions or roles. |
| SEC-036 | Revoke outdated permissions and periodically review privileged access. |

## 5. Session and token security

| ID | Requirement |
|---|---|
| SEC-037 | Generate cryptographically secure session identifiers. |
| SEC-038 | Configure session expiration and inactivity timeouts. |
| SEC-039 | Prevent session fixation. |
| SEC-040 | Prevent session hijacking. |
| SEC-041 | Implement server-side session revocation. |
| SEC-042 | Invalidate appropriate sessions after password changes. |
| SEC-043 | Rotate refresh tokens and detect token reuse where applicable. |
| SEC-044 | Validate JWT signatures and restrict accepted algorithms. |
| SEC-045 | Validate JWT expiration, issuer, audience and required claims. |
| SEC-046 | Keep sensitive authentication tokens out of browser localStorage. |
| SEC-047 | Configure HttpOnly, Secure and appropriate SameSite cookies. |
| SEC-048 | Implement secure logout and prevent token exposure in URLs and logs. |

## 6. Input validation and injection prevention

| ID | Requirement |
|---|---|
| SEC-049 | Validate all user input against strict server-side schemas. |
| SEC-050 | Validate request bodies, parameters and relevant headers. |
| SEC-051 | Reject malformed input and unauthorized fields. |
| SEC-052 | Enforce input length, range, format and payload-size limits. |
| SEC-053 | Prevent SQL injection through parameterized queries. |
| SEC-054 | Prevent NoSQL injection where applicable. |
| SEC-055 | Prevent operating system command injection. |
| SEC-056 | Prevent server-side template injection. |
| SEC-057 | Prevent LDAP and XML External Entity (XXE) injection where applicable. |
| SEC-058 | Prevent mass assignment vulnerabilities. |
| SEC-059 | Prevent insecure deserialization and unsafe expression evaluation. |
| SEC-060 | Prevent path traversal, CRLF injection and HTTP parameter pollution. |

## 7. Frontend and browser security

| ID | Requirement |
|---|---|
| SEC-061 | Prevent stored cross-site scripting (XSS). |
| SEC-062 | Prevent reflected cross-site scripting. |
| SEC-063 | Prevent DOM-based cross-site scripting. |
| SEC-064 | Apply context-appropriate output encoding. |
| SEC-065 | Sanitize untrusted HTML. |
| SEC-066 | Prevent Cross-Site Request Forgery (CSRF). |
| SEC-067 | Configure Content Security Policy (CSP). |
| SEC-068 | Prevent clickjacking using CSP frame-ancestors. |
| SEC-069 | Configure HSTS and other appropriate browser security headers. |
| SEC-070 | Implement Subresource Integrity (SRI) for suitable external resources. |
| SEC-071 | Prevent open redirects and validate cross-window communication. |
| SEC-072 | Prevent sensitive information exposure in frontend bundles, caches and source maps. |

## 8. API security

| ID | Requirement |
|---|---|
| SEC-073 | Maintain an inventory of all API endpoints. |
| SEC-074 | Implement endpoint-specific rate limiting. |
| SEC-075 | Apply appropriate per-user, per-IP and per-device limits. |
| SEC-076 | Prevent rate-limit bypass through manipulated proxy headers. |
| SEC-077 | Configure request and connection timeouts. |
| SEC-078 | Enforce request-size and resource-consumption limits. |
| SEC-079 | Configure restrictive CORS policies. |
| SEC-080 | Prevent Server-Side Request Forgery (SSRF) and DNS rebinding. |
| SEC-081 | Prevent HTTP request smuggling and Host header attacks. |
| SEC-082 | Protect internal, undocumented and deprecated API versions. |
| SEC-083 | Ensure security-critical checks fail closed. |
| SEC-084 | Implement bounded pagination, retries and concurrency limits. |

## 9. GraphQL, WebSocket and integration security

| ID | Requirement |
|---|---|
| SEC-085 | Authenticate GraphQL requests. |
| SEC-086 | Enforce GraphQL object-level and field-level permissions. |
| SEC-087 | Limit GraphQL query depth and complexity. |
| SEC-088 | Restrict unnecessary GraphQL introspection based on deployment requirements. |
| SEC-089 | Authenticate WebSocket connections. |
| SEC-090 | Validate WebSocket origins and messages. |
| SEC-091 | Enforce permissions throughout WebSocket sessions. |
| SEC-092 | Limit WebSocket connections and message sizes. |
| SEC-093 | Verify webhook signatures. |
| SEC-094 | Prevent webhook replay attacks. |
| SEC-095 | Validate third-party API responses. |
| SEC-096 | Configure external API usage quotas and spending caps. |

## 10. File upload and storage security

| ID | Requirement |
|---|---|
| SEC-097 | Maintain an approved file-type allowlist. |
| SEC-098 | Validate file extensions, MIME types, signatures and actual structure. |
| SEC-099 | Reject executable and unsupported files. |
| SEC-100 | Prevent malicious filename manipulation and double extensions. |
| SEC-101 | Generate safe server-side filenames. |
| SEC-102 | Prevent directory traversal during file processing. |
| SEC-103 | Configure file-size, file-count and storage limits. |
| SEC-104 | Scan and quarantine suspicious files where appropriate. |
| SEC-105 | Store uploaded files outside executable web directories. |
| SEC-106 | Prevent unauthorized downloads and public exposure of sensitive files. |
| SEC-107 | Prevent decompression bombs, unsafe macros and CSV formula injection. |
| SEC-108 | Enforce secure file retention, compression and deletion policies. |

## 11. Database security

| ID | Requirement |
|---|---|
| SEC-109 | Prevent unnecessary public database exposure. |
| SEC-110 | Restrict database network access. |
| SEC-111 | Use least-privilege application database accounts. |
| SEC-112 | Separate administrative, migration and application database accounts. |
| SEC-113 | Implement row-level security (RLS) where appropriate. |
| SEC-114 | Test database permissions using restricted accounts. |
| SEC-115 | Prevent cross-user and cross-tenant data leakage. |
| SEC-116 | Encrypt sensitive database communications and stored data. |
| SEC-117 | Enforce database constraints and referential integrity. |
| SEC-118 | Prevent duplicate critical records using uniqueness constraints. |
| SEC-119 | Implement secure transactions, locking and rollback behavior. |
| SEC-120 | Protect database credentials, backups, exports and migration scripts. |

## 12. Secrets and credential management

| ID | Requirement |
|---|---|
| SEC-121 | Remove hardcoded API keys. |
| SEC-122 | Remove hardcoded passwords and database credentials. |
| SEC-123 | Remove hardcoded JWT secrets and encryption keys. |
| SEC-124 | Keep confidential API secrets server-side. |
| SEC-125 | Exclude real .env files from Git. |
| SEC-126 | Maintain a safe .env.example containing placeholders. |
| SEC-127 | Scan the complete accessible codebase for secrets. |
| SEC-128 | Scan Git history, branches and tags for exposed credentials. |
| SEC-129 | Scan frontend bundles, logs and deployment artifacts for secrets. |
| SEC-130 | Implement secure secret management and credential rotation. |
| SEC-131 | Revoke compromised credentials and remove default credentials. |
| SEC-132 | Add automated secret scanning to pre-commit hooks and CI/CD pipelines. |

## 13. Cryptography and data protection

| ID | Requirement |
|---|---|
| SEC-133 | Use established cryptographic libraries. |
| SEC-134 | Never create custom encryption algorithms. |
| SEC-135 | Use cryptographically secure random number generators. |
| SEC-136 | Use approved encryption algorithms. |
| SEC-137 | Avoid deprecated cryptographic algorithms. |
| SEC-138 | Use appropriate encryption key lengths. |
| SEC-139 | Protect encryption keys separately from encrypted data. |
| SEC-140 | Establish encryption key rotation and retirement procedures. |
| SEC-141 | Encrypt sensitive data at rest. |
| SEC-142 | Encrypt sensitive data in transit. |
| SEC-143 | Use constant-time comparisons for sensitive cryptographic values. |
| SEC-144 | Prevent insecure certificate validation and unsafe TLS configurations. |

## 14. Business logic security

| ID | Requirement |
|---|---|
| SEC-145 | Validate business rules on the backend. |
| SEC-146 | Prevent unauthorized workflow execution. |
| SEC-147 | Prevent users from skipping mandatory approval stages. |
| SEC-148 | Prevent unauthorized transaction-state manipulation. |
| SEC-149 | Prevent duplicate form submissions. |
| SEC-150 | Implement idempotency for critical operations. |
| SEC-151 | Prevent race conditions in sensitive operations. |
| SEC-152 | Prevent time-of-check to time-of-use (TOCTOU) vulnerabilities. |
| SEC-153 | Prevent concurrent unauthorized operations. |
| SEC-154 | Verify calculations on the backend. |
| SEC-155 | Prevent client-side manipulation of prices, quantities and permissions. |
| SEC-156 | Test business logic against malicious, unexpected and boundary-value inputs. |

## 15. Payment and financial security (applicable to payment features)

| ID | Requirement |
|---|---|
| SEC-157 | Verify payment amounts on the backend. |
| SEC-158 | Verify payment currency and transaction references. |
| SEC-159 | Never trust frontend payment-success messages. |
| SEC-160 | Verify payment-provider responses and webhook signatures. |
| SEC-161 | Prevent duplicate payments using durable idempotency. |
| SEC-162 | Prevent unauthorized refunds and financial modifications. |
| SEC-163 | Prevent payment replay and concurrent execution attacks. |
| SEC-164 | Reconcile uncertain payment outcomes before retrying. |
| SEC-165 | Use decimal arithmetic and approved rounding rules. |
| SEC-166 | Implement independent approval for high-risk financial operations where appropriate. |
| SEC-167 | Preserve traceable financial records and authorized correction procedures. |
| SEC-168 | Follow applicable payment security and regulatory requirements. |

## 16. Dependency and software supply chain security

| ID | Requirement |
|---|---|
| SEC-169 | Audit all direct dependencies. |
| SEC-170 | Audit all transitive dependencies. |
| SEC-171 | Scan packages for known CVEs. |
| SEC-172 | Update vulnerable and unsupported dependencies. |
| SEC-173 | Remove verified unused packages. |
| SEC-174 | Prevent dependency confusion attacks. |
| SEC-175 | Prevent package typosquatting. |
| SEC-176 | Prevent AI-generated package slopsquatting. |
| SEC-177 | Verify package names, publishers and repository provenance. |
| SEC-178 | Maintain dependency lockfiles and integrity hashes. |
| SEC-179 | Review package installation scripts and third-party SDK permissions. |
| SEC-180 | Generate a Software Bill of Materials (SBOM). |

## 17. GitHub and CI/CD security

| ID | Requirement |
|---|---|
| SEC-181 | Protect production and main branches. |
| SEC-182 | Require appropriate pull request reviews. |
| SEC-183 | Require mandatory automated security checks. |
| SEC-184 | Apply least-privilege repository and CI/CD permissions. |
| SEC-185 | Audit third-party GitHub Actions. |
| SEC-186 | Pin third-party GitHub Actions to verified full commit SHAs. |
| SEC-187 | Prevent untrusted pull requests from accessing secrets. |
| SEC-188 | Prevent unsafe execution of untrusted workflow inputs. |
| SEC-189 | Protect deployment credentials and build artifacts. |
| SEC-190 | Use isolated development, staging and production pipelines. |
| SEC-191 | Prevent failed security checks from allowing deployment. |
| SEC-192 | Implement authorized deployment, artifact verification and secure rollback procedures. |

## 18. AI, ML and AI agent security (applicable to AI features)

| ID | Requirement |
|---|---|
| SEC-193 | Mitigate direct prompt injection. |
| SEC-194 | Mitigate indirect prompt injection. |
| SEC-195 | Treat retrieved documents and AI outputs as untrusted data. |
| SEC-196 | Prevent sensitive information leakage through AI responses. |
| SEC-197 | Prevent cross-user and cross-tenant AI retrieval leakage. |
| SEC-198 | Prevent unauthorized data transmission to AI providers. |
| SEC-199 | Prevent unsafe execution of AI-generated code, SQL and shell commands. |
| SEC-200 | Restrict AI agents using tool allowlists and least-privilege permissions. |
| SEC-201 | Enforce authorization outside the AI model. |
| SEC-202 | Require authorized human approval for sensitive agent actions. |
| SEC-203 | Implement token limits, computational limits and AI spending caps. |
| SEC-204 | Protect model artifacts, training data, conversation history and retrieval databases against tampering and poisoning. |

## 19. Mobile and desktop application security (applicable to mobile/desktop apps)

| ID | Requirement |
|---|---|
| SEC-205 | Store sensitive tokens using operating-system secure storage. |
| SEC-206 | Avoid hardcoded credentials in application binaries. |
| SEC-207 | Validate application permissions and request only necessary access. |
| SEC-208 | Protect local application databases. |
| SEC-209 | Prevent sensitive data exposure through application logs. |
| SEC-210 | Validate deep links, custom URL schemes and inter-process communication. |
| SEC-211 | Verify TLS certificates correctly. |
| SEC-212 | Protect application update mechanisms. |
| SEC-213 | Sign application packages and release binaries where supported. |
| SEC-214 | Prevent unsafe execution of downloaded content. |
| SEC-215 | Protect local files and application caches. |
| SEC-216 | Review platform-specific security requirements for Android, iOS, Windows, macOS and Linux as applicable. |

## 20. Cloud and production infrastructure security

| ID | Requirement |
|---|---|
| SEC-217 | Enforce HTTPS in production. |
| SEC-218 | Configure secure TLS settings. |
| SEC-219 | Monitor TLS certificate and domain expiration. |
| SEC-220 | Protect domain and DNS administration accounts. |
| SEC-221 | Prevent DNS and subdomain takeover. |
| SEC-222 | Configure appropriate network firewalls. |
| SEC-223 | Restrict unnecessary public ports and services. |
| SEC-224 | Protect SSH and administrative access. |
| SEC-225 | Disable production debug mode. |
| SEC-226 | Protect staging environments and sensitive storage buckets. |
| SEC-227 | Apply least-privilege cloud IAM permissions and mandatory privileged-account MFA. |
| SEC-228 | Scan infrastructure configurations, containers and operating systems for vulnerabilities. |

## 21. Error handling and information leakage

| ID | Requirement |
|---|---|
| SEC-229 | Implement centralized exception handling. |
| SEC-230 | Prevent production stack trace exposure. |
| SEC-231 | Prevent internal file path exposure. |
| SEC-232 | Prevent database query and connection-string exposure. |
| SEC-233 | Prevent environment-variable exposure. |
| SEC-234 | Prevent passwords, tokens, OTPs and secrets from appearing in logs. |
| SEC-235 | Prevent unnecessary personal and financial information in diagnostic logs. |
| SEC-236 | Return appropriate HTTP status codes. |
| SEC-237 | Implement safe and consistent public error messages. |
| SEC-238 | Use request and correlation IDs. |
| SEC-239 | Store detailed diagnostics in protected server-side logging systems. |
| SEC-240 | Ensure unexpected failures leave security-critical operations in a safe state. |

## 22. Audit logging and security monitoring

| ID | Requirement |
|---|---|
| SEC-241 | Implement structured application and security audit logging. |
| SEC-242 | Record successful and failed authentication attempts. |
| SEC-243 | Record unauthorized access attempts. |
| SEC-244 | Record sensitive role and permission changes. |
| SEC-245 | Record critical transactions and administrative actions. |
| SEC-246 | Protect audit logs against unauthorized modification and deletion. |
| SEC-247 | Establish appropriate log retention policies. |
| SEC-248 | Implement uptime and availability monitoring. |
| SEC-249 | Monitor API error rates and response times. |
| SEC-250 | Monitor CPU, memory, database and storage utilization. |
| SEC-251 | Detect abnormal API usage and suspicious authentication activity. |
| SEC-252 | Configure security, infrastructure and spending alerts. |

## 23. Privacy and personal data security

| ID | Requirement |
|---|---|
| SEC-253 | Collect only necessary personal information. |
| SEC-254 | Classify sensitive and confidential data. |
| SEC-255 | Document personal data processing and data flows. |
| SEC-256 | Implement appropriate form consent management. |
| SEC-257 | Implement cookie consent preferences where applicable. |
| SEC-258 | Separate optional marketing consent from essential processing. |
| SEC-259 | Prevent unnecessary tracking by third-party SDKs. |
| SEC-260 | Implement appropriate personal data access, correction and deletion requests. |
| SEC-261 | Establish data retention and secure disposal policies. |
| SEC-262 | Implement applicable age verification and parental consent. |
| SEC-263 | Implement unsubscribe links for marketing communications. |
| SEC-264 | Follow applicable privacy, data protection and breach notification requirements. |

## 24. Backup and disaster recovery

| ID | Requirement |
|---|---|
| SEC-265 | Implement automated backups. |
| SEC-266 | Encrypt sensitive backup files. |
| SEC-267 | Restrict access to backup files. |
| SEC-268 | Protect backups against unauthorized deletion. |
| SEC-269 | Maintain isolated or immutable backups where appropriate. |
| SEC-270 | Establish backup retention policies. |
| SEC-271 | Verify backup integrity. |
| SEC-272 | Regularly test backup restoration in isolated environments. |
| SEC-273 | Prevent accidental restoration over production data. |
| SEC-274 | Implement point-in-time recovery where required. |
| SEC-275 | Establish recovery time objectives and recovery point objectives. |
| SEC-276 | Document and periodically test disaster recovery procedures. |

## 25. Incident response and security maintenance

| ID | Requirement |
|---|---|
| SEC-277 | Establish a security incident response plan. |
| SEC-278 | Define incident severity and escalation procedures. |
| SEC-279 | Establish emergency credential rotation procedures. |
| SEC-280 | Establish compromised-account recovery procedures. |
| SEC-281 | Establish vulnerability disclosure procedures. |
| SEC-282 | Maintain a vulnerability register. |
| SEC-283 | Define security patch remediation deadlines. |
| SEC-284 | Conduct periodic permission and configuration reviews. |
| SEC-285 | Detect unauthorized production configuration changes. |
| SEC-286 | Establish emergency shutdown and feature-disable procedures. |
| SEC-287 | Conduct post-incident root cause analysis. |
| SEC-288 | Periodically test incident response and security alerting procedures. |

## 26. Security testing and production acceptance

| ID | Requirement |
|---|---|
| SEC-289 | Conduct security architecture and threat model reviews. |
| SEC-290 | Conduct manual security code reviews. |
| SEC-291 | Conduct Static Application Security Testing (SAST). |
| SEC-292 | Conduct authorized Dynamic Application Security Testing (DAST). |
| SEC-293 | Conduct Software Composition Analysis (SCA). |
| SEC-294 | Conduct automated secrets scanning. |
| SEC-295 | Test authentication, authorization and privilege boundaries. |
| SEC-296 | Test injections, malicious inputs and unsafe file uploads. |
| SEC-297 | Test concurrency, resource limits and critical business operations. |
| SEC-298 | Conduct independent AI-assisted security reviews and verify findings. |
| SEC-299 | Add regression tests for resolved vulnerabilities and run the complete test suite. |
| SEC-300 | Block production deployment when mandatory security requirements fail or Critical and High severity findings remain unresolved. |
