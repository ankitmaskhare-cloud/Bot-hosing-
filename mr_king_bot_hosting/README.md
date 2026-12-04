# MR KING BOT HOSTING — safe starter

This is a first deployable dashboard foundation, not a finished multi-tenant code execution platform.

## Included
- Premium dark orange/red responsive dashboard.
- Telegram token verification via Telegram `getMe`.
- Bot name and username retrieval.
- Encrypted token storage at rest using Fernet.
- SQLite metadata/code storage.
- Code editor with Save.
- Bot list, delete, health and basic console.
- Render Blueprint file.

## Important limitation
The Start/Stop buttons in this starter do **not** execute user-supplied Python. The editor saves code only. Running arbitrary Python submitted through a public web panel is equivalent to giving strangers code execution on your server. It must run in isolated per-bot containers/VMs with strict CPU, memory, filesystem, network and time limits, and a separate worker service. Do not remove this safety boundary or expose a raw `exec()`/shell endpoint.

The starter also has no user accounts. The `PANEL_ACCESS_KEY` is a single private panel gate, not a login system. Do not publish the panel publicly without access control.

## Deploy to Render
1. Create a private GitHub repository and upload these files.
2. In Render, choose **New + → Blueprint** and select the repository.
3. Render reads `render.yaml`. Set `TOKEN_ENCRYPTION_KEY` to a valid Fernet key:
   `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
4. Keep the generated `PANEL_ACCESS_KEY` secret. Enter it in the dashboard using the **Panel Access Key** button.
5. Deploy and open the Render URL.

## Data persistence warning
The default `DATA_DIR=/tmp/mr-king-data` is ephemeral on Render Free. Data may disappear when the service restarts/redeploys. For persistent production data, connect a secured database/storage service and configure backups. Do not store plaintext bot tokens in a public Firebase database.

## Firebase
The supplied Firebase web config is intentionally not embedded into this starter. A web API key is not an admin secret, and the project Realtime Database rules must be reviewed before connecting it. Never put a Firebase service-account private key in browser code or a public repository.

## UptimeRobot
Monitor the public `/api/health` URL. Monitoring can help detect availability but does not guarantee an always-on Render Free instance; free instances may sleep and may have cold-start delays.
