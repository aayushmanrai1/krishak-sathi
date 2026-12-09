"""Find out WHY the database connection fails. Prints no password.

Run:  .venv/bin/python -m app.scripts.check_db
It shows your current public IP (compare it with Atlas > Network Access) and tests, host by host:
  1. name lookup   2. network connection to port 27017   3. secure (TLS) handshake
"""
import socket
import ssl
import urllib.request

import certifi

from app.config import get_settings


def hosts_from_uri(uri: str) -> list[tuple[str, int]]:
    after = uri.split("@", 1)[1] if "@" in uri else uri.split("://", 1)[-1]
    part = after.split("/", 1)[0].split("?", 1)[0]
    out = []
    for item in part.split(","):
        host, _, port = item.partition(":")
        out.append((host.strip(), int(port or 27017)))
    return out


def main() -> None:
    ctx = ssl.create_default_context(cafile=certifi.where())
    try:
        ip = urllib.request.urlopen("https://api.ipify.org", timeout=8, context=ctx).read().decode()
        print(f"Your current public IP address: {ip}   (it must be allowed in Atlas > Network Access)")
    except Exception as error:
        print("Could not look up your public IP:", type(error).__name__)

    results = []
    for host, port in hosts_from_uri(get_settings().mongodb_uri):
        line = f"{host}: "
        try:
            socket.getaddrinfo(host, port)
        except Exception as error:
            print(line + f"1 name lookup FAILED ({type(error).__name__})")
            results.append("dns")
            continue
        try:
            sock = socket.create_connection((host, port), timeout=8)
        except Exception as error:
            print(line + f"1 lookup ok, 2 network connection FAILED ({type(error).__name__}): port {port} is blocked or unreachable")
            results.append("tcp")
            continue
        try:
            with ctx.wrap_socket(sock, server_hostname=host):
                print(line + "1 ok, 2 ok, 3 secure handshake OK")
                results.append("ok")
        except Exception as error:
            print(line + f"1 ok, 2 ok, 3 secure handshake FAILED ({type(error).__name__}: {str(error)[:70]})")
            results.append("tls")
            sock.close()

    print()
    if results and all(r == "ok" for r in results):
        print("VERDICT: Atlas accepts your connection. If the app still fails, the password in .env is the next thing to check.")
    elif "tcp" in results or "dns" in results:
        print("VERDICT: Your network cannot reach Atlas. Try a phone hotspot, turn off any VPN, or another network.")
    elif "tls" in results:
        print("VERDICT: Atlas is reachable but refuses the secure handshake. Almost always: your IP above is not Active in")
        print("Atlas > Network Access yet (wait 2 minutes), or the cluster is PAUSED (Database page > Resume).")


if __name__ == "__main__":
    main()
