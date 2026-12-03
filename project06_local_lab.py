"""Project 6: inspect two local TCP ports and retain a small
investigation report.
"""

from __future__ import annotations

import argparse
import errno
import ipaddress
from pathlib import Path
import re
import socket

import pandas as pd

from lab_common import new_output, write_json


def scan_ports(host, ports, timeout=3.0):
    address = ipaddress.ip_address(host)
    if address.version != 4 or not address.is_loopback:
        raise ValueError(
            "This beginner lab accepts IPv4 loopback"
            " addresses only."
        )
    ports = list(ports)
    if not ports or any(
        isinstance(p, bool)
        or not isinstance(p, int)
        or not 1 <= p <= 65535
        for p in ports
    ):
        raise ValueError(
            "Supply explicit integer ports from 1 to 65535."
        )
    if timeout <= 0:
        raise ValueError("Timeout must be positive.")
    rows = []
    for port in ports:
        try:
            with socket.socket(
                socket.AF_INET, socket.SOCK_STREAM
            ) as client:
                client.settimeout(timeout)
                code = client.connect_ex(
                    (str(address), port)
                )
            if code == 0:
                status = "connected"
            elif code in [
                errno.ECONNREFUSED,
                getattr(errno, "WSAECONNREFUSED", 10061),
                10061,
            ]:
                status = "refused"
            else:
                status = "unresolved"
            rows.append({
                "host": str(address),
                "port": port,
                "status": status,
                "result_code": code,
            })
        except OSError as error:
            rows.append({
                "host": str(address),
                "port": port,
                "status": "unresolved",
                "result_code": error.errno,
            })
    return pd.DataFrame(rows)


def find_keywords(text):
    pattern = re.compile(
        r"\b(password|failed|root|error)\b", re.IGNORECASE
    )
    return [
        {"line": number, "text": line}
        for number, line in enumerate(text.splitlines(), 1)
        if pattern.search(line)
    ]


def run(output):
    output = new_output(output)
    # Both sockets bind only to this computer. No external
    # host is contacted.
    with (
        socket.socket() as listening,
        socket.socket() as quiet,
    ):
        listening.bind(("127.0.0.1", 0))
        quiet.bind(("127.0.0.1", 0))
        listening.listen(2)
        open_port = listening.getsockname()[1]
        quiet_port = quiet.getsockname()[1]
        before = scan_ports(
            "127.0.0.1", [open_port, quiet_port]
        )
        before.to_csv(output / "before.csv", index=False)
        # Release the accepted connection before changing
        # the lab's service state.
        if before.iloc[0].status == "connected":
            listening.settimeout(1)
            accepted, _ = listening.accept()
            accepted.close()
        listening.close()
        quiet.listen(2)
        after = scan_ports(
            "127.0.0.1", [open_port, quiet_port]
        )
        after.to_csv(output / "after.csv", index=False)
        if after.iloc[1].status == "connected":
            quiet.settimeout(1)
            accepted, _ = quiet.accept()
            accepted.close()
    transcript = (
        "INFO exercise started\n"
        "WARN password field was omitted\n"
        "INFO root directory is a folder label "
        "in this fixture\n"
        "ERROR connection failed in the authored example\n"
        "INFO exercise ended\n"
    )
    (output / "sample_transcript.txt").write_text(
        transcript, encoding="utf-8"
    )
    matches = find_keywords(transcript)
    write_json(output / "keyword_matches.json", matches)
    write_json(
        output / "summary.json",
        {
            "host": "127.0.0.1",
            "ports_observed": 2,
            "before": before.status.tolist(),
            "after": after.status.tolist(),
            "keyword_lines": len(matches),
        },
    )
    report = (
        "# Local TCP investigation\n\n"
        "## Scope\n"
        "Two automatically selected TCP ports "
        "on 127.0.0.1 only.\n\n"
        "## Observations\n"
        "See before.csv and after.csv for raw "
        "connection outcomes.\n"
        f"Port {open_port}: {before.iloc[0].status} "
        f"then {after.iloc[0].status}.\n"
        f"Port {quiet_port}: {before.iloc[1].status} "
        f"then {after.iloc[1].status}.\n\n"
        "## Change and retest\n"
        "The demonstration closed the first listener "
        "and started the second. Socket contexts close "
        "both by the end of this run.\n\n"
        "## Interpretation\n"
        "A successful connection shows a listening TCP "
        "endpoint at that moment. It does not establish "
        "a vulnerability. A refusal differs from an "
        "unresolved or timed-out connection. Keyword hits "
        "require context; the authored transcript is not "
        "evidence of compromise.\n"
    )
    (output / "investigation.md").write_text(
        report, encoding="utf-8"
    )
    print(before.to_string(index=False))
    print(after.to_string(index=False))
    return before, after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", default="runs/project06"
    )
    args = parser.parse_args()
    try:
        run(args.output)
    except (ValueError, OSError) as error:
        parser.exit(2, f"Project 6: {error}\n")


if __name__ == "__main__":
    main()
