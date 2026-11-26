"""Hyper-V: the plugin over a stand-in for powershell.exe only (nothing of this PC read, nothing changed): the read's
recorded JSON (as Windows PowerShell 5.1's ConvertTo-Json gives the read script's object; DENIED is this PC's own read,
2026-11-08, its computer's name changed), the status the platform's page draws (valid, not valid and why, not for this
machine), the tables and their buttons, the forms matching the hooks' arguments, each change's script, the refusals the
page turns into a second confirmation, a denied change asked again through UAC, what was read kept, the command line."""
from __future__ import annotations

import copy
import inspect
import json
import pathlib
import re

import pytest

import plugin_platform_hyperv as hv
import plugin_platform_hyperv.__main__ as cli
from liminal_libs.machines.plugin import CommandError
from liminal_libs.machines.windows import ERROR_MARK, PowerShell, decoded
from plugin_platform_hyperv import MACHINE, HyperVPlugin, Refusal, scripts

UBUNTU = "6c0d6b2e-5b7a-4d0e-9a1e-2f8b3c4d5e6f"
WIN11 = "0f1e2d3c-4b5a-4968-8776-655443322110"
TEST = "a1b2c3d4-e5f6-4789-90ab-cdef01234567"
FRESH = "66666666-7777-4888-9999-000000000000"
UPDATE = "11111111-2222-4333-8444-555555555555"
GB = 2**30

FEATURES = [{"Name": "Microsoft-Hyper-V-All", "State": 1, "Title": "Hyper-V"},
            {"Name": "Microsoft-Hyper-V", "State": 1, "Title": "Hyper-V Platform"},
            {"Name": "Microsoft-Hyper-V-Tools-All", "State": 1, "Title": "Hyper-V Management Tools"},
            {"Name": "Microsoft-Hyper-V-Management-PowerShell", "State": 1, "Title": "Hyper-V Module for Windows PowerShell"},
            {"Name": "Microsoft-Hyper-V-Hypervisor", "State": 1, "Title": "Hyper-V Hypervisor"},
            {"Name": "Microsoft-Hyper-V-Services", "State": 1, "Title": "Hyper-V Services"},
            {"Name": "Microsoft-Hyper-V-Management-Clients", "State": 1, "Title": "Hyper-V GUI Management Tools"}]
WINDOWS = {"Caption": "Microsoft Windows 11 Pro", "Build": "26300", "Release": "26H2", "Revision": "9711", "Kind": "Client"}

# this PC's read (not elevated, not in Hyper-V Administrators): Hyper-V on, its cmdlets refusing
DENIED = {"Elevated": False, "Group": False, "Windows": WINDOWS, "Hypervisor": True, "Features": FEATURES, "FeaturesRead": True,
          "Module": True, "Service": {"Status": "Running", "StartType": "Automatic"},
          "Failed": ("You do not have the required permission to complete this task. Contact the administrator of the "
                     "authorization policy for the computer 'DESKTOP'."),
          "FailedType": "Microsoft.HyperV.PowerShell.VirtualizationException", "Host": None, "VMs": [], "Switches": [],
          "Checkpoints": []}

