#!/usr/bin/env python3
"""iOS simulators for one test session: create with a prefix, cap the count, delete everything after.

Usage:
  python sim_session.py plan --roles admin,user [--ram-gb 16] [--max 2]  # what to boot (dry run)
  python sim_session.py create <role> [--device "iPhone 17"] [--runtime "iOS 26.0"] [--no-boot]
  python sim_session.py list
  python sim_session.py cleanup [--artifacts .ceo/mobile-qa] [--session <id>]  # this session's devices and files

The first `create` picks a session id and writes it to a `.ceo-session.json` marker in the artifacts
folder (default `.ceo/mobile-qa/`; in a read-only repo pass a temp folder outside it), together with
what the folder already held. Every device is named `<prefix><session>-<role>` (e.g. `ceo-a1b2c3-admin`),
so cleanup deletes only this session's devices: the developer's simulators and another session's
`ceo-*` devices survive (`--session <id>` cleans a session whose marker was lost; the id is in the device
name). Cleanup also removes what the session added to the artifacts folder (without the marker nothing is
removed), except `patches/` and `keep/` (what the report needs). An artifacts folder that is `.`, `/`, the home, a git repo root or an ancestor of the cwd is refused. The cap
(`--max`, default 2) exists because each booted simulator costs roughly 3-4 GB of RAM; on a 16 GB
machine the plan is one simulator plus `phx_actor.mjs` for the second role, never two simulators
by default (`plan --max 2` asks for two explicitly; with 32 GB or more the plan default is two). Set CEO_XCRUN to point at a fake xcrun in tests.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import uuid

XCRUN = os.environ.get("CEO_XCRUN", "xcrun")
PREFIX = "ceo-"
KEEP_DIRS = {"patches", "keep"}  # patches/ (diffs) and keep/ (clips cited in the report) are never deleted
DEFAULT_ARTIFACTS = os.path.join(".ceo", "mobile-qa")
RAM_PER_SIM_GB = 4
MARKER = ".ceo-session.json"  # written by create: what the artifacts folder held before the session


class TooManySimulators(RuntimeError):
    pass


def simctl(*args: str, capture: bool = True) -> str:
    result = subprocess.run([XCRUN, "simctl", *args], capture_output=capture, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"xcrun simctl {' '.join(args)} failed: {(result.stderr or '').strip()}")
    return (result.stdout or "").strip()


def catalog() -> dict:
    return json.loads(simctl("list", "-j"))


def list_devices() -> list[dict]:
    devices = []
    for runtime, entries in catalog().get("devices", {}).items():
        for entry in entries:
            devices.append({"udid": entry["udid"], "name": entry["name"], "state": entry.get("state", "?"),
                            "runtime": runtime.rsplit(".", 1)[-1], "available": entry.get("isAvailable", True)})
    return devices


def resolve(kind: str, wanted: str) -> str:
    """Identifier of a device type or runtime by (partial) name or identifier."""
    for entry in catalog().get(kind, []):
        if wanted in (entry.get("identifier"), entry.get("name")) or wanted in entry.get("name", ""):
            return entry["identifier"]
    raise RuntimeError(f"{kind}: '{wanted}' não encontrado; veja `xcrun simctl list {kind}`")


def git_root(path: str):
    result = subprocess.run(["git", "-C", path, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return os.path.realpath(result.stdout.strip()) if result.returncode == 0 else None


def check_artifacts(path: str) -> str:
    """Real path of the artifacts folder, or ValueError if cleaning it could wipe the project or the home."""
    real = os.path.realpath(path)
    cwd = os.path.realpath(os.getcwd())
    existing = real
    while not os.path.isdir(existing):
        existing = os.path.dirname(existing)
    forbidden = {"/", os.path.realpath(os.path.expanduser("~")), git_root(cwd), git_root(existing)}
    if real in forbidden or cwd == real or cwd.startswith(real.rstrip(os.sep) + os.sep):
        raise ValueError(f"--artifacts {path} recusado: é a raiz, a home, a raiz do repo ou contém o diretório atual; use uma subpasta como .ceo/mobile-qa/")
    return real


class Session:
    def __init__(self, prefix: str = PREFIX, artifacts: str = DEFAULT_ARTIFACTS, max_devices: int = 2, session: str = ""):
        self.prefix = prefix
        self.artifacts = artifacts
        self.max_devices = max_devices
        self.session = session or self.read_marker().get("session", "")

    def read_marker(self) -> dict:
        try:
            with open(os.path.join(self.artifacts, MARKER)) as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def all_ceo(self) -> list[dict]:
        """Every prefixed device, of any session: the RAM cap counts them all."""
        return [d for d in list_devices() if d["name"].startswith(self.prefix)]

    def mine(self) -> list[dict]:
        """Only this session's devices; none when the session has no id yet."""
        if not self.session:
            return []
        return [d for d in self.all_ceo() if d["name"].startswith(f"{self.prefix}{self.session}-")]

    def create(self, role: str, device_type: str = "iPhone 17", runtime: str = "iOS 26", boot: bool = True) -> str:
        check_artifacts(self.artifacts)  # refuse before creating anything
        if len(self.all_ceo()) >= self.max_devices:
            raise TooManySimulators(f"já existem {self.max_devices} simuladores {self.prefix}*; use phx_actor.mjs para o outro papel ou suba --max")
        os.makedirs(self.artifacts, exist_ok=True)
        marker = os.path.join(self.artifacts, MARKER)
        if not os.path.exists(marker):  # first create of the session: id + what the folder already held
            self.session = self.session or uuid.uuid4().hex[:6]
            with open(marker, "w") as f:
                json.dump({"session": self.session, "preexisting": sorted(os.listdir(self.artifacts))}, f)
        udid = simctl("create", f"{self.prefix}{self.session}-{role}", resolve("devicetypes", device_type), resolve("runtimes", runtime))
        if boot:
            simctl("boot", udid)
        return udid

    def cleanup(self) -> dict:
        removed = {"devices": [], "artifacts": []}
        check_artifacts(self.artifacts)
        for device in self.mine():
            if device["state"] == "Booted":
                simctl("shutdown", device["udid"])
            simctl("delete", device["udid"])
            removed["devices"].append(device["udid"])
        marker = os.path.join(self.artifacts, MARKER)
        data = self.read_marker()
        if data and data.get("session", self.session) == self.session:  # no marker (or another session's): not ours, nothing removed
            preexisting = set(data.get("preexisting", []))
            for name in sorted(os.listdir(self.artifacts)):
                if name in KEEP_DIRS or name in preexisting or name == MARKER:
                    continue  # patches, the clips the report cites and what was there before survive the cleanup
                path = os.path.join(self.artifacts, name)
                removed["artifacts"].append(path)
                shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
            os.remove(marker)
        return removed


