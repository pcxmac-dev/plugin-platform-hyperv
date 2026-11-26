"""What the plugin needs of a machine (0.2.6: NEEDS, the needs plan's rows, liminal-libs 1.103.0): Microsoft's "System
Requirements for Hyper-V on Windows and Windows Server" as rows (Windows; an edition whose Windows Features list Hyper-V;
a 64-bit processor with VM Monitor Mode extensions and SLAT, virtualization on in the firmware, hardware DEP; 4 GB),
each required, and Windows' hypervisor running for its machines, a part. Its base's NEEDS is read through getattr alone
(by ast here: a plain MachinePlugin.NEEDS would fail to load on a library before 1.103.0), and its own not_for_here()
says the same off Windows. Judged against the library's recorded machines once it has them; nothing of this machine is
read."""
from __future__ import annotations

import ast
import inspect

import pytest

import plugin_platform_hyperv as module
from plugin_platform_hyperv import HyperVPlugin
from test_plugin import plugin

ROWS = [("kernel", "windows", "required"), ("windows.feature", "Microsoft-Hyper-V", "required"),
        ("architecture", "x86-64|arm64", "required"), ("virtualization", "extensions", "required"),
        ("virtualization", "slat", "required"), ("virtualization", "firmware", "required"), ("cpu", "nx", "required"),
        ("memory", ">= 4 GiB", "required"), ("virtualization", "hypervisor", "part")]


def test_the_bases_needs_are_read_through_getattr_alone():
    tree = ast.parse(inspect.getsource(module))
    assert [n for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr == "NEEDS"] == []
    read = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "getattr"
            and len(n.args) == 3 and isinstance(n.args[1], ast.Constant) and n.args[1].value == "NEEDS"]
    assert len(read) == 1 and read[0].args[0].id == "MachinePlugin"
    assert isinstance(read[0].args[2], ast.Tuple) and not read[0].args[2].elts
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.AnnAssign) and getattr(n.target, "id", "") == "NEEDS"]


def test_its_rows_microsofts_requirements():
    rows = HyperVPlugin.NEEDS
    assert [(r[0], r[1], r[2]) for r in rows] == ROWS
    assert all(len(r) == 4 and all(isinstance(x, str) and x for x in r) for r in rows)
    words = {(r[0], r[1]): r[3] for r in rows}
    assert words[("windows.feature", "Microsoft-Hyper-V")] == (
        "an edition whose Windows Features list Hyper-V (Pro and Enterprise do; Home does not)")  # M11
    assert words[("kernel", "windows")] == "Hyper-V is Windows' own"


def test_its_own_words_off_windows_agree_with_its_kernel_row():
    assert plugin(system="win32")[0].not_for_here() == ""
    said = plugin(system="linux")[0].not_for_here()
    assert said == "Hyper-V is Windows' own, and this machine runs Linux"
    assert said.startswith(dict(((r[0], r[3]) for r in HyperVPlugin.NEEDS))["kernel"])


def test_the_librarys_own_check_of_them():
    needs = pytest.importorskip("liminal_libs.needs", reason="the library has no needs module yet (1.103.0)")
    assert needs.says(HyperVPlugin) and needs.problems(HyperVPlugin) == [] and needs.problems(module.MACHINE) == []


def judged(name, **kw):
    needs = pytest.importorskip("liminal_libs.needs", reason="the library has no needs module yet (1.103.0)")
    machines = pytest.importorskip("liminal_libs.needs_machines")
    a = needs.judge(needs.declared(HyperVPlugin), machines.facts_of(name), **kw)
    return a, {(r["attribute"], r["value"]): r["state"] for r in a["rows"] if r["attribute"]}


def test_this_pc_and_the_machines_where_it_runs():
    for name in ("this-pc", "windows-containers-on"):
        a, states = judged(name)
        assert a["met"] is True and set(states.values()) == {"met"}, name


def test_hyper_v_off_or_the_firmware_off_is_red_what_turns_it_on_said():
    a, states = judged("windows-hyperv-off")
    assert (a["met"], a["sort"]) == (False, "moment")
    assert states[("windows.feature", "Microsoft-Hyper-V")] == "unmet"
    assert states[("virtualization", "hypervisor")] == "unmet"  # a part: said beside
    how = {r["attribute"]: r["how"] for r in a["rows"] if r["state"] == "unmet" and r["strength"] == "required"}
    assert "Windows Features" in how["windows.feature"]
    a, states = judged("windows-firmware-off")
    assert (a["met"], a["sort"]) == (False, "moment") and states[("virtualization", "firmware")] == "unmet"


def test_windows_home_never_can_shaded():
    a, states = judged("windows-11-home")
    assert (a["met"], a["sort"]) == (False, "machine")
    assert "Pro and Enterprise do; Home does not" in a["why"]


def test_what_cannot_be_read_never_hides_it():
    a, states = judged("windows-server-hyperv")  # its Hyper-V a role, the client feature not listed
    assert a["met"] is None and states[("windows.feature", "Microsoft-Hyper-V")] == "unknown"
    a, states = judged("windows-vm-nested-hyperv-on")  # a VM's processor flags are its host's
    assert a["met"] is None and states[("virtualization", "extensions")] == "unknown"
    a, states = judged("windows-vm-no-nesting")
    assert (a["met"], a["sort"]) == (False, "moment")  # Hyper-V off inside it; the flags unknown, said
    assert states[("virtualization", "slat")] == "unknown"
    a, states = judged("windows-arm-hyperv-off")  # arm64 is 64-bit; its flags never seen read right
    assert states[("architecture", "x86-64|arm64")] == "met" and states[("virtualization", "extensions")] == "unknown"
    assert (a["met"], a["sort"]) == (False, "moment")  # Hyper-V off


def test_not_for_a_linux():
    machines = pytest.importorskip("liminal_libs.needs_machines")
    own = plugin(system="linux")[0].not_for_here()
    for name in machines.LINUX:
        a, states = judged(name, own=own)
        assert (a["met"], a["sort"]) == (False, "machine"), name
        assert states[("kernel", "windows")] == "unmet" and states[("windows.feature", "Microsoft-Hyper-V")] == "na"
