#!/usr/bin/env python3
"""QNX Forge: build -> boot -> deploy -> test -> report for QNX projects.

Usage:
  qnxforge.py --project DIR --name NAME [--sdp ~/qnx800]
              [--vm-dir DIR] [--keep-guest]
  qnxforge.py --project DIR --html-only

The project must provide guest-test.sh (run inside the guest) that
prints FORGE-RESULT: PASS|FAIL <name> lines. Exit code is 0 only if
the build succeeds, at least one result line exists, and all pass.
A JSON + Markdown + HTML report is written to <project>/forge-report/.
With --html-only, report.html is regenerated from the existing
forge-report/report.json (no build, no guest) and the command exits.
"""
import argparse, hashlib, json, os, re, socket, subprocess, sys, tempfile, time
from html import escape as _esc

SERIAL_SOCK = "/tmp/qnx-serial.sock"

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

class Console:
    def __init__(self):
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.s.connect(SERIAL_SOCK)
        self.s.settimeout(2.0)
        self.buf = b""
    def read_until(self, needle, timeout):
        end = time.time() + timeout
        while needle.encode() not in self.buf:
            if time.time() > end:
                raise TimeoutError(f"waiting for {needle!r}; got tail: {self.buf[-300:]!r}")
            try:
                data = self.s.recv(4096)
                if data:
                    self.buf += data
            except socket.timeout:
                pass
        idx = self.buf.index(needle.encode()) + len(needle)
        out, self.buf = self.buf[:idx], self.buf[idx:]
        return out.decode(errors="replace")
    def cmd(self, command, tag, timeout=120):
        self.buf = b""
        # The marker is split ("FORGE-END-""TAG") so the shell's echo of
        # the input line does not contain the contiguous marker string;
        # only the real output does. Matching the echo would end the
        # capture before the command even runs.
        line = f'echo "FORGE-BEGIN-""{tag}"; {command}; echo "FORGE-END-""{tag}" rc=$?\n' 
        self.s.sendall(line.encode())
        text = self.read_until(f"FORGE-END-{tag}", timeout)
        # wait for the rc= part and the prompt to settle
        try:
            text += self.read_until("\n", 5)
        except TimeoutError:
            pass
        return text

def stage_build(project, sdp):
    t0 = time.time()
    cmd = f". {sdp}/qnxsdp-env.sh >/dev/null 2>&1 && make -C {project} 2>&1"
    r = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=600)
    artifacts = []
    bdir = os.path.join(project, "build")
    if os.path.isdir(bdir):
        for name in sorted(os.listdir(bdir)):
            p = os.path.join(bdir, name)
            if os.path.isfile(p):
                artifacts.append({"file": f"build/{name}", "size": os.path.getsize(p),
                                  "sha256": sha256(p)})
    return {"ok": r.returncode == 0, "rc": r.returncode,
            "seconds": round(time.time() - t0, 2),
            "log_tail": r.stdout.strip().splitlines()[-5:], "artifacts": artifacts}

def guest_running():
    if not os.path.exists(SERIAL_SOCK):
        return False
    try:
        c = Console()
        c.s.sendall(b"\n")
        c.read_until("#", 10)
        c.s.close()
        return True
    except Exception:
        return False