# the same PC as a member of Hyper-V Administrators: three VMs, two switches, two checkpoints
READABLE = {**DENIED, "Group": True, "Failed": None, "FailedType": None,
            "Host": {"Name": "DESKTOP", "Processors": 16, "Memory": 64 * GB, "VmPath": "C:\\ProgramData\\Microsoft\\Windows\\Hyper-V",
                     "DiskPath": "C:\\ProgramData\\Microsoft\\Windows\\Virtual Hard Disks", "EnhancedSession": True,
                     "NumaSpanning": True, "DefaultVersion": "12.0"},
            "VMs": [{"Id": UBUNTU, "Name": "Ubuntu 24.04", "State": "Running", "Status": "Operating normally", "Cpu": 3, "Processors": 4,
                     "Assigned": 4 * GB, "Demand": 2 * GB, "Startup": 2 * GB, "Dynamic": True, "Minimum": GB // 2, "Maximum": 8 * GB,
                     "Uptime": 7380, "Generation": 2, "Version": "12.0", "CheckpointType": "Production",
                     "Heartbeat": "OkApplicationsUnknown", "Notes": "", "Parent": "before the update",
                     "Networks": "Default Switch|172.20.1.5,fe80::215:5dff:fe01:203"},
                    {"Id": WIN11, "Name": "Windows 11 dev", "State": "Off", "Status": "Operating normally", "Cpu": 0, "Processors": 2,
                     "Assigned": 0, "Demand": 0, "Startup": 8 * GB, "Dynamic": False, "Minimum": GB // 2, "Maximum": 1024 * GB,
                     "Uptime": 0, "Generation": 2, "Version": "12.0", "CheckpointType": "Standard", "Heartbeat": "", "Notes": "",
                     "Parent": "", "Networks": "External|"},
                    {"Id": TEST, "Name": "Test", "State": "Paused", "Status": "Operating normally", "Cpu": 0, "Processors": 1,
                     "Assigned": GB, "Demand": GB, "Startup": GB, "Dynamic": False, "Minimum": GB // 2, "Maximum": 1024 * GB,
                     "Uptime": 65, "Generation": 1, "Version": "9.0", "CheckpointType": "Disabled", "Heartbeat": "", "Notes": "",
                     "Parent": "", "Networks": ""}],
            "Switches": [{"Id": hv.DEFAULT_SWITCH, "Name": "Default Switch", "Type": "Internal", "Adapter": "", "Shared": True, "Notes": ""},
                         {"Id": "9d7f3e21-0c4b-4a59-8e6d-1b2c3d4e5f60", "Name": "External", "Type": "External",
                          "Adapter": "Intel(R) Ethernet Controller I225-V", "Shared": True, "Notes": ""}],
            "Checkpoints": [{"Id": FRESH, "VmId": UBUNTU, "VmName": "Ubuntu 24.04", "Name": "fresh install", "Type": "Standard",
                             "Created": "2026-10-01T09:00:00Z", "Parent": ""},
                            {"Id": UPDATE, "VmId": UBUNTU, "VmName": "Ubuntu 24.04", "Name": "before the update", "Type": "Standard",
                             "Created": "2026-11-07T18:30:00Z", "Parent": "fresh install"}]}

HYPERV_DENIAL = ("You do not have the required permission to complete this task. Contact the administrator of the "
                 "authorization policy for the computer 'DESKTOP'.")


class FakeHyperV:
    """powershell.exe as the plugin uses it: the read answered with a recorded reading, each change script kept and
    applied to the VMs held. `denied`: every change refused as Hyper-V refuses one; `asks`: Stop-VM asks first (a locked
    VM), which a windowless PowerShell cannot answer."""

    def __init__(self, reading=None, denied=False, asks=False):
        self.reading = copy.deepcopy(READABLE if reading is None else reading)
        self.denied, self.asks = denied, asks
        self.scripts: list[str] = []

    @property
    def reads(self) -> int:
        return sum(1 for s in self.scripts if scripts.READ_MARK in s)

    @property
    def changes(self) -> list[str]:
        return [s for s in self.scripts if scripts.READ_MARK not in s]

    def vm(self, vm_id: str) -> dict:
        return next(v for v in self.reading["VMs"] if v["Id"] == vm_id)

    def __call__(self, args, timeout):
        s = decoded(args[-1])
        self.scripts.append(s)
        if scripts.READ_MARK in s:
            return 0, json.dumps(self.reading) + "\r\n", ""
        if self.denied:
            return 1, ERROR_MARK + HYPERV_DENIAL + "\r\n", ""
        vm = self.vm(re.search(r"Get-VM -Id '([^']+)'", s).group(1))
        if "Restore-VMSnapshot" in s:
            vm["State"] = "Off"
        elif "Start-VM -VM $vm" in s or "Resume-VM -VM $vm" in s:
            vm["State"] = "Running"
        elif "Stop-VM -VM $vm -TurnOff" in s:
            vm["State"] = "Off"
        elif "Stop-VM -VM $vm" in s:
            if self.asks and "-Force" not in s:
                return 0, scripts.ASKED + "Windows PowerShell is in NonInteractive mode. Read and Prompt functionality is not available.\r\n", ""
            vm["State"] = "Off"
        elif "Save-VM -VM $vm" in s:
            vm["State"] = "Saved"
        elif "Checkpoint-VM -VM $vm" in s:
            named = re.search(r"-SnapshotName '((?:[^']|'')*)'", s)
            title = named.group(1).replace("''", "'") if named else f"{vm['Name']} - (11/8/2026 - 2:00:00 PM)"
            return 0, scripts.RESULT + title + "\r\n", ""
        return 0, "", ""


