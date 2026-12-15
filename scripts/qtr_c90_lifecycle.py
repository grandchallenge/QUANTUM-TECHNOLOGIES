"""Candidate local admission fence, not a quiescence or certification oracle.

Existing batch receipts, admission intent/PR records and inherited execution
locks remain authoritative. A crash leaves an unresolved acceptance token.
"""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import tempfile
import uuid


class DrainRequested(RuntimeError):
    pass


class LifecycleBlocked(RuntimeError):
    pass


SERVICES = ("evaluator", "admission")


class Fence:
    def __init__(self, root, service):
        if service not in SERVICES:
            raise ValueError("unknown lifecycle service")
        self.root = Path(root)
        self.service = service
        self.path = self.root / ("lifecycle-" + service + ".json")
        self.lock = self.root / ("lifecycle-" + service + ".lock")

    @contextmanager
    def locked(self):
        # Separate short mutex; existing exclusive execution locks are retained.
        fd = os.open(self.lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)

    def read(self):
        try:
            fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW)
        except FileNotFoundError:
            return dict(record_type="QTR_C90_LIFECYCLE_FENCE/1",
                        service=self.service, generation=0,
                        closed=False, active=None, last=None)
        try:
            with os.fdopen(fd) as f:
                state = json.load(f)
        except (ValueError, OSError) as exc:
            raise LifecycleBlocked("unreadable durable fence") from exc
        if (not isinstance(state, dict) or set(state) !=
                {"record_type", "service", "generation", "closed", "active", "last"}
                or state["record_type"] != "QTR_C90_LIFECYCLE_FENCE/1"
                or state["service"] != self.service
                or type(state["generation"]) is not int
                or state["generation"] < 0
                or type(state["closed"]) is not bool
                or (state["closed"] and not state["generation"])):
            raise LifecycleBlocked("invalid durable fence")
        active = state["active"]
        if active is not None and (
            not isinstance(active, dict) or set(active) != {"token", "scope", "generation"}
            or not isinstance(active["token"], str) or not active["token"]
            or not isinstance(active["scope"], str) or not active["scope"]
            or type(active["generation"]) is not int
            or active["generation"] not in (state["generation"], state["generation"] - int(state["closed"]))
        ):
            raise LifecycleBlocked("invalid durable acceptance token")
        last = state["last"]
        if last is not None and (
            not isinstance(last, dict) or set(last) != {"token", "scope", "generation"}
            or not isinstance(last["token"], str) or not last["token"]
            or not isinstance(last["scope"], str) or not last["scope"]
            or type(last["generation"]) is not int
            or not 0 <= last["generation"] <= state["generation"]
        ):
            raise LifecycleBlocked("invalid last settled scope")
        return state

    def write(self, state):
        fd, name = tempfile.mkstemp(dir=self.root, prefix=".wlc-")
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(state, f, sort_keys=True)
                f.write("\n")
                f.flush()
                os.fsync(f.fileno())
            os.replace(name, self.path)
            d = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(d)
            finally:
                os.close(d)
        finally:
            Path(name).unlink(missing_ok=True)

    def status(self):
        with self.locked():
            return self.read()

    def drain(self, generation):
        if type(generation) is not int or generation < 1:
            raise LifecycleBlocked("invalid maintenance generation")
        with self.locked():
            s = self.read()
            if s["closed"] and s["generation"] == generation:
                return s
            if s["closed"] or generation != s["generation"] + 1:
                raise LifecycleBlocked("stale or conflicting maintenance generation")
            s.update(closed=True, generation=generation)
            self.write(s)
            return s

    def check_open(self):
        s = self.status()
        if s["active"] is not None:
            raise LifecycleBlocked("unreconciled acceptance token")
        if s["closed"]:
            raise DrainRequested("admission fenced")

    def begin(self, scope):
        if not isinstance(scope, str) or not scope:
            raise ValueError("missing operation identity")
        with self.locked():
            s = self.read()
            if s["active"] is not None:
                raise LifecycleBlocked("unreconciled acceptance token")
            if s["closed"]:
                raise DrainRequested("admission fenced")
            token = uuid.uuid4().hex
            s["active"] = dict(token=token, scope=scope, generation=s["generation"])
            self.write(s)
            return token

    def settle(self, token):
        # Means only that the accepted execution scope returned normally.
        # Existing receipts and external-effect census must still be verified.
        with self.locked():
            s = self.read()
            if not s["active"] or s["active"]["token"] != token:
                raise LifecycleBlocked("acceptance token mismatch")
            s["last"] = s["active"]
            s["active"] = None
            self.write(s)

    @contextmanager
    def accepted(self, scope):
        token = self.begin(scope)
        yield
        # Exceptions (including process interruption) deliberately retain token.
        self.settle(token)

    def reopen(self, generation, verify):
        """Internal only: caller holds service singleton and verifies recovery.

        The callback must independently reconcile prior work and effects. No
        generic operator flag or successful process exit substitutes for it.
        """
        with self.locked():
            s = self.read()
            if type(generation) is not int or generation != s["generation"]:
                raise LifecycleBlocked("stale resume generation")
            if not s["closed"]:
                raise LifecycleBlocked("resume requires closed admission")
            if verify(s) is not True:
                raise LifecycleBlocked("recovery evidence not verified")
            if s["active"] is not None:s["last"] = s["active"]
            s.update(closed=False, active=None)
            self.write(s)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--service", choices=SERVICES, required=True)
    parser.add_argument("operation", choices=("status", "drain"))
    parser.add_argument("--generation", type=int)
    args = parser.parse_args()
    gate = Fence(args.root, args.service)
    if args.operation == "drain":
        state = gate.drain(args.generation)
    else:
        if args.generation is not None:
            parser.error("generation applies only to drain")
        state = gate.status()
    print(json.dumps(state, sort_keys=True))


if __name__ == "__main__":
    main()
