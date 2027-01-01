import asyncio
import socket
import ssl
from unittest.mock import AsyncMock

import pytest
from conftest import PHONE, FakeHA
from test_monitor import NOW, active, pop

from custom_components.serverpulse import probe
from custom_components.serverpulse.runtime import Runtime
from scripts.tls_fixture import local_tls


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


async def test_https(tmp_path, monkeypatch, m, caplog):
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
        t = active(m)
        rt = Runtime(m, FakeHA())
        rt.ha.receivers = [PHONE]
        for i, result in enumerate((ok, redirect, redirect, ok)):
            m.record(t, result, NOW + i * 60)
            await rt.dispatch()
        assert any("Störung" in title for _, title, _ in rt.ha.sent)
        assert "SECRET" not in str(
            (rt.ha.sent, m.history(t["id"]), rt.state(), caplog.text)
        )


async def test_expired_certificate(tmp_path, monkeypatch):
    server, client = local_tls(tmp_path, days=-1)
    hostname = "fixture.example.org"
    accepted = []

    async def serve(reader, writer):
        accepted.append(True)
        writer.close()

    def loopback(ip):
        assert ip == "127.0.0.1"

    async with await asyncio.start_server(serve, "127.0.0.1", 0, ssl=server) as srv:
        port = srv.sockets[0].getsockname()[1]
        # The test certificate is trusted and matches the name. Check why TLS fails.
        with pytest.raises(ssl.SSLCertVerificationError) as exc:
            await asyncio.open_connection(
                "127.0.0.1", port, ssl=client, server_hostname=hostname
            )
        assert exc.value.verify_code == 10  # X509_V_ERR_CERT_HAS_EXPIRED
        monkeypatch.setattr(probe, "public", loopback)
        monkeypatch.setattr(probe, "tls_context", lambda: client)
        monkeypatch.setattr(
            asyncio.get_running_loop(),
            "getaddrinfo",
            AsyncMock(
                return_value=[
                    (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))
                ]
            ),
        )
        result = await probe.probe(
            {
                "kind": "web",
                "url": f"https://{hostname}:{port}/",
                "timeout": 2,
                "marker": "",
                "code": 200,
            }
        )
        assert result["error"] == "TLS-Fehler"
        assert result["code"] is None and result["days"] is None
        assert not accepted


async def test_certificate_rotation(tmp_path, monkeypatch, m):
    async def serve(reader, writer):
        await reader.readuntil(b"\r\n\r\n")
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nOK")
        await writer.drain()
        writer.close()

    def loopback(ip):
        assert ip == "127.0.0.1"

    monkeypatch.setattr(probe, "public", loopback)
    t = active(m, 1)
    for i, days in enumerate((13, 2, 90)):
        server, client = local_tls(tmp_path, days + 1)
        monkeypatch.setattr(probe, "tls_context", lambda client=client: client)
        async with await asyncio.start_server(serve, "127.0.0.1", 0, ssl=server) as srv:
            port = srv.sockets[0].getsockname()[1]
            monkeypatch.setattr(
                asyncio.get_running_loop(),
                "getaddrinfo",
                AsyncMock(
                    return_value=[
                        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))
                    ]
                ),
            )
            for repeat in range(2):
                result = await probe.probe(
                    dict(t, url=f"https://fixture.example.org:{port}/")
                )
                assert not result["error"] and result["days"] == days
                m.record(t, result, NOW + (2 * i + repeat) * 60)
                messages = pop(m)
                assert len(messages) == 1 - repeat
                if not repeat:
                    assert ("erneuert" in messages[0]["title"]) == (days == 90)
    assert not t["warning"]
