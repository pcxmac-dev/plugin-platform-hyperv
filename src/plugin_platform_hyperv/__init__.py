"""Hyper-V for Liminal (the user, 2026-11-08: "also if there is a windows container format, a plugin for that, ... and a
plugin for windows virtualization too"; earlier: "basically the platform is the interface for the software/hardware which
facilitates the liminal framework"): this PC's Hyper-V, read through its PowerShell module (the library's
machines.windows.PowerShell, windowless): the host, the virtual machines (state, processors, memory, uptime,
generation), the virtual switches and the checkpoints; and, each change confirmed on the platform's page, a VM started,
shut down, turned off (a second confirmation), saved, checkpointed, or restored to a checkpoint (a second confirmation).

Hyper-V answers administrators and members of Hyper-V Administrators only. The plugin reads as the platform runs; denied,
it says so and is not valid (the platform disables it) until the platform has the rights: run as administrator, or a
member of Hyper-V Administrators. A change runs as the platform does too; denied, it is asked again through Windows'
prompt (UAC) when LIMINAL_ELEVATE=prompt, else it fails saying how to give it the rights. What was read is kept READ_S, so
the page's refreshes and the tray's presence share one read; a change reads again. Nothing runs between asks.

Who may ask its changes (0.2.2, the sweep after the review's PLT-H1; liminal-libs 1.66.0's apps/asking.py): a VM started,
shut down, turned off, saved, checkpointed or restored is asked only from the page (PAGE_ONLY_HOOKS): another plugin's
ask is refused, and liminal-platform 0.34.0 asks its login whether you are at the page. Before, any program on this PC
asked them with two headers, a second confirmation being only an argument: on a platform with Hyper-V's rights a VM's
power was cut, or its state thrown back to a checkpoint, with no prompt; on one without them, with
LIMINAL_ELEVATE=prompt, Windows asked you (UAC) for a change nobody had asked for. Since 0.2.3 its lists made with
Hyper-V's rights (vms, switches, checkpoints) are the page's too (the user, 2026-11-26: "Page-only"); present and
status are asked by anyone, and the command line calls the code itself. Since 0.2.4 a status another plugin asks (the MCP
plugin's, for an agent you granted it) leaves those lists out: no VM, checkpoint or switch table, only the counts; since
0.2.5 so does one that names no one (a program's read), the page's alone holding them (the command line's names it).

    python -m plugin_platform_hyperv status | vms | switches | checkpoints
                                     | start VM | stop VM [--force] | turn-off VM --accept | save VM
                                     | checkpoint VM [NAME] | restore VM CHECKPOINT --accept        (VM: a name or an Id)
"""
from __future__ import annotations

import contextlib
import os
import re
import sys
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime

from liminal_libs.machines.plugin import CommandError, MachinePlugin
from liminal_libs.machines.windows import ELEVATE_VAR, PowerShell

try:  # who asks a hook, handed over in so many words (liminal-libs 1.66.0's apps/asking.py)
    from liminal_libs.apps import asking
except ImportError:  # a library below the floor (1.66.0) names no one: no status is its page's there (0.2.5)
    asking = None

from . import apis as cards
from . import scripts

__version__ = "0.3.0"
GROUP = "Hyper-V Administrators"
RIGHTS = ("run the platform as administrator, or join Hyper-V Administrators (as administrator: Add-LocalGroupMember -SID "
          f"{scripts.GROUP_SID} -Member <you>; then sign out of Windows and in again)")
# Hyper-V's and the Host Compute Service's words for a denial, which the library's windows.DENIED does not hold yet
DENIED_WORDS = ("required permission", "authorization policy", "insufficient privileges", "hyper-v administrators")
READ_S = 10.0  # what was read is kept this long: the page's status, the tray's presence and a hook's look share it
FEATURE = "Microsoft-Hyper-V"
MODULE_FEATURE = "Microsoft-Hyper-V-Management-PowerShell"
ON, OFF, ABSENT = 1, 2, 3  # Win32_OptionalFeature.InstallState
GUID = re.compile(r"^\{?[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\}?$")
TITLE_MAX = 100  # a checkpoint's name, at most
DEFAULT_SWITCH = "c08cb7b8-9b3c-408e-8e30-5e16a3aeb444"  # Windows' Default Switch (NAT), the same Id on every PC
STARTS = ("Off", "Saved", "Paused")  # Start (Resume for a paused one)
RUNS = ("Running",)  # Shut down
TURNS_OFF = ("Running", "Paused", "Starting", "Stopping")  # Turn off: also one stuck starting or shutting down
SAVES = ("Running", "Paused")
STEADY = ("Off", "Running", "Saved", "Paused")  # a checkpoint made, a checkpoint restored
TIMEOUT_S = {"start": 180.0, "stop": 420.0, "turn_off": 120.0, "save": 420.0, "checkpoint": 900.0, "restore": 420.0}
SYSTEMS = {"linux": "Linux", "darwin": "macOS"}
SWITCH_TYPES = {"External": "External: the VMs reach the network through the adapter",
                "Internal": "Internal: the VMs and this PC", "Private": "Private: the VMs alone"}
UNITS = ("B", "KB", "MB", "GB", "TB", "PB")
# what a status another plugin asks says in place of the lists (0.2.4)
LISTS_WORDS = ("the VMs, their checkpoints and the switches are listed on its page alone (vms, switches and "
               "checkpoints are its page's, made with Hyper-V's rights)")


