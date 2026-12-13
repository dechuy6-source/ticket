# Bloxfruit Ticket Bot — Railway

## Deploy
1. Upload this project to a GitHub repository.
2. In Railway, create a new project and deploy from that GitHub repository.
3. In the service's **Variables** tab, add:
   - `TOKEN`: Discord bot token (required)
   - `GUILD_ID`: Discord server ID (optional; defaults to the ID configured in `bot.py`)
   - `STAFF_ROLE_ID`: Staff role ID (optional; defaults to the ID configured in `bot.py`)
   - `BANNER_URL`: Panel banner image URL (optional)
4. Railway detects `requirements.txt` and uses `railway.json` to start `python bot.py`.

## Discord permissions
Invite the bot to the target server with permissions to view channels, send messages,
embed links, attach files, read message history, manage channels, and manage roles as
needed. The bot needs permission to create the `Tickets` category and ticket channels.
Enable the `applications.commands` scope when inviting it.

## Notes
- Do not commit your real bot token. Set it only in Railway Variables.
- `prices.json` and `state.json` are generated automatically at runtime.
- Railway's local filesystem is ephemeral unless a Volume is attached. Attach a Volume
  and set `PRICES_FILE` to a path on that Volume if you need edited prices and ticket
  numbering to persist across redeploys/restarts.