def plugin(fake=None, env=None, system="win32", clock=None):
    fake = fake if fake is not None else FakeHyperV()
    return HyperVPlugin(PowerShell(runner=fake, env=env or {}), system=system, env=env or {}, clock=clock), fake


def table(st: dict, title: str) -> dict:
    return next(t for t in st["tables"] if t["title"] == title)


@pytest.fixture(autouse=True)
def from_its_page():
    """Each status here is the one its page draws: asked as its page (asking.PAGE), as liminal-platform 0.42.2 names
    it (0.2.5: a status that names no one is not its page's). Who else asks, and what they get: test_who_asks.py."""
    with hv.as_its_page():
        yield


# -- what it is ----------------------------------------------------------------------------------------------------------
def test_the_plugin_is_a_machine_plugin_with_its_changes_as_hooks():
    assert MACHINE.name == "hyperv" and MACHINE.title == "Hyper-V" and MACHINE.KIND == "machine" and MACHINE.SYSTEM == "platform"
    assert MACHINE.ICON == "hyperv" and MACHINE.STEPS == () and MACHINE.api == "2.2" and hv.__version__ == "0.3.0"
    p, fake = plugin()
    hooks = p.interface()["hooks"]
    for hook in ("present", "status", "vms", "switches", "checkpoints", "start_vm", "stop_vm", "turn_off_vm", "save_vm",
                 "checkpoint_vm", "restore_checkpoint"):
        assert hook in hooks
    assert "setup" not in hooks and "run" not in hooks and fake.scripts == []  # nothing asked by enumerating it


def test_it_needs_the_library_that_names_who_asks():
    """0.2.5 (the user, 2026-12-01: "Raise floor to 1.66.0"): liminal-libs 1.66.0's apps/asking.py names who asks a
    hook, which tells its page's status from any other's: pyproject's floor."""
    pyproject = (pathlib.Path(hv.__file__).resolve().parents[2] / "pyproject.toml").read_text(encoding="utf-8")
    assert 'dependencies = ["liminal-libs>=1.66.0"]' in pyproject


def test_each_form_gives_its_hooks_arguments_in_order():
    p, _ = plugin()
    for f in hv.forms():
        assert f["hook"] in p.interface()["hooks"]
        params = list(inspect.signature(getattr(p, f["hook"])).parameters)
        assert [x["name"] for x in f["fields"]] == params[:len(f["fields"])], f["id"]
    accepts = {x["name"] for f in hv.forms() for x in f["fields"] if x["type"] == "accept"}
    assert accepts == {"accept_force", "accept_turn_off", "accept_restore"}
    danger = {f["id"] for f in hv.forms() if f["confirm"].get("danger")}
    assert danger == {"turn_off", "restore"}