def for_its_page() -> bool:
    """Whether the status being answered is its page's (0.2.4; Liminal's complete review, item 14's P2-2): asked from
    the page (asking.PAGE), and since 0.2.5 from the page alone (Monday list item 7; the user: "Yes, change it").
    Another plugin's ask is not (the MCP plugin's, for an agent you granted this status, or any plugin's through the
    app), and now neither is an ask that names no one: liminal-platform 0.42.2 names its page when its login shows you
    there (GET /api/machines/hyperv and its other reads for the page), so a program's read and the platform's own are
    told from the page's: they get the status without what only the page asks (vms, switches, checkpoints: the user,
    2026-11-26, "Page-only"). The command line names its page for its status (as_its_page). The plugin needs
    liminal-libs 1.66.0, which names who asks (the user, 2026-12-01: "Raise floor to 1.66.0"): were the module missing,
    no status would be its page's, not even one the page asks."""
    return asking is not None and asking.asker() == asking.PAGE


def as_its_page():
    """The block asked as its page asks (asking.PAGE), the asker before put back after it: the command line's status
    (0.2.5), which prints what the page draws, though the shell it runs in names no one. Nothing where the asking
    module is missing (a library below the floor, 1.66.0): no status is its page's there."""
    return asking.asking(asking.PAGE) if asking is not None else contextlib.nullcontext()


class Refusal(ValueError):
    """A change not made, and why: nothing was asked of Hyper-V. `accept`: the argument that, set, makes it anyway (a VM
    turned off, a checkpoint restored, a locked VM shut down); the platform's page asks it as a second, explicit
    confirmation."""

    def __init__(self, message: str, accept: str | None = None):
        super().__init__(message)
        self.accept = accept


# -- in words ----------------------------------------------------------------------------------------------------------
def size(n) -> str:
    if not n:
        return "–"
    v, i = float(n), 0
    while v >= 1024 and i < len(UNITS) - 1:
        v /= 1024
        i += 1
    return f"{v:.0f} {UNITS[i]}" if i == 0 or v >= 100 else f"{v:.1f} {UNITS[i]}"


def uptime(seconds) -> str:
    s = int(seconds or 0)
    if s <= 0:
        return "–"
    d, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    return f"{d} d {h} h" if d else f"{h} h {m:02d} min" if h else f"{m} min" if m else f"{s} s"


def when(iso) -> str:
    """An ISO time (Z for UTC) as this machine's local time."""
    if not iso:
        return "–"
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone().strftime("%b %d %H:%M")
    except (ValueError, OSError, OverflowError):
        return str(iso)


def plural(n: int, word: str, many: str | None = None) -> str:
    return f"{n} {word if n == 1 else many or word + 's'}"


def cell(text, sub: str | None = None):
    return {"text": text, "sub": sub} if sub else text


def truthy(v) -> bool:
    return v if isinstance(v, bool) else str(v if v is not None else "").strip().lower() in ("1", "true", "yes", "on")


def denied_words(text: str) -> bool:
    low = str(text or "").lower()
    return any(w in low for w in DENIED_WORDS)


def networks(text: str) -> list[str]:
    """A VM's network adapters as read ("Default Switch|172.20.1.5,fe80::1;..."), each as "switch address"."""
    out = []
    for part in str(text or "").split(";"):
        if not part.strip():
            continue
        switch, _, addresses = part.partition("|")
        v4 = [a for a in addresses.split(",") if a and ":" not in a]
        out.append(" ".join(x for x in (switch.strip() or "not connected", (v4 or [a for a in addresses.split(",") if a] or [""])[0]) if x))
    return out


def memory_words(v: dict) -> str:
    if v.get("Dynamic"):
        return f"dynamic, {size(v.get('Minimum'))} to {size(v.get('Maximum'))}"
    return f"{size(v.get('Startup'))}, static"


# -- what was read -----------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Reading:
    """One read of Hyper-V (scripts.READ): the rights, the features, the module and the service, then the host, the VMs,
    the switches and the checkpoints; `failed`: why those could not be read (a denial among them); `error`: why nothing
    could be read at all (PowerShell itself)."""

    elevated: bool = False
    group: bool = False  # a member of Hyper-V Administrators
    windows: dict = field(default_factory=dict)
    hypervisor: bool | None = None
    features: dict = field(default_factory=dict)  # name -> Win32_OptionalFeature.InstallState
    features_read: bool = False  # the features were read (none of Hyper-V's among them: an edition without it)
    module: bool = False
    service: dict | None = None  # vmms: {Status, StartType}
    failed: str = ""
    failed_type: str = ""
    host: dict | None = None
    vms: tuple = ()
    switches: tuple = ()
    checkpoints: tuple = ()
    error: str = ""

    @classmethod
    def of(cls, row: dict) -> "Reading":
        def rows(key: str) -> tuple:
            found = row.get(key) or []
            return tuple(r for r in (found if isinstance(found, list) else [found]) if isinstance(r, dict))

        return cls(elevated=bool(row.get("Elevated")), group=bool(row.get("Group")),
                   windows=dict(row.get("Windows") or {}) if isinstance(row.get("Windows"), dict) else {},
                   hypervisor=row.get("Hypervisor") if isinstance(row.get("Hypervisor"), bool) else None,
                   features={str(f.get("Name")): int(f.get("State") or 0) for f in rows("Features")},
                   features_read=bool(row.get("FeaturesRead")),
                   module=bool(row.get("Module")), service=row.get("Service") if isinstance(row.get("Service"), dict) else None,
                   failed=str(row.get("Failed") or ""), failed_type=str(row.get("FailedType") or ""),
                   host=row.get("Host") if isinstance(row.get("Host"), dict) else None,
                   vms=rows("VMs"), switches=rows("Switches"), checkpoints=rows("Checkpoints"))

    @property
    def rights(self) -> bool:
        return self.elevated or self.group

    @property
    def denied(self) -> bool:
        """The host, VMs and switches not read for want of rights (Hyper-V's words in any language: no rights here)."""
        return bool(self.failed) and (not self.rights or denied_words(self.failed))

    @property
    def on(self) -> bool:
        """Hyper-V turned on (its feature; its service where the features could not be read)."""
        state = self.features.get(FEATURE)
        return state == ON if state is not None else (not self.features_read and self.service is not None)

    @property
    def running(self) -> bool:
        return bool(self.service) and str(self.service.get("Status")) == "Running"


