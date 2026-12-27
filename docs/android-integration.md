# IRIS Android integration contract

This document is the backend contract for the later Android integration. The existing Android application is intentionally unchanged.

## Base requirements

- Use HTTPS only outside local development.
- Send `Authorization: Bearer <access-token>` to protected endpoints when API token protection is enabled.
- Never embed a permanent provider API key or long-lived server secret in the APK.
- Keep the current mock provider for offline development and CI.

## Endpoints

| Purpose | Method | Path |
|---|---|---|
| Health | GET | `/health` |
| IRIS identity | GET | `/v1/identity` |
| Chat | POST | `/v1/chat` |
| Wake-word text check | POST | `/v1/voice/wake` |
| Voice command transcript | POST | `/v1/voice/command` |
| Expertise catalog | GET | `/v1/expertise/modules` |

Chat request example:

```json
{
  "message": "Merhaba IRIS",
  "conversation_id": "optional-stable-conversation-id"
}
```

The backend voice endpoint accepts recognized text, not raw audio. Android remains responsible for permission prompts, speech recognition, optional on-device wake-word detection, speaker verification, and text-to-speech playback. Always-on microphone use must be opt-in, visible, and easy to disable.

## Security boundary

The current bearer-token guard is a deployment gate, not a complete account system. Before public production, add authenticated user identity and owner scoping, TLS termination, token rotation, rate limiting, encrypted storage/backups, and retention/deletion controls. Do not enable real-money trading through this API.