# -- the status ----------------------------------------------------------------------------------------------------------
def test_a_readable_hyperv_is_valid_with_its_vms_checkpoints_and_switches():
    p, fake = plugin()
    st = p.status()
    assert st["present"] is True and st["valid"] is True and st["why"] == "" and "problem" not in st
    assert st["summary"] == "3 VMs, 1 running · 2 switches · 2 checkpoints"
    assert st["windows"] == "Windows 11 Pro 26H2 (build 26300.9711)" and st["hyperV"] == "on" and st["hypervisor"] == "running"
    assert st["vmms"] == "running (starts with Windows)" and st["rights"] == "a member of Hyper-V Administrators"
    assert st["host"] == "DESKTOP" and st["processors"] == "16 logical" and st["memory"] == "64.0 GB" and st["newVmVersion"] == "12.0"
    assert st["vms"] == "3: 1 off, 1 paused, 1 running" and st["checkpoints"] == "2"
    vms = table(st, "Virtual machines")
    assert [c["title"] for c in vms["columns"]][:6] == ["VM", "State", "CPU", "Memory", "Uptime", "Generation"]
    rows = {r[0]["text"] if isinstance(r[0], dict) else r[0]: r for r in vms["rows"]}
    ubuntu, win11, test = rows["Ubuntu 24.04"], rows["Windows 11 dev"], rows["Test"]
    assert ubuntu[0]["sub"] == "version 12.0 · Default Switch 172.20.1.5 · 2 checkpoints"
    assert ubuntu[1] == {"text": "Running", "sub": "Operating normally"} and ubuntu[2] == {"text": "3%", "sub": "4 virtual processors"}
    assert ubuntu[3] == {"text": "4.0 GB", "sub": "dynamic, 512 MB to 8.0 GB"} and ubuntu[4] == "2 h 03 min" and ubuntu[5] == "2"
    # the changes each state allows: a running VM shuts down, turns off, is saved, checkpointed
    assert [b["form"] if b else "" for b in ubuntu[6:]] == ["stop", "turn_off", "save", "checkpoint"]
    assert ubuntu[6] == {"form": "stop", "title": "Shut down", "values": {"name": "Ubuntu 24.04", "vm_id": UBUNTU},
                         "label": "Shut down Ubuntu 24.04"}
    assert [b["form"] if b else "" for b in win11[6:]] == ["start", "", "", "checkpoint"] and win11[3]["sub"] == "8.0 GB, static"
    assert win11[0]["sub"] == "version 12.0 · External · 0 checkpoints" and win11[4] == "–"
    assert [b["title"] if b else "" for b in test[6:]] == ["Resume", "Turn off", "Save", ""]  # its checkpoints are turned off
    cps = table(st, "Checkpoints")
    assert [r[1]["text"] if isinstance(r[1], dict) else r[1] for r in cps["rows"]] == ["fresh install", "before the update"]
    assert cps["rows"][1][1]["sub"] == "the VM's state now goes on from it" and cps["rows"][1][4] == "fresh install"
    assert cps["rows"][1][5]["values"] == {"name": "Ubuntu 24.04", "checkpoint": "before the update", "checkpoint_id": UPDATE}
    switches = table(st, "Virtual switches")
    assert switches["rows"][0][:2] == ["Default Switch", "Internal, with NAT: Windows' Default Switch"] and switches["rows"][0][4] == "1"
    assert switches["rows"][1][1].startswith("External: ") and switches["rows"][1][2] == "Intel(R) Ethernet Controller I225-V"
    assert {f["id"] for f in st["forms"]} == {"start", "stop", "turn_off", "save", "checkpoint", "restore"}
    assert fake.reads == 1  # one read for all of it


def test_denied_it_says_so_and_is_not_valid_until_the_platform_has_the_rights():
    p, fake = plugin(FakeHyperV(DENIED))
    st = p.status()
    assert st["present"] is True and st["valid"] is False and "tables" not in st and "forms" not in st
    assert st["why"].startswith("Hyper-V answers administrators and Hyper-V Administrators only, and the platform is neither: run "
                                "the platform as administrator, or join Hyper-V Administrators")
    assert "Add-LocalGroupMember -SID S-1-5-32-578" in st["why"]
    assert st["summary"] == "not readable here: Hyper-V answers administrators and Hyper-V Administrators only"
    assert st["rights"] == "neither administrator nor a member of Hyper-V Administrators" and st["hyperV"] == "on"
    assert "readFailed" not in st and p.present() is True
    with pytest.raises(CommandError) as e:  # a change is not even tried: what it would change cannot be read
        p.start_vm("Ubuntu 24.04")
    assert e.value.denied and "Hyper-V Administrators" in str(e.value) and fake.changes == []
    with pytest.raises(CommandError):
        p.vms()