def validity(r: Reading) -> tuple[bool, bool, str]:
    """(present, valid, why): Hyper-V there (turned on) and readable here; why not, in words."""
    if r.error:
        return False, False, f"Hyper-V could not be read: {r.error}"
    if not r.on:
        if r.features.get(FEATURE) == ABSENT or (r.features_read and FEATURE not in r.features):
            return False, False, "this edition of Windows has no Hyper-V (Windows Home): Pro and Enterprise have it"
        return False, False, ("Hyper-V is off: Windows Features (optionalfeatures.exe) turns it on, as administrator "
                              "(Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V -All), then a restart")
    if not r.module:
        return True, False, ("Hyper-V's PowerShell module is not installed: Windows Features, Hyper-V, Hyper-V Management Tools, "
                             f"Hyper-V Module for Windows PowerShell ({MODULE_FEATURE})")
    if r.service is None:
        return True, False, "Hyper-V's Virtual Machine Management service (vmms) is not installed: turn Hyper-V's services on in Windows Features"
    if not r.running:
        return True, False, (f"Hyper-V's Virtual Machine Management service (vmms) is {str(r.service.get('Status')).lower()}: it starts "
                             "with Windows; Start-Service vmms, as administrator, starts it now")
    if r.denied:
        return True, False, f"Hyper-V answers administrators and {GROUP} only, and the platform is neither: {RIGHTS}"
    if r.failed:
        return True, False, f"Hyper-V cannot be read: {r.failed}"
    if r.host is None:
        return True, False, "Hyper-V did not say what its host is"
    return True, True, ""


def rights_words(r: Reading) -> str:
    if r.elevated:
        return "administrator (the platform runs elevated)"
    if r.group:
        return f"a member of {GROUP}"
    return f"neither administrator nor a member of {GROUP}"


def windows_words(w: dict) -> str:
    if not w:
        return ""
    caption = str(w.get("Caption") or "Windows").replace("Microsoft ", "")
    build = ".".join(x for x in (str(w.get("Build") or ""), str(w.get("Revision") or "")) if x)
    return " ".join(x for x in (caption, str(w.get("Release") or ""), f"(build {build})" if build else "") if x)


class _Kept:
    """What the plugin keeps between asks, shared by its copies (the registry hands out a shallow one): the last read."""

    def __init__(self):
        self.lock = threading.Lock()
        self.reading: Reading | None = None
        self.at = 0.0


