#!/usr/bin/env python3
"""Start server(s), wait for their ports, run a command, then stop the servers.

  python serve.py --server "npm run dev" --port 5173 -- python check.py
  python serve.py --server "cd api && python app.py" --port 3000 \
                  --server "cd web && npm run dev" --port 5173 -- python check.py
"""
import argparse, os, signal, socket, subprocess, sys, tempfile, time


def wait_port(port, proc, timeout):
    end = time.time() + timeout
    while time.time() < end:
        if proc.poll() is not None:
            return f"exited with code {proc.returncode}"
        for host in ("127.0.0.1", "::1"):
            try:
                socket.create_connection((host, port), timeout=1).close()
                return None
            except OSError:
                pass
        time.sleep(0.3)
    return f"port {port} not open after {timeout}s"


def stop(proc):
    if proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()
    except ProcessLookupError:
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--server", action="append", required=True, help="shell command (repeatable)")
    ap.add_argument("--port", action="append", type=int, required=True, help="port per --server, same order")
    ap.add_argument("--timeout", type=int, default=60, help="seconds to wait per server (default 60)")
    ap.add_argument("command", nargs=argparse.REMAINDER, help="-- command to run once servers are up")
    a = ap.parse_args()
    cmd = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not cmd or len(a.server) != len(a.port):
        ap.error("need one --port per --server and a command after --")

    procs = []
    try:
        for server, port in zip(a.server, a.port):
            log = tempfile.TemporaryFile()
            # Own process group so "cd x && npm run dev" and its children all stop together.
            proc = subprocess.Popen(server, shell=True, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            procs.append(proc)
            print(f"[serve] starting: {server} (port {port})", flush=True)
            err = wait_port(port, proc, a.timeout)
            if err:
                log.seek(0)
                print(f"[serve] {server!r} failed: {err}\n--- server output ---\n"
                      + log.read().decode(errors="replace")[-4000:], file=sys.stderr)
                return 1
        print(f"[serve] ready; running: {' '.join(cmd)}", flush=True)
        return subprocess.run(cmd).returncode
    finally:
        for proc in reversed(procs):
            stop(proc)
        print(f"[serve] stopped {len(procs)} server(s)", flush=True)


if __name__ == "__main__":
    sys.exit(main())
