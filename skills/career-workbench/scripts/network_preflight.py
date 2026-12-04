"""Inspect proxy settings and optionally start Claude Code with a trusted local HTTP proxy."""

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys


PROXY_VARIABLES = {"http_proxy", "https_proxy", "all_proxy", "no_proxy"}


def port_number(value):
    try:
        port = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("port must be an integer") from None
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("port must be between 1 and 65535")
    return port


def listener_state(host, port):
    try:
        with socket.create_connection((host, port), timeout=2):
            return "reachable"
    except ConnectionRefusedError:
        return "refused"
    except (socket.timeout, TimeoutError):
        return "timeout"
    except PermissionError:
        return "permission_denied"
    except OSError:
        return "unreachable"


def child_environment(host, port):
    address = f"[{host}]" if host == "::1" else host
    proxy = f"http://{address}:{port}"
    result = {
        key: value for key, value in os.environ.items()
        if key.lower() not in {"http_proxy", "https_proxy"}
    }
    result.update(HTTP_PROXY=proxy, HTTPS_PROXY=proxy)
    if os.name != "nt":
        result.update(http_proxy=proxy, https_proxy=proxy)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=port_number, help="known HTTP proxy listening port")
    parser.add_argument("--host", choices=["127.0.0.1", "::1"], help="proxy loopback address")
    parser.add_argument("--launch-claude", action="store_true", help="start Claude Code in this terminal")
    args = parser.parse_args()
    if args.port is None and (args.launch_claude or args.host):
        parser.error("--host and --launch-claude require --port")

    host = args.host or "127.0.0.1"
    variables = sorted(
        key for key in os.environ
        if key.lower() in PROXY_VARIABLES and os.environ.get(key)
    )
    report = {"set_proxy_variables": variables}
    if args.port is not None:
        report["loopback_listener"] = listener_state(host, args.port)
    print(json.dumps(report, indent=2), flush=True)
    if args.port is not None and report["loopback_listener"] != "reachable":
        return 1
    if args.launch_claude:
        executable = shutil.which("claude")
        if not executable:
            print("Claude Code CLI was not found on PATH.", file=sys.stderr)
            return 2
        try:
            return subprocess.run([executable], env=child_environment(host, args.port)).returncode
        except KeyboardInterrupt:
            return 130
        except OSError:
            print("Claude Code CLI could not be started.", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
