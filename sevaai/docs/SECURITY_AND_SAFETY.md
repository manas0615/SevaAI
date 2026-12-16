# SEVAAI – SECURITY & SAFETY

---

# 1. PROMPT INJECTION DEFENSE

- User query never directly injected into system instructions.
- System prompt must precede user input.
- Strip suspicious instructions from query.

---

# 2. RATE LIMITING

Implement basic rate limiting per IP.

---

# 3. PASSWORD SECURITY

- bcrypt hashing
- Minimum password length: 8

---

# 4. CORS

Allow only Amplify domain.

---

# 5. ENV SECRETS

Never hardcode:
- AWS keys
- JWT secret
- OpenSearch credentials

---

# 6. OPENSEARCH ACCESS

Use IAM-based or secured credentials.

---

END OF SECURITY_AND_SAFETY