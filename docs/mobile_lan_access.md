# Mobile / LAN Access

> ⚠️ **WARNING: LAN mode exposes the dashboard to all devices on your local network.**
> Only use this on a **trusted private network** (e.g., your home WiFi).
> Do NOT use on a public network, shared office WiFi, or hotspot.

## How to enable LAN access

Run the server bound to all interfaces instead of loopback only:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Then on your phone or tablet, open:

```
http://<your-machine-ip>:8000
```

Find your machine's IP address:

```bash
ip addr show | grep 'inet '
# or
hostname -I
```

Example: if your machine IP is `192.168.1.42`, open `http://192.168.1.42:8000`.

## Risks

- Any device on the same LAN can access the dashboard.
- The dashboard shows file trees, file contents, and project metadata.
- Protected files (`.env`, `*.key`, etc.) are still hidden.
- But non-protected text files can be read by anyone on the network.

## Mitigation

If you need LAN access regularly:

- Use it only on a trusted home network.
- Add a firewall rule to restrict access to specific IPs.
- In the future, authentication support may be added (see `docs/future_scope.md`).

## Default behaviour

By default, the server listens on `127.0.0.1` (loopback only), which means:

- Only your local browser can access it.
- No other device can reach it, even on the same LAN.

This is the recommended default for the MVP.
