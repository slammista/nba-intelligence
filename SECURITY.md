# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| latest  | Yes       |

## Reporting a Vulnerability

If you discover a security vulnerability in NBA Intelligence, please report it responsibly.

**Do NOT open a public GitHub issue for security vulnerabilities.**

### How to Report

1. Email: matteoaslam96@gmail.com
2. Subject: `[SECURITY] NBA Intelligence — <brief description>`
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

### Response Timeline

- Acknowledgement within 48 hours
- Status update within 7 days
- Fix target: within 30 days for critical, 90 days for moderate

### Scope

**In scope:**
- SQL injection, XSS, CSRF in the FastAPI backend or Next.js frontend
- Authentication/authorization bypass
- Sensitive data exposure (API keys, Supabase credentials)
- Server-side request forgery (SSRF)

**Out of scope:**
- Denial of service attacks
- Rate limiting bypass on public read-only endpoints
- Issues in third-party dependencies (report to them directly)
- Basketball-Reference or HoopsHype scraping ethics (we follow their ToS)

### Data

This project uses publicly available NBA statistics data. No user personal data is stored.