class HyperVPlugin(MachinePlugin):
    """Hyper-V on this PC: present when Hyper-V is turned on; valid when the platform may read it."""

    name = "hyperv"
    title = "Hyper-V"
    about = ("This PC's Hyper-V: its virtual machines, switches and checkpoints; a VM started, shut down, turned off, saved, "
             "checkpointed or restored, each change confirmed")
    api = "2.2"
    apis = cards.APIS  # what it attaches to (plugin API 2.2): Hyper-V's module, and Windows' CIM, services, rights (apis.py)
    order = 750
    ICON = "hyperv"  # Hyper-V's machine within a machine (liminal-libs 1.33.0's icons.js)
    SECTION = "virtualization"  # drawn under the platform's Virtualization plugins (liminal-platform 0.26.0)
    HOOKS = (*MachinePlugin.HOOKS, "vms", "switches", "checkpoints", "start_vm", "stop_vm", "turn_off_vm", "save_vm",
             "checkpoint_vm", "restore_checkpoint")
    # Its changes, asked only from its page (0.2.2, the sweep after the review's PLT-H1; liminal-libs 1.66.0's
    # apps/asking.py): another plugin's ask is refused (403), and liminal-platform 0.34.0 refuses one over HTTP (401)
    # unless its login shows that you are at the page. Before, any program on this PC could ask them with two headers,
    # a second confirmation (accept_force, accept_turn_off, accept_restore) being only an argument: on a platform with
    # Hyper-V's rights a VM's power cut or its state thrown back to a checkpoint, with no prompt; with
    # LIMINAL_ELEVATE=prompt, Windows' prompt (UAC) for a change nobody asked for. The command line calls their code
    # directly, not through an ask. Its lists are the page's too (0.2.3; the user, 2026-11-26: "Yes, closed by
    # default", and of the reads made with a key or with rights: "Page-only"): vms, switches and checkpoints hand out
    # what Hyper-V's rights read here, every VM's Id, state, networks and notes, each checkpoint's name. With them
    # every hook says who may ask it (liminal-libs 1.107.0's conformance.warnings is empty). present and status are
    # asked by anyone; a status another plugin asks leaves those lists out (0.2.4: for_its_page), and so does one that
    # names no one (0.2.5).
    PAGE_ONLY_HOOKS = ("start_vm", "stop_vm", "turn_off_vm", "save_vm", "checkpoint_vm", "restore_checkpoint",
                       "vms", "switches", "checkpoints")
    # What it needs of a machine (0.3.0; liminal_libs.needs, 1.103.0, read by name and never called): Microsoft's
    # "System Requirements for Hyper-V on Windows and Windows Server" as rows, each required, and Windows' hypervisor
    # running for its machines, a part. The page is on its Windows card (apis.REQUIREMENTS, read 2026-11-26). Its
    # module, vmms and the rights stay its validity (validity()). Its base's rows are read through getattr alone, so a
    # library before 1.103.0 loads it as before.
    NEEDS = (*getattr(MachinePlugin, "NEEDS", ()),
             ("kernel", "windows", "required", "Hyper-V is Windows' own"),
             ("windows.feature", "Microsoft-Hyper-V", "required",
              "an edition whose Windows Features list Hyper-V (Pro and Enterprise do; Home does not)"),
             ("architecture", "x86-64|arm64", "required", "a 64-bit processor"),
             ("virtualization", "extensions", "required", "VM Monitor Mode extensions: Intel VT-x, AMD-V"),
             ("virtualization", "slat", "required", "second level address translation (SLAT)"),
             ("virtualization", "firmware", "required", "virtualization on in the BIOS or UEFI"),
             ("cpu", "nx", "required", "hardware DEP, available and on"),
             ("memory", ">= 4 GiB", "required", "at least 4 GB of memory"),
             ("virtualization", "hypervisor", "part", "its machines start only while Windows' hypervisor runs"))

    def __init__(self, powershell: PowerShell | None = None, system: str | None = None, env=None, clock=None):
        self.ps = powershell if powershell is not None else PowerShell()
        self._system = sys.platform if system is None else system  # a test's; this machine's otherwise
        self._env = env  # the environment LIMINAL_ELEVATE is read from (a test's; os.environ otherwise)
        self._clock = clock or time.monotonic
        self._kept = _Kept()

    # -- what is read ----------------------------------------------------------------------------------------------------
    def not_for_here(self) -> str:
        if self._system.startswith(("win32", "cygwin")):
            return ""
        return f"Hyper-V is Windows' own, and this machine runs {SYSTEMS.get(self._system, self._system)}"

    def read(self, fresh: bool = False) -> Reading:
        """Hyper-V as it is now (kept READ_S unless `fresh`)."""
        now = self._clock()
        with self._kept.lock:
            kept, at = self._kept.reading, self._kept.at
        if kept is not None and not fresh and now - at < READ_S:
            return kept
        try:
            rows = self.ps.json(scripts.READ)
            r = Reading.of(rows[0] if rows and isinstance(rows[0], dict) else {})
        except (CommandError, ValueError) as e:  # PowerShell failed, or its answer was not JSON
            r = Reading(error=str(e) or type(e).__name__)
        with self._kept.lock:
            self._kept.reading, self._kept.at = r, self._clock()
        return r

    def forget(self) -> None:
        """What was read dropped: the next ask reads again (after a change; when detached)."""
        with self._kept.lock:
            self._kept.reading, self._kept.at = None, 0.0

    def detach(self) -> None:
        self.forget()
        super().detach()

    def api_facts(self) -> dict:
        """What it learned of its APIs while it ran (plugin API 2.2), asking nothing: the last read's host, the version a
        new VM gets, how many VMs, switches and checkpoints, and why the module could not be read; what Windows said
        (Hyper-V's feature, the hypervisor, vmms, the rights); how long ago. Nothing read yet: {}."""
        with self._kept.lock:
            r, at = self._kept.reading, self._kept.at
        if r is None:
            return {}
        ago = f"{max(0, int(self._clock() - at))} s ago (kept {READ_S:g} s)"
        windows: dict[str, str] = {"Read": ago}
        if r.error:
            windows["Not read"] = r.error[:200]
        if r.windows:
            windows["Windows"] = windows_words(r.windows)
        state = r.features.get(FEATURE)
        windows["Hyper-V"] = {ON: "on", OFF: "off", ABSENT: "not in this edition"}.get(state, "on" if r.on else "not read")
        if r.hypervisor is not None:
            windows["Hypervisor"] = "running" if r.hypervisor else "not running"
        if r.service is not None:
            windows["vmms"] = f"{str(r.service.get('Status')).lower()}, {str(r.service.get('StartType') or '?').lower()}"
        windows["Rights"] = rights_words(r)
        out = {cards.WINDOWS: windows}
        module: dict[str, str] = {"Read": ago, "Installed": "yes" if r.module else "no"}
        if r.host:
            module["Host"] = str(r.host.get("Name") or "")
            if r.host.get("DefaultVersion"):
                module["A new VM's version"] = str(r.host["DefaultVersion"])
            module["Read"] = f"{ago}: {plural(len(r.vms), 'VM')}, {plural(len(r.switches), 'switch', 'switches')}, " \
                             f"{plural(len(r.checkpoints), 'checkpoint')}"
        if r.failed:
            module["Refused"] = ("for want of rights: " if r.denied else "") + r.failed[:200]
        out[cards.MODULE] = module
        return out

    def present(self) -> bool:
        return not self.not_for_here() and validity(self.read())[0]

    def usable(self) -> Reading:
        """Hyper-V read again now, readable; CommandError saying why not."""
        note = self.not_for_here()
        if note:
            raise CommandError(note)
        r = self.read(fresh=True)
        _, valid, why = validity(r)
        if not valid:
            raise CommandError(why, denied=r.denied)
        return r

    def vms(self) -> list[dict]:
        """The VMs: their Id, name, state, processors, memory, uptime, generation and version, network, checkpoint type."""
        return [{"id": v.get("Id"), "name": v.get("Name"), "state": v.get("State"), "status": v.get("Status"), "cpu": v.get("Cpu"),
                 "processors": v.get("Processors"), "memoryAssigned": v.get("Assigned"), "memoryStartup": v.get("Startup"),
                 "dynamicMemory": v.get("Dynamic"), "uptimeSeconds": v.get("Uptime"), "generation": v.get("Generation"),
                 "version": v.get("Version"), "checkpointType": v.get("CheckpointType"), "networks": networks(v.get("Networks")),
                 "notes": v.get("Notes")} for v in self.usable().vms]

    def switches(self) -> list[dict]:
        return [{"id": s.get("Id"), "name": s.get("Name"), "type": s.get("Type"), "adapter": s.get("Adapter"),
                 "sharedWithThisPc": s.get("Shared"), "notes": s.get("Notes")} for s in self.usable().switches]

    def checkpoints(self) -> list[dict]:
        return [{"id": c.get("Id"), "vmId": c.get("VmId"), "vm": c.get("VmName"), "name": c.get("Name"), "type": c.get("Type"),
                 "created": c.get("Created"), "parent": c.get("Parent")} for c in self.usable().checkpoints]

    # -- the platform's page ---------------------------------------------------------------------------------------------
    def status(self) -> dict:
        note = self.not_for_here()
        if note:
            return self.not_here_status(note)
        r = self.read()
        present, valid, why = validity(r)
        out: dict = {"present": present, "summary": summary(r, valid, why)}
        out.update(self._facts(r))
        out["valid"], out["why"] = valid, why
        if valid and not for_its_page():  # another plugin's ask, or no one's (0.2.5): what only the page asks left out
            out["tables"], out["forms"], out["lists"] = [], [], LISTS_WORDS
        elif valid:
            out["tables"] = [vms_table(r), checkpoints_table(r), switches_table(r)]
            out["forms"] = forms()
            trouble = []
            if r.hypervisor is False:
                trouble.append("the hypervisor is not running, so no VM can start: bcdedit /set hypervisorlaunchtype auto, as "
                               "administrator, then a restart")
            if trouble:
                out["problem"] = "; ".join(trouble)
        return out

    def _facts(self, r: Reading) -> dict:
        """The specifics, in words, in the order shown."""
        out: dict = {}
        if r.windows:
            out["windows"] = windows_words(r.windows)
        state = r.features.get(FEATURE)
        out["hyperV"] = {ON: "on", OFF: "off", ABSENT: "not in this edition of Windows"}.get(state, "on" if r.on else "not read")
        if r.hypervisor is not None:
            out["hypervisor"] = "running" if r.hypervisor else "not running"
        if r.service is not None:
            starts = {"Automatic": "starts with Windows", "Manual": "started when asked", "Disabled": "disabled"}
            start = str(r.service.get("StartType") or "")
            out["vmms"] = f"{str(r.service.get('Status')).lower()} ({starts.get(start, start.lower() or 'its start not read')})"
        out["module"] = "installed" if r.module else "not installed"
        out["rights"] = rights_words(r)
        env = os.environ if self._env is None else self._env
        prompt = (env.get(ELEVATE_VAR) or "").strip().lower() == "prompt"
        out["aChangeDenied"] = ("is asked again through Windows' prompt (UAC)" if prompt else
                                f"fails, saying how to give it the rights ({ELEVATE_VAR}=prompt: Windows asks, UAC)")
        h = r.host
        if h:
            out["host"] = str(h.get("Name") or "")
            out["processors"] = f"{h.get('Processors')} logical"
            out["memory"] = size(h.get("Memory"))
            out["vmFolder"] = str(h.get("VmPath") or "")
            out["diskFolder"] = str(h.get("DiskPath") or "")
            out["enhancedSession"] = "on" if h.get("EnhancedSession") else "off"
            if h.get("DefaultVersion"):
                out["newVmVersion"] = str(h["DefaultVersion"])
        if r.host is not None:
            states = {}
            for v in r.vms:
                states[str(v.get("State"))] = states.get(str(v.get("State")), 0) + 1
            out["vms"] = f"{len(r.vms)}" + (": " + ", ".join(f"{n} {s.lower()}" for s, n in sorted(states.items())) if states else "")
            out["switches"] = str(len(r.switches))
            out["checkpoints"] = str(len(r.checkpoints))
        if r.failed and not r.denied:
            out["readFailed"] = r.failed
        return out

    # -- the changes -----------------------------------------------------------------------------------------------------
    def _vm(self, name, vm_id=None, r: Reading | None = None) -> dict:
        """The VM named (its name, or its Id; with the Id, the name must still be its name), as read again now."""
        r = r if r is not None else self.usable()
        name, vm_id = str(name or "").strip(), str(vm_id or "").strip().strip("{}")
        if not vm_id and GUID.match(name):
            vm_id, name = name.strip("{}"), ""
        if not name and not vm_id:
            raise ValueError("which VM: its name or its Id")
        if vm_id:
            if not GUID.match(vm_id):
                raise ValueError(f"{vm_id!r} is not a VM's Id (a GUID)")
            vm = next((v for v in r.vms if str(v.get("Id")).lower() == vm_id.lower()), None)
            if vm is None:
                raise ValueError(f"no VM has the Id {vm_id} (removed since?): look again")
            if name and vm.get("Name") != name:
                raise ValueError(f"the VM {vm_id} is named {vm.get('Name')} now, not {name}: look again")
            return vm
        found = [v for v in r.vms if v.get("Name") == name] or [v for v in r.vms if str(v.get("Name")).lower() == name.lower()]
        if not found:
            names = ", ".join(sorted(str(v.get("Name")) for v in r.vms))
            raise ValueError(f"no VM is named {name}: " + (names or "there is none"))
        if len(found) > 1:
            raise ValueError(f"{len(found)} VMs are named {name}: name one by its Id ({', '.join(str(v.get('Id')) for v in found)})")
        return found[0]

    def _admin(self, script: str, timeout: float, r: Reading | None = None) -> str:
        """A change run as the platform runs; denied (the library's words, Hyper-V's, or no rights here), asked again
        through Windows' prompt (UAC) when LIMINAL_ELEVATE=prompt, else a CommandError saying how to give it the rights.
        What was read is dropped either way: the next look reads again."""
        try:
            return self.ps.run(script, timeout)
        except CommandError as e:
            if not (e.denied or denied_words(str(e)) or (r is not None and not r.rights)):
                raise
            env = os.environ if self._env is None else self._env
            if (env.get(ELEVATE_VAR) or "").strip().lower() == "prompt":
                return self.ps.run_elevated(script, max(timeout, 600.0))
            raise CommandError(f"this needs Hyper-V's rights: {RIGHTS}; or set {ELEVATE_VAR}=prompt to be asked (UAC) when a "
                               f"change needs them ({e})", denied=True) from None
        finally:
            self.forget()

    def start_vm(self, name, vm_id=None) -> dict:
        """A VM that is off or saved started, a paused one resumed."""
        r = self.usable()
        vm = self._vm(name, vm_id, r)
        state = str(vm.get("State"))
        if state not in STARTS:
            raise ValueError(f"{vm['Name']} is {state.lower()}: a VM that is off, saved or paused starts")
        self._admin(scripts.start(vm["Id"], resume=state == "Paused"), TIMEOUT_S["start"], r)
        done = "resumed" if state == "Paused" else "started from where it was saved" if state == "Saved" else "started"
        return {"said": f"{vm['Name']} {done}", "lines": [], "ok": True}

    def stop_vm(self, name, vm_id=None, accept_force=False) -> dict:
        """A running VM shut down through its guest; Hyper-V's question for a locked VM (or one someone is signed in to)
        comes back as a refusal that `accept_force` answers (Stop-VM -Force: five minutes for its programs to save)."""
        r = self.usable()
        vm = self._vm(name, vm_id, r)
        state = str(vm.get("State"))
        if state not in RUNS:
            raise ValueError(f"{vm['Name']} is {state.lower()}: a running VM shuts down (Turn off ends one that is paused or stuck)")
        force = truthy(accept_force)
        out = self._admin(scripts.stop(vm["Id"], force), TIMEOUT_S["stop"], r)
        if any(line.startswith(scripts.ASKED) for line in out.splitlines()):
            raise Refusal(f"{vm['Name']} was not shut down: Hyper-V asks first, since the VM is locked or someone is signed in "
                          "to it, and a question of Hyper-V's cannot be answered here. Nothing was changed.", accept="accept_force")
        return {"said": f"{vm['Name']} shut down" + (" (forced: its programs had five minutes to save)" if force else ""),
                "lines": [], "ok": True}

    def turn_off_vm(self, name, vm_id=None, accept_turn_off=False) -> dict:
        """A VM's power cut (a second confirmation: `accept_turn_off`)."""
        r = self.usable()
        vm = self._vm(name, vm_id, r)
        state = str(vm.get("State"))
        if state not in TURNS_OFF:
            raise ValueError(f"{vm['Name']} is {state.lower()}: a VM that is running, paused, starting or shutting down turns off")
        if not truthy(accept_turn_off):
            raise Refusal(f"{vm['Name']} was not turned off yet: turning it off is cutting its power, so nothing in it closes "
                          "and what it has not saved is lost.", accept="accept_turn_off")
        self._admin(scripts.turn_off(vm["Id"]), TIMEOUT_S["turn_off"], r)
        return {"said": f"{vm['Name']} turned off", "lines": [], "ok": True}

    def save_vm(self, name, vm_id=None) -> dict:
        """A running or paused VM saved: its memory written to disk, the VM stopped; Start goes on from there."""
        r = self.usable()
        vm = self._vm(name, vm_id, r)
        state = str(vm.get("State"))
        if state not in SAVES:
            raise ValueError(f"{vm['Name']} is {state.lower()}: a running or paused VM is saved")
        self._admin(scripts.save(vm["Id"]), TIMEOUT_S["save"], r)
        return {"said": f"{vm['Name']} saved: Start goes on from where it is now", "lines": [], "ok": True}

    def checkpoint_vm(self, name, title=None, vm_id=None) -> dict:
        """A checkpoint of the VM made, of the type its settings say (`title`: its name; Hyper-V's own otherwise)."""
        r = self.usable()
        vm = self._vm(name, vm_id, r)
        state = str(vm.get("State"))
        if state not in STEADY:
            raise ValueError(f"{vm['Name']} is {state.lower()}: a checkpoint is made of a VM that is off, running, saved or paused")
        if str(vm.get("CheckpointType")) == "Disabled":
            raise ValueError(f"checkpoints are turned off for {vm['Name']} (its settings, Checkpoints)")
        title = str(title or "").strip()
        if len(title) > TITLE_MAX or any(ord(c) < 32 for c in title):
            raise ValueError(f"a checkpoint's name is one line of at most {TITLE_MAX} characters")
        out = self._admin(scripts.checkpoint(vm["Id"], title or None), TIMEOUT_S["checkpoint"], r)
        made = next((line[len(scripts.RESULT):].strip() for line in out.splitlines() if line.startswith(scripts.RESULT)), "") or title
        return {"said": f"a checkpoint of {vm['Name']} made" + (f": {made}" if made else ""),
                "lines": [f"its type: {vm.get('CheckpointType') or 'the VM settings say'}"], "ok": True}

    def restore_checkpoint(self, name, checkpoint, checkpoint_id=None, accept_restore=False) -> dict:
        """A VM restored to one of its checkpoints (`checkpoint`: its name, `checkpoint_id` its Id; a second confirmation:
        `accept_restore`). A running or paused VM is turned off first, as Hyper-V Manager's Revert does."""
        r = self.usable()
        cp = self._checkpoint(name, checkpoint, checkpoint_id, r)
        vm = self._vm("", cp.get("VmId"), r)
        state = str(vm.get("State"))
        if state not in STEADY:
            raise ValueError(f"{vm['Name']} is {state.lower()}: a VM that is off, running, saved or paused is restored")
        if not truthy(accept_restore):
            raise Refusal(f"{vm['Name']} was not restored yet: going back to {cp['Name']} loses everything it did since"
                          + (", and it is turned off first, losing what it has not saved" if state in ("Running", "Paused") else "")
                          + ".", accept="accept_restore")
        self._admin(scripts.restore(vm["Id"], cp["Id"]), TIMEOUT_S["restore"], r)
        return {"said": f"{vm['Name']} restored to {cp['Name']}", "lines": [], "ok": True}

    def _checkpoint(self, name, checkpoint, checkpoint_id, r: Reading) -> dict:
        """The checkpoint named: by its Id (its VM's and its own names, when given, must still be theirs), else by its
        VM's name and its own."""
        name, checkpoint = str(name or "").strip(), str(checkpoint or "").strip()
        cid = str(checkpoint_id or "").strip().strip("{}")
        if cid:
            if not GUID.match(cid):
                raise ValueError(f"{cid!r} is not a checkpoint's Id (a GUID)")
            cp = next((c for c in r.checkpoints if str(c.get("Id")).lower() == cid.lower()), None)
            if cp is None:
                raise ValueError(f"no checkpoint has the Id {cid} (removed since?): look again")
            if (name and not GUID.match(name) and cp.get("VmName") != name) or (checkpoint and cp.get("Name") != checkpoint):
                raise ValueError(f"the checkpoint {cid} is {cp.get('VmName')}'s {cp.get('Name')} now: look again")
            return cp
        vm = self._vm(name, None, r)
        if not checkpoint:
            raise ValueError(f"which of {vm['Name']}'s checkpoints: its name or its Id")
        found = [c for c in r.checkpoints if str(c.get("VmId")).lower() == str(vm["Id"]).lower() and c.get("Name") == checkpoint]
        if not found:
            names = ", ".join(str(c.get("Name")) for c in r.checkpoints if str(c.get("VmId")).lower() == str(vm["Id"]).lower())
            raise ValueError(f"{vm['Name']} has no checkpoint named {checkpoint}: " + (names or "it has none"))
        if len(found) > 1:
            raise ValueError(f"{vm['Name']} has {len(found)} checkpoints named {checkpoint}: name one by its Id")
        return found[0]