def probe_fetch_ready(port, timeout=90):
    """Functional readiness probe: the guest must fetch a probe file
    from a host HTTP server over the exact path deploy uses
    (guest curl -> http://10.0.2.2:<port>/...). Returns the seconds
    until the first successful fetch, or None on timeout.

    A shell prompt is NOT deploy readiness: on this guest image the
    prompt precedes a working fetch by roughly 30 s (measured
    2026-12-13, AB-COMPARISON.md), and a prompt-only boot probe let
    a cold-start run race its own deploy and fail. The probe server
    is temporary and is shut down before returning, so the caller's
    own server can bind the same port afterwards."""
    t0 = time.time()
    with tempfile.TemporaryDirectory() as td:
        with open(os.path.join(td, "forge-probe.txt"), "w") as f:
            f.write("FORGE-PROBE-OK\n")
        server = subprocess.Popen(
            [sys.executable, "-m", "http.server", str(port),
             "--bind", "0.0.0.0"],
            cwd=td, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            time.sleep(0.5)
            if server.poll() is not None:
                return None
            con = Console()
            try:
                con.s.sendall(b"\n")
                con.read_until("#", 15)
                while time.time() - t0 < timeout:
                    try:
                        out = con.cmd(
                            f"curl -s --max-time 5 "
                            f"http://10.0.2.2:{port}/forge-probe.txt",
                            "PROBE", timeout=20)
                        if "FORGE-PROBE-OK" in out:
                            return round(time.time() - t0, 2)
                    except Exception:
                        pass
                    time.sleep(3)
                return None
            finally:
                con.s.close()
        finally:
            server.terminate()

def stage_boot(vm_dir, port=8901):
    t0 = time.time()
    reused = guest_running()
    if not reused:
        qemu = ("qemu-system-x86_64 -m 1G -smp 2 -cpu max -kernel output/ifs.bin "
                "-drive file=output/disk-qemu.vmdk,if=ide,id=drv0 "
                "-netdev user,id=net0,hostfwd=tcp::2222-:22 "
                "-device virtio-net-pci,netdev=net0 "
                "-object rng-random,filename=/dev/urandom,id=rng0 "
                "-device virtio-rng-pci,rng=rng0 -display none "
                f"-serial unix:{SERIAL_SOCK},server,nowait -monitor none -daemonize")
        r = subprocess.run(qemu, shell=True, cwd=vm_dir, capture_output=True, text=True)
        if r.returncode != 0:
            return {"ok": False, "error": r.stderr.strip()[-300:]}
        prompt = False
        for _ in range(30):
            if guest_running():
                prompt = True
                break
            time.sleep(3)
        if not prompt:
            return {"ok": False, "error": "guest did not reach a shell prompt in 90 s"}
    # Prompt is not readiness (see probe_fetch_ready): a guest that
    # was booted moments ago -- by this run, or by a previous one
    # whose boot this run is reusing -- can answer the console long
    # before it can fetch. Probe the deploy path itself, in both
    # the fresh-boot and the reused cases.
    probe = probe_fetch_ready(port, timeout=90)
    if probe is None:
        return {"ok": False, "reused": reused,
                "error": "guest shell responded but an HTTP fetch from "
                         "the host did not succeed within 90 s; a shell "
                         "prompt is not deploy readiness"}
    return {"ok": True, "reused": reused,
            "seconds": round(time.time() - t0, 2), "probe_seconds": probe}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--name", default=None)
    ap.add_argument("--sdp", default=os.path.expanduser("~/qnx800"))
    ap.add_argument("--vm-dir", default=os.path.expanduser(
        "~/qnx-vm"))
    ap.add_argument("--port", type=int, default=8901)
    ap.add_argument("--html-only", action="store_true",
                    help="regenerate forge-report/report.html from the "
                         "existing report.json and exit (no build, no guest)")
    a = ap.parse_args()
    project = os.path.abspath(a.project)
    if a.html_only:
        return html_only(project)
    if not a.name:
        ap.error("--name is required unless --html-only is given")
    report = {"project": a.name, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "stages": {}}

    b = stage_build(project, a.sdp)
    report["stages"]["build"] = b
    if not b["ok"]:
        return finish(report, project, False, "build failed")

    bt = stage_boot(a.vm_dir, a.port)
    report["stages"]["boot"] = bt
    if not bt["ok"]:
        return finish(report, project, False, "boot failed")

    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(a.port), "--bind", "0.0.0.0"],
        cwd=project, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1)
        con = Console()
        con.s.sendall(b"\n")
        con.read_until("#", 15)
        files = [x["file"] for x in b["artifacts"]] + ["guest-test.sh"]
        # Deploy in chunks. The guest shell's line editor garbles
        # very long input lines (first seen with this 14-artifact
        # project: the ~1,100-char one-line deploy came back with
        # BEL/backspace noise and a truncated filename, and chmod
        # failed on "test_pair_in"). Keep each command short.
        dep_ok = True
        con.cmd(f"mkdir -p /data/{a.name}", "DEPMK", timeout=60)
        for i in range(0, len(files), 6):
            chunk = files[i:i + 6]
            dep = con.cmd(
                f"cd /data/{a.name} && "
                + " && ".join(f"curl -s -O http://10.0.2.2:{a.port}/{f}" for f in chunk),
                f"DEP{i // 6}", timeout=120)
            dep_ok = dep_ok and ("rc=0" in dep)
        dep = con.cmd(
            f"cd /data/{a.name} && chmod +x guest-test.sh " + " ".join(
                os.path.basename(x["file"]) for x in b["artifacts"]),
            "DEPCH", timeout=60)
        report["stages"]["deploy"] = {"ok": dep_ok and "rc=0" in dep, "files": files}
        t0 = time.time()
        out = con.cmd(f"cd /data/{a.name} && sh guest-test.sh", "TEST", timeout=300)
        results = re.findall(r"FORGE-RESULT: (PASS|FAIL) (\S+)", out)
        report["stages"]["test"] = {
            "ok": bool(results) and all(r == "PASS" for r, _ in results),
            "seconds": round(time.time() - t0, 2),
            "results": [{"name": n, "result": r} for r, n in results],
            "transcript_tail": out.strip().splitlines()[-15:]}
        con.s.close()
    finally:
        server.terminate()
    ok = report["stages"]["deploy"]["ok"] and report["stages"]["test"]["ok"]
    return finish(report, project, ok, "all stages passed" if ok else "see stages")

