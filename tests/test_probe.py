import asyncio
import socket
import ssl
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from custom_components.serverpulse import probe


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost/",
        "https://[::1]/",
        "http://127.0.0.1/",
        "http://10.2.3.4/",
        "https://[::ffff:7f00:1]/",
        "https://[64:ff9b::a00:1]/",
        "http://169.254.169.254/",
        "http://192.0.2.1/",
        "http://224.0.0.1/",
        "http://foo.local/",
        "http://127.1/",
        "http://user:pass@example.com/",
        "https://example.com/?secret=TEST",
        "file:///tmp/x",
        "http://example.org:90000/",
        "https://example.org\\@test.net/",
        "https://example.net/%20",
    ],
)
def test_guard(url):
    with pytest.raises(ValueError):
        probe.parse(url)


async def test_dns(monkeypatch):
    cfg = {
        "kind": "web",
        "url": "https://example.org",
        "timeout": 1,
        "marker": "",
        "code": 200,
    }
    connect = AsyncMock()
    monkeypatch.setattr(asyncio, "open_connection", connect)
    dns = AsyncMock(
        return_value=[(0, 0, 0, "", (ip, 443)) for ip in ("1.1.1.1", "127.0.0.1")]
    )
    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", dns)
    assert "gesperrt" in (await probe.probe(cfg))["error"]
    assert not connect.called
    dns.side_effect = socket.gaierror()
    assert "DNS" in (await probe.probe(cfg))["error"]


def local_tls(tmp_path):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "fixture.example.org")])
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(1)
        .not_valid_before(now - timedelta(hours=1))
        .not_valid_after(now + timedelta(days=14))
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName("fixture.example.org")]), False
        )
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), True)
        .sign(key, hashes.SHA256())
    )
    pem = tmp_path / "lab.pem"
    pem.write_bytes(
        cert.public_bytes(serialization.Encoding.PEM)
        + key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.load_cert_chain(pem)
    return server, ssl.create_default_context(cafile=str(pem))


async def test_https(tmp_path, monkeypatch):
    server, client = local_tls(tmp_path)
    seen = []

    async def serve(reader, writer):
        head = await reader.readuntil(b"\r\n\r\n")
        seen.append(head.splitlines()[0])
        if b"/redirect " in head:
            writer.write(
                b"HTTP/1.1 302 Found\r\nLocation: http://127.0.0.1/?private=SECRET\r\n\r\n"
            )
        else:
            body = b"<title>Plesk</title>SECRET"
            writer.write(
                b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n" % len(body) + body
            )
        await writer.drain()
        writer.close()

    async with await asyncio.start_server(serve, "127.0.0.1", 0, ssl=server) as srv:
        port = srv.sockets[0].getsockname()[1]
        cfg = {
            "kind": "panel",
            "url": f"https://fixture.example.org:{port}/login",
            "timeout": 2,
            "marker": "Plesk",
            "code": 200,
        }

        # Allow only the temporary loopback fixture in this test.
        def loopback(ip):
            assert ip == "127.0.0.1"

        monkeypatch.setattr(probe, "public", loopback)
        monkeypatch.setattr(
            asyncio.get_running_loop(),
            "getaddrinfo",
            AsyncMock(
                return_value=[
                    (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))
                ]
            ),
        )
        assert (await probe.probe(cfg))["error"] == "TLS-Fehler"
        monkeypatch.setattr(probe, "tls_context", lambda: client)
        ok = await probe.probe(cfg)
        assert not ok["error"] and ok["days"] == 13 and ok["ip"] == "127.0.0.1"
        assert "SECRET" not in str(ok)
        wrong = await probe.probe(
            dict(cfg, url=f"https://wrong.example.org:{port}/login")
        )
        assert wrong["error"] == "TLS-Fehler"
        redirect = await probe.probe(
            dict(cfg, url=f"https://fixture.example.org:{port}/redirect")
        )
        assert "Weiterleitung" in redirect["error"] and "SECRET" not in str(redirect)
        assert len(seen) == 2
