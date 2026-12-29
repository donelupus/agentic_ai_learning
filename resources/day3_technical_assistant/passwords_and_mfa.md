# Passwords and Multi-Factor Authentication

## Passwords
Length matters more than complexity. Use a password manager and a unique password for every service. Current NIST guidance advises against forced periodic changes unless there is evidence of compromise.

## Storage
Applications must never store plain-text passwords. Store salted hashes made with a slow algorithm such as Argon2id, scrypt or bcrypt.

## Multi-factor authentication
MFA combines factors: something you know, have or are. FIDO2 security keys and passkeys resist phishing; SMS codes are weaker because of SIM swapping.

## Example policy (fictional company "Acme Robotics")
Passwords have at least 14 characters. Administrators must use a hardware security key.