HTML_CSS = """
body { font-family: -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  margin: 2em auto; max-width: 960px; padding: 0 1em; color: #1a1a1a; }
h1 { font-size: 1.5em; margin-bottom: 0.2em; }
h2 { font-size: 1.15em; margin-top: 1.6em; border-bottom: 2px solid #ddd; padding-bottom: 0.2em; }
table { border-collapse: collapse; width: 100%; margin: 0.6em 0; }
th, td { border: 1px solid #ccc; padding: 0.35em 0.6em; text-align: left; vertical-align: top; }
th { background: #f0f0f0; }
code, .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.88em; word-break: break-all; }
pre { background: #f6f6f6; border: 1px solid #ddd; padding: 0.7em; overflow-x: auto; font-size: 0.85em; }
.badge { display: inline-block; padding: 0.15em 0.7em; border-radius: 0.8em; color: #fff; font-weight: bold; }
.pass { background: #1a7f37; } .fail { background: #cf222e; }
.chip { display: inline-block; min-width: 3.2em; text-align: center; padding: 0.05em 0.4em; border-radius: 0.3em; color: #fff; font-weight: bold; font-size: 0.85em; }
.meta { color: #555; }
"""

def _fmt_size(n):
    try:
        n = float(n)
    except (TypeError, ValueError):
        return _esc(str(n))
    for unit in ("B", "KiB", "MiB", "GiB"):
        if n < 1024 or unit == "GiB":
            return f"{int(n)} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024.0
    return f"{n} B"