def default_plan_max(ram_gb: int) -> int:
    return 2 if ram_gb >= 32 else 1  # 16 GB: one simulator; a second one only when asked with --max


def plan(roles: list[str], ram_gb: int, max_devices=None) -> str:
    if max_devices is None:
        max_devices = default_plan_max(ram_gb)
    budget = max(1, min(max_devices, (ram_gb - 8) // RAM_PER_SIM_GB))  # leave ~8 GB for Xcode, Metro and the server
    sims = roles[:budget]
    actors = roles[budget:]
    lines = [f"RAM {ram_gb} GB: {len(sims)} simulador(es) ({', '.join(sims)})" + (f", {len(actors)} papel(is) via phx_actor.mjs ({', '.join(actors)})" if actors else "")]
    for role in sims:
        lines.append(f"  python3 scripts/sim_session.py create {role}    # {PREFIX}<sessão>-{role}")
    for role in actors:
        lines.append(f"  node scripts/phx_actor.mjs --role {role} --url $WS_URL --topic <topic> --script <steps.json>")
    lines.append("  ... testes ...")
    lines.append("  python3 scripts/sim_session.py cleanup     # sempre, mesmo com falha")
    if not actors and len(roles) > 1:
        lines.append("Dois simuladores juntos: feche o Xcode e o navegador antes; se o Mac começar a paginar, volte para 1 simulador + phx_actor.")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--roles", required=True)
    p.add_argument("--ram-gb", type=int, default=16)
    p.add_argument("--max", type=int, default=None, help="simuladores no plano (padrão: 1 abaixo de 32 GB, 2 a partir de 32 GB)")
    c = sub.add_parser("create")
    c.add_argument("role")
    c.add_argument("--device", default="iPhone 17")
    c.add_argument("--runtime", default="iOS 26")
    c.add_argument("--no-boot", action="store_true")
    c.add_argument("--max", type=int, default=2)
    c.add_argument("--artifacts", default=DEFAULT_ARTIFACTS)
    sub.add_parser("list")
    k = sub.add_parser("cleanup")
    k.add_argument("--artifacts", default=DEFAULT_ARTIFACTS)
    k.add_argument("--session", default="", help="id de uma sessão cujo marcador se perdeu (está no nome do simulador)")
    args = parser.parse_args(argv)
    if getattr(args, "artifacts", None) is not None:
        try:
            check_artifacts(args.artifacts)
        except ValueError as error:
            print(error, file=sys.stderr)
            return 2
    if args.cmd == "plan":
        print(plan([r.strip() for r in args.roles.split(",") if r.strip()], args.ram_gb, args.max))
    elif args.cmd == "create":
        print(Session(artifacts=args.artifacts, max_devices=args.max).create(args.role, args.device, args.runtime, boot=not args.no_boot))
    elif args.cmd == "list":
        for d in list_devices():
            print(f"{d['udid']}  {d['name']}  {d['state']}  {d['runtime']}")
    elif args.cmd == "cleanup":
        removed = Session(artifacts=args.artifacts, session=args.session).cleanup()
        print(f"{len(removed['devices'])} simulador(es) apagado(s), {len(removed['artifacts'])} artefato(s) removido(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