def test_off_absent_or_unreadable_hyperv_is_not_present():
    off = copy.deepcopy(DENIED)
    off["Features"] = [{**f, "State": 2} for f in FEATURES]
    off.update(Module=False, Service=None, Failed=None)
    p, _ = plugin(FakeHyperV(off))
    st = p.status()
    assert st["present"] is False and st["valid"] is False and st["why"].startswith("Hyper-V is off: Windows Features")
    assert st["summary"] == "Hyper-V is off" and st["hyperV"] == "off" and p.present() is False
    home = {**off, "Features": []}  # Windows Home: no Hyper-V feature at all
    assert plugin(FakeHyperV(home))[0].status()["why"] == (  # Microsoft's requirements page's editions (0.3.0)
        "this edition of Windows has no Hyper-V (Windows Home): Pro and Enterprise have it")
    stopped = {**READABLE, "Service": {"Status": "Stopped", "StartType": "Automatic"}}
    assert "(vmms) is stopped" in plugin(FakeHyperV(stopped))[0].status()["why"]
    no_module = {**READABLE, "Module": False}
    assert "PowerShell module is not installed" in plugin(FakeHyperV(no_module))[0].status()["why"]
    no_hypervisor = {**READABLE, "Hypervisor": False}
    st = plugin(FakeHyperV(no_hypervisor))[0].status()
    assert st["valid"] is True and "hypervisorlaunchtype auto" in st["problem"]

    def broken(args, timeout):
        return 1, ERROR_MARK + "The term 'Get-CimInstance' is not recognized\r\n", ""
    st = plugin(broken)[0].status()
    assert st["valid"] is False and st["why"].startswith("Hyper-V could not be read: The term")


def test_on_linux_or_macos_it_is_not_for_this_machine_and_asks_nothing():
    for system, name in (("linux", "Linux"), ("darwin", "macOS")):
        p, fake = plugin(system=system)
        st = p.status()
        assert st["applies"] is False and st["valid"] is False and st["summary"] == "not for this machine"
        assert st["why"] == f"Hyper-V is Windows' own, and this machine runs {name}" and not p.present()
        with pytest.raises(CommandError):
            p.start_vm("Ubuntu 24.04")
        assert fake.scripts == []


def test_what_was_read_is_kept_a_while_and_read_again_after_a_change():
    now = [100.0]
    p, fake = plugin(clock=lambda: now[0])
    p.status()
    p.present()
    p.status()
    assert fake.reads == 1
    now[0] += hv.READ_S + 1
    p.status()
    assert fake.reads == 2
    p.save_vm("Ubuntu 24.04")  # reads again (fresh) to check, then changes, then forgets
    assert fake.reads == 3
    assert {"text": "Saved", "sub": "Operating normally"} in [r[1] for r in table(p.status(), "Virtual machines")["rows"]]
    assert fake.reads == 4
    copy_of = p.with_(order=p.order)  # the registry's copy shares what was read
    copy_of.status()
    assert fake.reads == 4


# -- the changes ---------------------------------------------------------------------------------------------------------
def test_start_shut_down_save_and_resume_by_name_or_id():
    p, fake = plugin()
    answer = p.start_vm("Windows 11 dev", WIN11)
    assert answer == {"said": "Windows 11 dev started", "lines": [], "ok": True}
    script = fake.changes[-1]
    assert f"$vm = Get-VM -Id '{WIN11}' -ErrorAction Stop" in script and "Start-VM -VM $vm -Confirm:$false" in script
    assert "$ConfirmPreference = 'None'" in script and "Import-Module -Name Hyper-V" in script
    assert p.start_vm(TEST)["said"] == "Test resumed" and "Resume-VM -VM $vm" in fake.changes[-1]  # an Id alone; paused: resumed
    assert p.stop_vm("ubuntu 24.04")["said"] == "Ubuntu 24.04 shut down"  # a name in another case, when only one matches
    assert "Stop-VM -VM $vm -Confirm:$false -ErrorAction Stop" in fake.changes[-1] and "-Force" not in fake.changes[-1]
    assert p.save_vm("Test")["said"].startswith("Test saved") and "Save-VM -VM $vm -Confirm:$false" in fake.changes[-1]
    with pytest.raises(ValueError, match="is off: a running VM shuts down"):
        p.stop_vm("Ubuntu 24.04")  # read again: it is off now
    with pytest.raises(ValueError, match="is running: a VM that is off, saved or paused starts"):
        p.start_vm("Windows 11 dev")


def test_a_locked_vm_is_shut_down_only_once_hyper_vs_question_is_answered():
    p, fake = plugin(FakeHyperV(asks=True))
    with pytest.raises(Refusal) as e:
        p.stop_vm("Ubuntu 24.04", UBUNTU)
    assert e.value.accept == "accept_force" and "Hyper-V asks first" in str(e.value) and "Nothing was changed" in str(e.value)
    assert fake.vm(UBUNTU)["State"] == "Running"
    answer = p.stop_vm("Ubuntu 24.04", UBUNTU, True)
    assert "Stop-VM -VM $vm -Force -Confirm:$false" in fake.changes[-1] and answer["said"].startswith("Ubuntu 24.04 shut down (forced")