def render_html(report):
    """Render a report dict (same shape as report.json) as one
    self-contained HTML page: no external resources, all dynamic
    content escaped."""
    proj = _esc(str(report.get("project", "?")))
    verdict = str(report.get("verdict", "?"))
    vcls = "pass" if verdict == "PASS" else "fail"
    stages = report.get("stages", {}) or {}
    build = stages.get("build", {}) or {}
    test = stages.get("test", {}) or {}
    deploy = stages.get("deploy", {}) or {}
    results = test.get("results", []) or []
    npass = sum(1 for r in results if r.get("result") == "PASS")
    p = []
    p.append("<!DOCTYPE html>")
    p.append('<html lang="en"><head><meta charset="utf-8">')
    p.append(f"<title>QNX Forge report - {proj}</title>")
    p.append(f"<style>{HTML_CSS}</style></head><body>")
    p.append(f"<h1>QNX Forge report - {proj}</h1>")
    p.append(f'<p><span class="badge {vcls}">{_esc(verdict)}</span> '
             f'{_esc(str(report.get("note", "")))}</p>')
    p.append(f'<p class="meta">Started: {_esc(str(report.get("started", "?")))}</p>')

    p.append("<h2>Stages</h2><table><tr><th>Stage</th><th>Status</th>"
             "<th>Seconds</th><th>Details</th></tr>")
    for name, data in stages.items():
        data = data or {}
        ok = bool(data.get("ok"))
        det = []
        if "rc" in data:
            det.append(f"rc={data['rc']}")
        if "reused" in data:
            det.append("guest reused" if data["reused"] else "guest booted")
        if "probe_seconds" in data:
            det.append(f"fetch-ready probe {data['probe_seconds']} s")
        if "files" in data:
            det.append(f"{len(data['files'])} files deployed")
        if "error" in data:
            det.append(str(data["error"]))
        p.append(f"<tr><td>{_esc(str(name))}</td>"
                 f'<td><span class="chip {"pass" if ok else "fail"}">'
                 f'{"OK" if ok else "FAILED"}</span></td>'
                 f"<td>{_esc(str(data.get('seconds', '-')))}</td>"
                 f"<td>{_esc(', '.join(det))}</td></tr>")
    p.append("</table>")

    p.append(f"<h2>Guest test results ({npass}/{len(results)} PASS)</h2>")
    if results:
        p.append("<table><tr><th>Result</th><th>Test</th></tr>")
        for r in results:
            res = str(r.get("result", "?"))
            cls = "pass" if res == "PASS" else "fail"
            p.append(f'<tr><td><span class="chip {cls}">{_esc(res)}</span></td>'
                     f"<td>{_esc(str(r.get('name', '?')))}</td></tr>")
        p.append("</table>")
    else:
        p.append("<p>No FORGE-RESULT lines were recorded.</p>")

    arts = build.get("artifacts", []) or []
    p.append(f"<h2>Artifacts ({len(arts)})</h2>")
    if arts:
        p.append("<table><tr><th>File</th><th>Size</th><th>SHA-256</th></tr>")
        for art in arts:
            p.append(f"<tr><td>{_esc(str(art.get('file', '?')))}</td>"
                     f"<td>{_fmt_size(art.get('size', 0))} "
                     f"({_esc(str(art.get('size', '?')))} B)</td>"
                     f'<td class="mono">{_esc(str(art.get("sha256", "?")))}</td></tr>')
        p.append("</table>")
    else:
        p.append("<p>No build artifacts were recorded.</p>")

    if deploy.get("files"):
        p.append("<h2>Deployed files</h2><ul>")
        for f in deploy["files"]:
            p.append(f"<li>{_esc(str(f))}</li>")
        p.append("</ul>")

    if build.get("log_tail"):
        p.append("<h2>Build log (tail)</h2><pre>"
                 + _esc("\n".join(str(x) for x in build["log_tail"])) + "</pre>")
    if test.get("transcript_tail"):
        p.append("<h2>Guest test transcript (tail)</h2><pre>"
                 + _esc("\n".join(str(x) for x in test["transcript_tail"])) + "</pre>")

    p.append('<p class="meta">Generated by QNX Forge (qnxforge.py). '
             "Hashes and sizes are those recorded in report.json for the "
             "artifacts that were deployed to the guest.</p>")
    p.append("</body></html>")
    return "\n".join(p) + "\n"

def html_only(project):
    rdir = os.path.join(project, "forge-report")
    src = os.path.join(rdir, "report.json")
    if not os.path.isfile(src):
        print(f"html-only: no report.json at {src}", file=sys.stderr)
        return 2
    try:
        with open(src) as f:
            report = json.load(f)
    except (OSError, ValueError) as e:
        print(f"html-only: cannot read {src}: {e}", file=sys.stderr)
        return 2
    out = os.path.join(rdir, "report.html")
    with open(out, "w") as f:
        f.write(render_html(report))
    print(f"FORGE HTML: {report.get('project', '?')} -> {out}")
    return 0

def finish(report, project, ok, note):
    report["verdict"] = "PASS" if ok else "FAIL"
    report["note"] = note
    rdir = os.path.join(project, "forge-report")
    os.makedirs(rdir, exist_ok=True)
    with open(os.path.join(rdir, "report.json"), "w") as f:
        json.dump(report, f, indent=2)
    lines = [f"# QNX Forge report - {report['project']}",
             f"Verdict: **{report['verdict']}** ({note})",
             f"Started: {report['started']}", ""]
    for stage, data in report["stages"].items():
        lines.append(f"## {stage}: {'OK' if data.get('ok') else 'FAILED'}")
        if stage == "build":
            for art in data.get("artifacts", []):
                lines.append(f"- {art['file']} ({art['size']} B) sha256 `{art['sha256'][:16]}...`")
        if stage == "test":
            for r in data.get("results", []):
                lines.append(f"- {r['result']}: {r['name']}")
        lines.append("")
    with open(os.path.join(rdir, "REPORT.md"), "w") as f:
        f.write("\n".join(lines))
    with open(os.path.join(rdir, "report.html"), "w") as f:
        f.write(render_html(report))
    print(f"FORGE {report['verdict']}: {report['project']} ({note})")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
