"""`python -m plugin_platform_hyperv ...`: the plugin from the command line, through the same hooks as the platform's
page and with the same refusals (--accept gives the second confirmation a turn-off or a restore asks for, --force answers
Hyper-V's question before shutting down a locked VM). VM: its name, or its Id.

    status                                    the plugin's status (JSON)
    vms | switches | checkpoints              what Hyper-V holds (JSON)
    start VM [--id ID]                        a VM that is off or saved started, a paused one resumed
    stop VM [--id ID] [--force]               a running VM shut down through its guest
    turn-off VM [--id ID] --accept            a VM's power cut
    save VM [--id ID]                         a VM's memory written to disk, the VM stopped
    checkpoint VM [NAME] [--id ID]            a checkpoint made (Hyper-V names it unless NAME)
    restore VM CHECKPOINT [--id ID] --accept  a VM back to a checkpoint (--id: the checkpoint's Id)
"""
from __future__ import annotations

import argparse
import json
import sys

from liminal_libs.machines.plugin import CommandError

from . import MACHINE, as_its_page


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m plugin_platform_hyperv", description="Hyper-V for Liminal: VMs, switches, checkpoints")
    sub = p.add_subparsers(dest="what")
    sub.add_parser("status", help="the plugin's status (JSON)")
    for what in ("vms", "switches", "checkpoints"):
        sub.add_parser(what, help=f"Hyper-V's {what} (JSON)")
    for what, words in (("start", "a VM started (resumed when paused)"), ("stop", "a running VM shut down through its guest"),
                        ("turn-off", "a VM's power cut"), ("save", "a VM saved"), ("checkpoint", "a checkpoint of a VM made")):
        s = sub.add_parser(what, help=words)
        s.add_argument("vm", help="the VM's name, or its Id")
        if what == "checkpoint":
            s.add_argument("title", nargs="?", help="the checkpoint's name (Hyper-V's own unless given)")
        s.add_argument("--id", dest="vm_id", help="the VM's Id, beside its name")
        if what == "stop":
            s.add_argument("--force", action="store_true", help="when Hyper-V asks first (a locked VM): five minutes to save, then off")
        if what == "turn-off":
            s.add_argument("--accept", action="store_true", help="the second confirmation: what the VM has not saved is lost")
    r = sub.add_parser("restore", help="a VM back to one of its checkpoints")
    r.add_argument("vm", help="the VM's name, or its Id")
    r.add_argument("checkpoint", help="the checkpoint's name")
    r.add_argument("--id", dest="checkpoint_id", help="the checkpoint's Id")
    r.add_argument("--accept", action="store_true", help="the second confirmation: everything since the checkpoint is lost")
    return p


def main(argv: list[str] | None = None, plugin=None, out=None, err=None) -> int:
    p = plugin if plugin is not None else MACHINE
    say = out or print
    tell = err or (lambda s: print(s, file=sys.stderr))
    try:
        args = parser().parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit as e:  # argparse's usage, said already
        return int(e.code or 0)
    what = args.what or "status"
    try:
        if what == "status":  # the status its page draws, asked as its page (0.2.5: a shell names no one)
            with as_its_page():
                say(json.dumps(p.status(), indent=1))
            return 0 if p.present() else 1
        if what in ("vms", "switches", "checkpoints"):
            say(json.dumps(getattr(p, what)(), indent=1))
            return 0
        if what == "start":
            answer = p.start_vm(args.vm, args.vm_id)
        elif what == "stop":
            answer = p.stop_vm(args.vm, args.vm_id, accept_force=args.force)
        elif what == "turn-off":
            answer = p.turn_off_vm(args.vm, args.vm_id, accept_turn_off=args.accept)
        elif what == "save":
            answer = p.save_vm(args.vm, args.vm_id)
        elif what == "checkpoint":
            answer = p.checkpoint_vm(args.vm, args.title, args.vm_id)
        else:
            answer = p.restore_checkpoint(args.vm, args.checkpoint, args.checkpoint_id, accept_restore=args.accept)
    except ValueError as e:  # a refusal: nothing was changed
        hint = {"accept_force": " (--force answers it)", "accept_turn_off": " (--accept turns it off)",
                "accept_restore": " (--accept restores it)"}.get(getattr(e, "accept", None) or "", "")
        tell(f"refused: {e}{hint}")
        return 1
    except CommandError as e:
        tell(f"failed: {e}")
        return 1
    say(answer["said"])
    for line in answer.get("lines") or []:
        say(f"  {line}")
    return 0 if answer.get("ok", True) else 1


if __name__ == "__main__":
    sys.exit(main())
