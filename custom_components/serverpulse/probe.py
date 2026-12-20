"""HTTP/1.1 probes. No proxies, cookies, redirect following or credentials."""

import asyncio
import ipaddress
import json
import re
import socket
import ssl
import time
from functools import cache
from urllib.parse import urlsplit

import h11

from .const import VERSION


@cache
def tls_context():
    return ssl.create_default_context()


MAX_BYTES = 256 * 1024
BLOCKED = tuple(
    map(
        ipaddress.ip_network,
        ("64:ff9b::/96", "64:ff9b:1::/48", "2002::/16", "2001::/32", "::ffff:0:0/96"),
    )
)


def public(address):
    ip = ipaddress.ip_address(address)
    if (
        not ip.is_global
        or ip.is_multicast
        or ip.is_reserved
        or getattr(ip, "is_site_local", False)
    ):
        raise ValueError("Nur öffentliche Zieladressen sind zulässig.")
    if any(ip in net for net in BLOCKED):
        raise ValueError("Übersetzte Adressen sind gesperrt.")


def parse(url, secure=False):
    if (
        not isinstance(url, str)
        or not re.fullmatch(r"[!-~]{1,512}", url)
        or any(c in url for c in "?#@\\%")
    ):
        raise ValueError(
            "URL ohne Anmeldedaten, Parameter, Fragmente oder Sonderzeichen angeben."
        )
    try:
        u = urlsplit(url)
        port = u.port
        host = u.hostname
    except ValueError:
        raise ValueError("Ungültige Adresse oder Portnummer.") from None
    if (
        not host
        or port == 0
        or u.netloc.endswith(":")
        or u.scheme not in ("https", "http")
    ):
        raise ValueError("Vollständige HTTP- oder HTTPS-Adresse angeben.")
    if secure and u.scheme != "https":
        raise ValueError("Dieses Profil verlangt HTTPS.")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        labels = host.split(".")
        if (
            len(labels) < 2
            or len(host) > 253
            or not labels[-1].isalpha()
            or labels[-1]
            in (
                "internal",
                "local",
                "localhost",
                "lan",
                "home",
                "invalid",
                "onion",
                "test",
            )
            or not all(
                re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", l) for l in labels
            )
        ):
            raise ValueError("Öffentlichen DNS-Namen angeben.")
    else:
        public(host)
    return u


def evaluate(t, code, body):
    if 300 <= code < 400:
        return "Weiterleitung gesperrt – endgültige URL angeben"
    if code != t["code"]:
        return f"Unerwarteter HTTP-Status {code}"
    if t["kind"] == "nextcloud":
        try:
            data = json.loads(body.decode("utf-8"))
        except (ValueError, RecursionError):
            return "Ungültige Nextcloud-Antwort"
        fields = ("installed", "maintenance", "needsDbUpgrade")
        if not isinstance(data, dict) or not all(
            type(data.get(k)) is bool for k in fields
        ):
            return "Unvollständige Nextcloud-Statusdaten"
        if not data["installed"]:
            return "Nextcloud nicht installiert"
        if data["maintenance"]:
            return "Nextcloud im Wartungsmodus"
        if data["needsDbUpgrade"]:
            return "Datenbankupgrade erforderlich"
    if t["marker"] and t["marker"].encode() not in body:
        return "Textmerkmal fehlt"
    return ""


async def response(reader, writer, u, need_body, expected):
    conn = h11.Connection(h11.CLIENT, max_incomplete_event_size=32768)
    headers = [
        (b"Host", u.netloc.encode()),
        (b"Connection", b"close"),
        (b"User-Agent", f"ServerPulse/{VERSION}".encode("ascii")),
        (b"Accept-Encoding", b"identity"),
    ]
    writer.write(
        conn.send(
            h11.Request(method="GET", target=(u.path or "/").encode(), headers=headers)
        )
    )
    writer.write(conn.send(h11.EndOfMessage()))
    await writer.drain()
    body = bytearray()
    code = None
    while True:
        event = conn.next_event()
        if event is h11.NEED_DATA:
            conn.receive_data(await reader.read(16384))
        elif isinstance(event, h11.Response):
            code = event.status_code
            if not need_body or code != expected:
                return code, body
        elif isinstance(event, h11.Data):
            body.extend(event.data)
            if len(body) > MAX_BYTES:
                raise ValueError("Antwort zu groß")
        elif isinstance(event, h11.EndOfMessage):
            return code, body
        elif (
            not isinstance(event, h11.InformationalResponse) or event.status_code == 101
        ):
            raise ValueError("Ungültige HTTP-Antwort")


async def probe(t):
    start = time.monotonic()
    out = {"ip": None, "days": None, "code": None, "error": ""}
    writer = None
    try:
        async with asyncio.timeout(t["timeout"]):
            u = parse(t["url"], t["kind"] != "web")
            tls = u.scheme == "https"
            port = u.port or (443 if tls else 80)
            rows = await asyncio.get_running_loop().getaddrinfo(
                u.hostname, port, type=socket.SOCK_STREAM
            )
            if not rows:
                raise socket.gaierror()
            addresses = list(dict.fromkeys(r[4][0] for r in rows))
            for ip in addresses:
                public(ip)
            # Connect only to the validated numeric results, with the original SNI.
            for ip in addresses:
                try:
                    reader, writer = await asyncio.open_connection(
                        ip,
                        port,
                        ssl=tls_context() if tls else None,
                        server_hostname=u.hostname if tls else None,
                    )
                    break
                except ssl.SSLError:
                    raise
                except OSError:
                    if ip == addresses[-1]:
                        raise
            peer = writer.get_extra_info("peername")[0]
            if ipaddress.ip_address(peer) != ipaddress.ip_address(ip):
                raise ValueError("Abweichende Zieladresse")
            out["ip"] = peer
            if tls:
                cert = writer.get_extra_info("ssl_object").getpeercert()
                out["days"] = int(
                    (ssl.cert_time_to_seconds(cert["notAfter"]) - time.time()) // 86400
                )
            code, body = await response(
                reader,
                writer,
                u,
                t["kind"] == "nextcloud" or bool(t["marker"]),
                t["code"],
            )
            out["code"] = code
            out["error"] = evaluate(t, code, body)
    except TimeoutError:
        out["error"] = "Zeitüberschreitung"
    except socket.gaierror:
        out["error"] = "DNS-Fehler"
    except ssl.SSLError:
        out["error"] = "TLS-Fehler"
    except OSError:
        out["error"] = "Verbindungsfehler"
    except (ValueError, h11.ProtocolError, KeyError):
        out["error"] = "Ziel gesperrt oder ungültige HTTP-Antwort"
    finally:
        if writer:
            writer.close()
    out["ms"] = round((time.monotonic() - start) * 1000)
    return out