def test_turning_off_and_restoring_are_confirmed_twice():
    p, fake = plugin()
    with pytest.raises(Refusal) as e:
        p.turn_off_vm("Ubuntu 24.04", UBUNTU)
    assert e.value.accept == "accept_turn_off" and fake.changes == []  # refused before anything was asked of Hyper-V
    assert isinstance(e.value, ValueError)  # the platform's page answers a ValueError with `accept` by asking again
    assert p.turn_off_vm("Ubuntu 24.04", UBUNTU, True)["said"] == "Ubuntu 24.04 turned off"
    assert "Stop-VM -VM $vm -TurnOff -Force -Confirm:$false" in fake.changes[-1]
    fake.vm(UBUNTU)["State"] = "Running"
    with pytest.raises(Refusal) as e:
        p.restore_checkpoint("Ubuntu 24.04", "fresh install", FRESH)
    assert e.value.accept == "accept_restore" and "it is turned off first" in str(e.value) and len(fake.changes) == 1
    assert p.restore_checkpoint("Ubuntu 24.04", "fresh install", FRESH, True)["said"] == "Ubuntu 24.04 restored to fresh install"
    script = fake.changes[-1]
    assert f"$vm = Get-VM -Id '{UBUNTU}'" in script and f"[string]$_.Id -eq '{FRESH}'" in script
    assert script.index("Stop-VM -VM $vm -TurnOff -Force") < script.index("Restore-VMSnapshot -VMSnapshot $s[0] -Confirm:$false")
    # by its VM's name and its own, and asked through the platform's ask (as the page does)
    assert p.ask("restore_checkpoint", "Ubuntu 24.04", "before the update", None, True)["said"].endswith("to before the update")
    with pytest.raises(ValueError, match="no checkpoint named nope"):
        p.restore_checkpoint("Ubuntu 24.04", "nope", None, True)
    with pytest.raises(ValueError, match="is Ubuntu 24.04's fresh install now"):
        p.restore_checkpoint("Ubuntu 24.04", "renamed", FRESH, True)


def test_a_checkpoint_is_named_as_asked_or_by_hyper_v():
    p, fake = plugin()
    answer = p.checkpoint_vm("Ubuntu 24.04", "Sam's 'before' copy; Remove-VM *", UBUNTU)
    assert answer["said"] == "a checkpoint of Ubuntu 24.04 made: Sam's 'before' copy; Remove-VM *" and answer["lines"] == ["its type: Production"]
    assert "-SnapshotName 'Sam''s ''before'' copy; Remove-VM *' -Passthru" in fake.changes[-1]  # quoted for PowerShell, never run as code
    assert p.checkpoint_vm("Windows 11 dev")["said"] == "a checkpoint of Windows 11 dev made: Windows 11 dev - (11/8/2026 - 2:00:00 PM)"
    assert "-SnapshotName" not in fake.changes[-1]
    with pytest.raises(ValueError, match="checkpoints are turned off for Test"):
        p.checkpoint_vm("Test")
    with pytest.raises(ValueError, match="one line of at most 100"):
        p.checkpoint_vm("Ubuntu 24.04", "x" * 101)
    with pytest.raises(ValueError, match="one line"):
        p.checkpoint_vm("Ubuntu 24.04", "two\nlines")


def test_a_vm_is_named_unambiguously():
    twins = copy.deepcopy(READABLE)
    twins["VMs"].append({**twins["VMs"][1], "Id": "12345678-90ab-4cde-8f01-23456789abcd"})
    p, fake = plugin(FakeHyperV(twins))
    with pytest.raises(ValueError, match="2 VMs are named Windows 11 dev: name one by its Id"):
        p.start_vm("Windows 11 dev")
    assert p.start_vm("Windows 11 dev", "12345678-90ab-4cde-8f01-23456789abcd")["said"] == "Windows 11 dev started"
    with pytest.raises(ValueError, match="is named Windows 11 dev now, not Old name"):
        p.start_vm("Old name", WIN11)
    with pytest.raises(ValueError, match="no VM has the Id"):
        p.start_vm("", "00000000-0000-4000-8000-000000000000")
    with pytest.raises(ValueError, match="no VM is named Nope: Test, Ubuntu 24.04, Windows 11 dev"):
        p.start_vm("Nope")
    with pytest.raises(ValueError, match="not a VM's Id"):
        p.start_vm("Test", "'; Remove-VM *")
    assert all("Remove-VM" not in s for s in fake.scripts)