# -- the tables and the forms ------------------------------------------------------------------------------------------
def summary(r: Reading, valid: bool, why: str) -> str:
    if not valid:
        if r.denied:
            return f"not readable here: Hyper-V answers administrators and {GROUP} only"
        return why.split(":")[0] if why else "not present"
    running = sum(1 for v in r.vms if v.get("State") == "Running")
    return (plural(len(r.vms), "VM") + (f", {running} running" if r.vms else "") + " · " + plural(len(r.switches), "switch", "switches")
            + " · " + plural(len(r.checkpoints), "checkpoint"))


def _button(form: str, title: str, v: dict) -> dict:
    return {"form": form, "title": title, "values": {"name": v.get("Name"), "vm_id": v.get("Id")}, "label": f"{title} {v.get('Name')}"}


def vms_table(r: Reading) -> dict:
    """The VMs (Get-VM): each one's state, processor, memory, uptime and generation, and the changes its state allows."""
    counts: dict[str, int] = {}
    for c in r.checkpoints:
        counts[str(c.get("VmId")).lower()] = counts.get(str(c.get("VmId")).lower(), 0) + 1
    rows = []
    for v in sorted(r.vms, key=lambda x: str(x.get("Name")).lower()):
        state = str(v.get("State"))
        about = " · ".join(x for x in (f"version {v['Version']}" if v.get("Version") else "", *networks(v.get("Networks")),
                                       plural(counts.get(str(v.get("Id")).lower(), 0), "checkpoint")) if x)
        power = (_button("start", "Resume" if state == "Paused" else "Start", v) if state in STARTS else
                 _button("stop", "Shut down", v) if state in RUNS else "")
        checkpoint = _button("checkpoint", "Checkpoint…", v) if state in STEADY and v.get("CheckpointType") != "Disabled" else ""
        rows.append([cell(str(v.get("Name")), about), cell(state, str(v.get("Status") or "") or None),
                     cell(f"{int(v.get('Cpu') or 0)}%", plural(int(v.get("Processors") or 0), "virtual processor")),
                     cell(size(v.get("Assigned")), memory_words(v)), uptime(v.get("Uptime")), str(v.get("Generation") or "–"),
                     power, _button("turn_off", "Turn off", v) if state in TURNS_OFF else "",
                     _button("save", "Save", v) if state in SAVES else "", checkpoint])
    return {"title": "Virtual machines", "note": "Get-VM: the processor as a share of this PC's, the memory assigned now",
            "empty": "No virtual machines yet: Hyper-V Manager (or New-VM) makes one.",
            "columns": [{"title": "VM"}, {"title": "State"}, {"title": "CPU", "num": True}, {"title": "Memory", "num": True},
                        {"title": "Uptime", "num": True}, {"title": "Generation", "num": True}, {"title": "Power"},
                        {"title": "Turn off"}, {"title": "Save"}, {"title": "Checkpoint"}],
            "rows": rows}


