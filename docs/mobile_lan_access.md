# Mobile / LAN Access

## LAN Mode

To access the dashboard from a phone or another device on your local network:

```bash
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Then open `http://<your-machine-ip>:8000` from the other device.

## Security Warning

**Only use LAN mode (`0.0.0.0`) on a trusted network.**

The MVP has:

- No authentication
- No HTTPS
- Read access to all registered project folders
- Protected file name hiding (but metadata is still visible)

Do **not** expose this app to the public internet. Do not port-forward without adding authentication and TLS first.

## Recommended Practices

- Use your home Wi-Fi or a trusted VLAN only
- Stop the server when not in use
- Keep the default `127.0.0.1` bind for daily development
- Review registered project paths — they should not point to sensitive system directories
