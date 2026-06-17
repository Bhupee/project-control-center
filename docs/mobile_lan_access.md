# Mobile and LAN Access

Project Control Center binds to **`0.0.0.0:3030`** by default so you can open it from other devices on your local network (phone, tablet, another PC).

## Quick access

1. Start the app: `make run`
2. Find your PC's LAN IP, e.g. `192.168.1.42`:
   ```bash
   hostname -I
   ```
3. On your phone (same Wi‑Fi), open:
   ```
   http://192.168.1.42:3030
   ```

Replace the IP with your machine's address.

## Security warnings

The MVP has **no authentication**. Anyone who can reach the port can:

- View all registered project metadata and scans
- Read safe file previews and search results
- See git status and task markers

**Do not expose port 3030 to the public internet** without a reverse proxy, firewall rules, and authentication (planned future scope).

Recommended use:

- Trusted home or lab Wi‑Fi only
- Firewall blocking WAN access to 3030
- Register only projects you are willing to inspect from that network

## Firewall (Ubuntu)

If ufw is enabled, allow from LAN only (example):

```bash
sudo ufw allow from 192.168.0.0/16 to any port 3030 proto tcp
```

Adjust the subnet to match your network.

## Mobile browser notes

- Layout is responsive enough for read-only inspection; no dedicated PWA in MVP
- File tree filters and mindmap preview may be cramped on small screens
- Copy-to-clipboard for mindmap/file path requires a secure context (HTTPS or localhost) on some browsers; LAN HTTP may fall back to manual copy

## Localhost-only mode

To disable LAN access and bind localhost only:

```bash
flask --app app run --host 127.0.0.1 --port 3030
```

## Future improvements

See [docs/future_scope.md](future_scope.md): authentication, PWA/mobile polish, systemd service.