def checkpoints_table(r: Reading) -> dict:
    """The checkpoints (Get-VMSnapshot), by VM and then by when they were made; each restored from its row."""
    current = {str(v.get("Id")).lower(): str(v.get("Parent") or "") for v in r.vms}
    states = {str(v.get("Id")).lower(): str(v.get("State")) for v in r.vms}
    rows = []
    for c in sorted(r.checkpoints, key=lambda x: (str(x.get("VmName")).lower(), str(x.get("Created")))):
        vm = str(c.get("VmId")).lower()
        mark = "the VM's state now goes on from it" if current.get(vm) and current.get(vm) == c.get("Name") else None
        button = ({"form": "restore", "title": "Restore…", "label": f"Restore {c.get('VmName')} to {c.get('Name')}",
                   "values": {"name": c.get("VmName"), "checkpoint": c.get("Name"), "checkpoint_id": c.get("Id")}}
                  if states.get(vm) in STEADY else "")
        rows.append([str(c.get("VmName")), cell(str(c.get("Name")), mark), str(c.get("Type") or "–"), when(c.get("Created")),
                     str(c.get("Parent") or "–"), button])
    return {"title": "Checkpoints", "note": "Get-VMSnapshot: a VM goes back to one, losing everything it did since",
            "empty": "No checkpoints: a VM's Checkpoint button makes one.",
            "columns": [{"title": "VM"}, {"title": "Checkpoint"}, {"title": "Type"}, {"title": "Made"}, {"title": "After"},
                        {"title": "Restore"}],
            "rows": rows}


