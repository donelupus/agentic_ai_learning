# Web Application Security

## SQL injection
Untrusted input changes the meaning of a database query. Prevent it with parameterized queries.

```python
cursor.execute("SELECT * FROM users WHERE name = ?", (name,))
```

## Cross-site scripting (XSS)
An attacker's script runs in another user's browser. Escape output for its context and set a Content Security Policy.

## Cross-site request forgery (CSRF)
A malicious site makes a logged-in user's browser send an unwanted request. Use anti-CSRF tokens and SameSite cookies.

## Broken access control
Check permissions on the server for every request. Hiding a button in the user interface is not protection.
