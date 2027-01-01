"""Time real ServerPulse workers against isolated loopback HTTPS targets."""

import argparse
import asyncio
import json
import math
import socket
import statistics
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import psutil

from custom_components.serverpulse import probe, runtime
from custom_components.serverpulse.model import Monitor
from custom_components.serverpulse.worker import Worker
from scripts.tls_fixture import local_tls


async def run(rounds):
    async def serve(reader, writer):
        try:
            request = await reader.readuntil(b"\r\n\r\n")
            if request.startswith(b"GET /0 "):
                await asyncio.sleep(5)
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nOK")
            await writer.drain()
        finally:
            writer.close()

    async def forbid_push(*args):
        raise AssertionError("Unexpected notification")

    def loopback_only(ip):
        if ip != "127.0.0.1":
            raise ValueError("Non-local address")

    async def local_dns(loop, hostname, port, **kwargs):
        if hostname != "fixture.example.org" or port != server_port:
            raise socket.gaierror()
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))]

    starts = []
    elapsed = []
    busy = set()
    errors = []
    counts = {}

    async def timed(t):
        key = t["id"]
        if key in busy:
            errors.append("overlap")
        busy.add(key)
        planned = first + counts.get(key, 0) * 60
        counts[key] = counts.get(key, 0) + 1
        starts.append(time.time() - planned)
        try:
            result = await probe.probe(t)
            if result["error"]:
                errors.append(result["error"])
            elapsed.append(result["ms"])
            return result
        finally:
            busy.remove(key)

    process = psutil.Process()
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        tls, client = local_tls(root)
        async with await asyncio.start_server(serve, "127.0.0.1", 0, ssl=tls) as srv:
            server_port = srv.sockets[0].getsockname()[1]
            db = root / "checks.sqlite"
            m = Monitor(db)
            for key in list(m.targets):
                m.delete(key)
            first = math.ceil(time.time()) + 1
            for i in range(20):
                key = m.save(
                    {
                        "kind": "web",
                        "name": f"Test {i}",
                        "marker": "OK",
                        "group": "",
                        "url": f"https://fixture.example.org:{server_port}/{i}",
                        "interval": 60,
                        "timeout": 10,
                        "code": 200,
                        "receiver": [],
                        "enabled": True,
                    }
                )
                m.targets[key]["next"] = first
            m.commit()
            m.db.close()
            worker = Worker(db, root, [], "UTC", [], forbid_push, lambda *_: None)
            with (
                patch.object(probe, "public", loopback_only),
                patch.object(probe, "tls_context", lambda: client),
                patch.object(asyncio.BaseEventLoop, "getaddrinfo", local_dns),
                patch.object(runtime, "probe", timed),
            ):
                clock = time.perf_counter()
                cpu = time.process_time()
                peak = process.memory_info().rss
                await worker.start()
                try:
                    reported = 0
                    async with asyncio.timeout(rounds * 60 + 15):
                        while len(elapsed) < rounds * 20:
                            await asyncio.sleep(0.25)
                            peak = max(peak, process.memory_info().rss)
                            if len(elapsed) >= reported + 20:
                                reported = len(elapsed)
                                print(
                                    time.strftime("%Y-%m-%d %H:%M:%S"),
                                    f"completed={reported}/{20 * rounds}",
                                    f"worst_delay_s={max(starts):.3f}",
                                    f"peak_rss_mib={peak / 2**20:.2f}",
                                    f"errors={len(errors)}",
                                    file=sys.stderr,
                                    flush=True,
                                )
                finally:
                    await worker.stop()
            duration = time.perf_counter() - clock
            cpu_seconds = time.process_time() - cpu
            monitor = Monitor(db)
            stored = monitor.db.execute("SELECT COUNT(*) FROM samples").fetchone()[0]
            monitor.db.close()
    on_time = sum(-0.1 <= d <= 10 for d in starts) / (20 * rounds)
    print(
        json.dumps(
            {
                "targets": len(counts),
                "samples": stored,
                "seconds": round(duration, 2),
                "cpu_seconds": round(cpu_seconds, 3),
                "cpu_one_core_pct": round(100 * cpu_seconds / duration, 2),
                "peak_rss_mib": round(peak / 2**20, 2),
                "on_time_pct": 100 * on_time,
                "max_delay_s": round(max(starts), 3),
                "median_ms": statistics.median(elapsed),
                "slow_checks": sum(ms >= 4900 for ms in elapsed),
                "errors": len(errors),
            }
        )
    )
    assert len(counts) == 20 and set(counts.values()) == {rounds}
    assert not errors and stored == 20 * rounds and on_time >= 0.99
    assert sum(ms >= 4900 for ms in elapsed) == rounds


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", default=6, type=int)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("Expected a positive number of rounds")
    asyncio.run(run(args.rounds))
