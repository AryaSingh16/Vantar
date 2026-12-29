# Event Schema (v1.0)

## Canonical NormalizedEvent
All events passing through Vantar are mapped to a canonical schema before being persisted or analyzed.

### Schema Fields
- `id` (UUID): Unique event identifier
- `timestamp` (ISO8601): When the event occurred
- `event_type` (String): Categorization (e.g., AUTH, TRANSACTION)
- `entity_id` (String): The primary subject of the event (e.g., user_123)
- `session_id` (String, Optional): Associated session identifier
- `source_ip` (String, Optional): Originating IP address
- `device_id` (String, Optional): Client device fingerprint
- `payload` (JSON): Raw domain-specific data

## Event Types

### 1. Auth Events (`vantar.events.auth`)
Login attempts, MFA challenges, password resets.
- Details: `status` (SUCCESS, FAILED), `auth_method` (PASSWORD, BIOMETRIC, OTP)

### 2. Device Events (`vantar.events.device`)
New device registrations, hardware changes, OS updates.
- Details: `os_version`, `browser`, `is_rooted`

### 3. Endpoint Events (`vantar.events.endpoint`)
Malware detections, unusual process executions on internal endpoints.
- Details: `process_name`, `hash`, `severity`

### 4. Network Events (`vantar.events.network`)
VPN logins, proxy usage, unusual port access.
- Details: `destination_ip`, `bytes_transferred`, `protocol`

### 5. Transaction Events (`vantar.events.transaction`)
Fund transfers, payments, card authorizations.
- Details: `amount`, `currency`, `beneficiary_account`, `channel` (WEB, MOBILE)

### 6. Account Events (`vantar.events.account`)
Profile updates, limit changes, credential modifications.
- Details: `field_changed`, `old_value`, `new_value`

### 7. Threat Events (`vantar.events.threat`)
Threat intelligence matches (e.g., known bad IP).
- Details: `indicator_type`, `value`, `confidence`

### 8. Alert Events (`vantar.events.alert`)
Internal system alerts.
- Details: `rule_id`, `description`

## Validation Rules
- All `timestamps` must be UTC.
- `id` must be a valid UUIDv4.
- `payload` must not exceed 10KB.

## Schema Evolution Strategy
Schemas are versioned. Backwards incompatible changes require incrementing the major version and standing up a new transformation pipeline.