def test_a_denied_change_says_how_to_have_the_rights_or_asks_windows_when_told_to():
    p, fake = plugin(FakeHyperV(denied=True))
    with pytest.raises(CommandError) as e:
        p.start_vm("Windows 11 dev")
    assert e.value.denied and "this needs Hyper-V's rights: run the platform as administrator" in str(e.value)
    assert "LIMINAL_ELEVATE=prompt" in str(e.value) and "required permission" in str(e.value)
    p, fake = plugin(FakeHyperV(denied=True), env={"LIMINAL_ELEVATE": "prompt"})
    elevated = []
    p.ps.run_elevated = lambda script, timeout=600.0: elevated.append((script, timeout)) or ""  # Windows' prompt, stood in for
    assert p.start_vm("Windows 11 dev")["said"] == "Windows 11 dev started"
    assert len(elevated) == 1 and "Start-VM -VM $vm" in elevated[0][0] and elevated[0][1] >= 600.0
    assert p.status()["aChangeDenied"] == "is asked again through Windows' prompt (UAC)"


def test_the_read_hooks_give_what_hyper_v_holds():
    p, _ = plugin()
    vms = {v["name"]: v for v in p.vms()}
    assert vms["Ubuntu 24.04"]["networks"] == ["Default Switch 172.20.1.5"] and vms["Ubuntu 24.04"]["generation"] == 2
    assert [s["name"] for s in p.switches()] == ["Default Switch", "External"]
    assert {c["id"] for c in p.checkpoints()} == {FRESH, UPDATE}


def test_the_read_script_asks_for_the_rights_before_hyper_v():
    s = scripts.READ
    assert s.index("IsInRole") < s.index("Win32_OptionalFeature") < s.index("Get-Service -Name vmms") < s.index("Get-VMHost")
    assert "S-1-5-32-578" in s and "$svc.Status.ToString() -eq 'Running'" in s  # Hyper-V asked only once its service runs
    assert "ToUniversalTime().ToString('s')" in s and "$vm.State.ToString()" in s  # a date and an enum as strings (PowerShell 5.1)
    assert s.index("Get-VMSnapshot") > s.index("if ($all.Count)")


# -- the command line ----------------------------------------------------------------------------------------------------
def test_the_command_line_drives_the_same_hooks():
    p, fake = plugin()
    said, told = [], []
    assert cli.main(["status"], plugin=p, out=said.append, err=told.append) == 0
    assert json.loads(said[-1])["valid"] is True
    assert cli.main(["vms"], plugin=p, out=said.append, err=told.append) == 0 and len(json.loads(said[-1])) == 3
    assert cli.main(["turn-off", "Ubuntu 24.04"], plugin=p, out=said.append, err=told.append) == 1
    assert told[-1].startswith("refused: Ubuntu 24.04 was not turned off yet") and told[-1].endswith("(--accept turns it off)")
    assert cli.main(["turn-off", "Ubuntu 24.04", "--accept"], plugin=p, out=said.append, err=told.append) == 0
    assert said[-1] == "Ubuntu 24.04 turned off"
    assert cli.main(["checkpoint", "Ubuntu 24.04", "nightly"], plugin=p, out=said.append, err=told.append) == 0
    assert said[-2] == "a checkpoint of Ubuntu 24.04 made: nightly"
    assert cli.main(["restore", "Ubuntu 24.04", "fresh install", "--id", FRESH, "--accept"], plugin=p, out=said.append, err=told.append) == 0
    assert cli.main(["start", "Nope"], plugin=p, out=said.append, err=told.append) == 1 and told[-1].startswith("refused: no VM is named")
    denied, _ = plugin(FakeHyperV(DENIED))
    assert cli.main(["vms"], plugin=denied, out=said.append, err=told.append) == 1 and told[-1].startswith("failed: Hyper-V answers")
    assert cli.main(["status"], plugin=plugin(system="linux")[0], out=said.append, err=told.append) == 1