def switches_table(r: Reading) -> dict:
    """The virtual switches (Get-VMSwitch) and how many VMs each one connects."""
    used: dict[str, int] = {}
    for v in r.vms:
        for part in str(v.get("Networks") or "").split(";"):
            switch = part.partition("|")[0].strip()
            if switch:
                used[switch] = used.get(switch, 0) + 1
    rows = []
    for s in sorted(r.switches, key=lambda x: str(x.get("Name")).lower()):
        default = str(s.get("Id")).lower() == DEFAULT_SWITCH
        kind = "Internal, with NAT: Windows' Default Switch" if default else SWITCH_TYPES.get(str(s.get("Type")), str(s.get("Type")))
        rows.append([cell(str(s.get("Name")), str(s.get("Notes") or "") or None), kind, str(s.get("Adapter") or "–"),
                     "yes" if s.get("Shared") or default else "no", str(used.get(str(s.get("Name")), 0))])
    return {"title": "Virtual switches", "note": "Get-VMSwitch", "empty": "No virtual switches.",
            "columns": [{"title": "Switch"}, {"title": "Type"}, {"title": "Network adapter"}, {"title": "This PC on it"},
                        {"title": "VMs", "num": True}],
            "rows": rows}


def forms() -> list[dict]:
    """The changes, each a hook asked with the fields in the order of its arguments once the user has confirmed it
    (liminal-platform 0.6.0); turning off and restoring are confirmed twice (the accept fields, asked when the hook
    refuses without them), and a locked VM's shutdown once more when Hyper-V would ask."""
    vm = {"name": "name", "label": "VM", "type": "fixed"}
    vm_id = {"name": "vm_id", "label": "Its Id", "type": "fixed"}
    return [
        {"id": "start", "hook": "start_vm", "title": "Start a VM", "fields": [vm, vm_id],
         "confirm": {"title": "Start {name}?", "yes": "Start",
                     "words": "Hyper-V starts it: a VM that was off boots, a saved one goes on from where it was saved, a paused one resumes."}},
        {"id": "stop", "hook": "stop_vm", "title": "Shut down a VM",
         "fields": [vm, vm_id, {"name": "accept_force", "type": "accept", "title": "Shut it down anyway?", "yes": "Shut down anyway",
                                "words": "Hyper-V gives the programs in {name} five minutes to save their work, then shuts it down: "
                                         "what they have not saved by then is lost."}],
         "confirm": {"title": "Shut down {name}?", "yes": "Shut down",
                     "words": ("The system in the VM is asked to shut down, as from its own menu (Hyper-V's shutdown integration "
                               "service): its programs close as at any shutdown. Hyper-V waits until it is off.")}},
        {"id": "turn_off", "hook": "turn_off_vm", "title": "Turn off a VM",
         "fields": [vm, vm_id, {"name": "accept_turn_off", "type": "accept", "title": "Turn it off now?", "yes": "Turn off",
                                "words": "{name} stops at once, as if its power were cut."}],
         "confirm": {"title": "Turn off {name}?", "yes": "Turn off", "danger": True,
                     "words": ("Turning off cuts the VM's power: nothing in it is asked to close, and what it has not saved is "
                               "lost. Shut down asks it to close properly.")}},
        {"id": "save", "hook": "save_vm", "title": "Save a VM", "fields": [vm, vm_id],
         "confirm": {"title": "Save {name}?", "yes": "Save",
                     "words": ("Its memory is written to disk and it stops, holding no memory or processor while saved; Start goes "
                               "on from exactly there.")}},
        {"id": "checkpoint", "hook": "checkpoint_vm", "title": "Make a checkpoint",
         "fields": [vm, {"name": "title", "label": "The checkpoint's name", "type": "text", "placeholder": "before the update",
                         "note": f"one line, at most {TITLE_MAX} characters", "empty": "Hyper-V's own: the VM and the time"}, vm_id],
         "submit": "Review",
         "confirm": {"title": "Make a checkpoint of {name}?", "yes": "Make the checkpoint",
                     "words": ("The VM's disks are kept as they are now (and its memory too, for a standard checkpoint), to go "
                               "back to later; the VM goes on as it is. A production checkpoint, Windows' default, has the system "
                               "in the VM make its files consistent first.")}},
        {"id": "restore", "hook": "restore_checkpoint", "title": "Restore a checkpoint",
         "fields": [vm, {"name": "checkpoint", "label": "Checkpoint", "type": "fixed"},
                    {"name": "checkpoint_id", "label": "Its Id", "type": "fixed"},
                    {"name": "accept_restore", "type": "accept", "title": "Go back to it?", "yes": "Restore",
                     "words": "{name} goes back to {checkpoint}: everything since is gone, unless a checkpoint of it was made first."}],
         "confirm": {"title": "Restore {name} to {checkpoint}?", "yes": "Restore", "danger": True,
                     "words": ("Everything {name} did since that checkpoint is lost (a checkpoint made first keeps it); a running VM "
                               "is turned off before. It comes back off, or saved when the checkpoint holds its memory.")}},
    ]


MACHINE = HyperVPlugin()
