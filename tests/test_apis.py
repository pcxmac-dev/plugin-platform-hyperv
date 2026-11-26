"""What the plugin attaches to (plugin API 2.2; the user, 2026-11-11: "each plugin should reflect the the API its attached
to, and present links that provide documentation"): its cards are sound; they name every cmdlet the plugin runs (read
from the scripts the stand-in powershell.exe is given, the read and each change) and none it does not; its facts ask
nothing; and, with LIMINAL_VENDOR_PAGES=1 alone, every address on them answers (the only test here that reaches the
network)."""
from __future__ import annotations

import os
import re

import pytest

import plugin_platform_hyperv as hv
from liminal_libs.sources import apis as A
from liminal_libs.sources.conformance import problems
from plugin_platform_hyperv import apis as cards
from test_plugin import DENIED, FRESH, TEST, UBUNTU, WIN11, FakeHyperV, plugin

CMDLET = re.compile(r"(?<![-\w])[A-Z][a-z]+-[A-Z][A-Za-z]+(?![-\w])")  # Verb-Noun (not Microsoft-Hyper-V, a feature)
PLUMBING = {"ForEach-Object", "Where-Object", "Write-Output", "Select-Object"}  # PowerShell's own, no API's


def card(name: str) -> A.Api:
    return next(a for a in hv.MACHINE.apis if a.name == name)


def flows():
    """The plugin reading Hyper-V and making every change it makes, against the stand-in: each script, as given."""
    p, fake = plugin()
    p.status()
    p.start_vm("Windows 11 dev", WIN11)
    p.start_vm(TEST)  # paused: resumed
    p.save_vm("Test")
    p.stop_vm("Ubuntu 24.04", UBUNTU)
    p.start_vm("Ubuntu 24.04", UBUNTU)
    p.turn_off_vm("Ubuntu 24.04", UBUNTU, True)
    p.checkpoint_vm("Ubuntu 24.04", "before", UBUNTU)
    p.restore_checkpoint("Ubuntu 24.04", "fresh install", FRESH, True)
    return p, fake


def test_its_cards_are_sound_and_written_for_plugin_api_2_2():
    p = hv.MACHINE
    assert p.api == "2.2" and problems(p) == [] and A.problems(p.apis) == []
    assert [a.name for a in p.apis] == [cards.MODULE, cards.WINDOWS]
    for a in p.apis:
        assert a.verified == "2026-11-11" and a.docs.startswith("https://learn.microsoft.com/") and a.used and a.covered
        assert all(c.area in {x.name for x in a.areas} for c in a.calls), a.name
        assert len(a.areas) > len(a.covered) and len(a.calls) > len(a.used)  # more of the API than the plugin uses


def test_the_requirements_page_its_needs_are_written_from_is_on_its_cards():
    """0.3.0: Microsoft's "System Requirements for Hyper-V on Windows and Windows Server", read 2026-11-26, linked on
    both cards and an area of Windows' card covered by NEEDS, saying what the page said that day."""
    url = "https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/host-hardware-requirements"
    assert cards.REQUIREMENTS == url and cards.REQUIREMENTS_VERIFIED == "2026-11-26"
    assert cards.REQUIREMENTS_TITLE == "System Requirements for Hyper-V on Windows and Windows Server"
    for name in (cards.MODULE, cards.WINDOWS):
        assert [(k.title, k.kind) for k in card(name).links if k.url == url] == [(cards.REQUIREMENTS_TITLE, "guide")], name
    area = next(a for a in card(cards.WINDOWS).areas if a.docs == url)
    assert area.name == "Hardware and edition requirements" and area.covered.startswith("the plugin's needs (NEEDS)")
    said = area.covered
    assert "read on Microsoft Learn on 2026-11-26" in said
    for words in ("Professional or Enterprise", "64-bit processor", "SLAT", "VM Monitor Mode extensions", "4 GB",
                  "BIOS or UEFI", "DEP"):
        assert words in said, words
    rows = {(r[0], r[1]) for r in hv.HyperVPlugin.NEEDS}  # each requirement the page names is a row
    assert {("windows.feature", "Microsoft-Hyper-V"), ("architecture", "x86-64|arm64"), ("virtualization", "slat"),
            ("virtualization", "extensions"), ("memory", ">= 4 GiB"), ("virtualization", "firmware"),
            ("cpu", "nx")} <= rows


def test_the_cards_name_every_cmdlet_the_plugin_runs_and_no_other():
    p, fake = flows()
    ran = set(CMDLET.findall("\n".join(fake.scripts))) - PLUMBING
    module = {c.name for c in card(cards.MODULE).used}
    windows = {c.name.split()[0] for c in card(cards.WINDOWS).used}
    assert ran == module | windows, ran ^ (module | windows)
    assert module == {c for c in ran if "-VM" in c}  # Hyper-V's own cmdlets: Verb-VM…
    text = "\n".join(fake.scripts)
    for c in card(cards.WINDOWS).used:  # each as the read script writes it
        assert c.name in text, c.name
    classes = set(re.findall(r"Get-CimInstance -ClassName (\w+)", text))
    assert {f"Get-CimInstance -ClassName {k}" for k in classes} <= {c.name for c in card(cards.WINDOWS).used}
    assert {c.name for c in card(cards.MODULE).used if c.writes} == {"Start-VM", "Resume-VM", "Stop-VM", "Save-VM",
                                                                      "Checkpoint-VM", "Restore-VMSnapshot"}
    assert not any(c.costs for a in hv.MACHINE.apis for c in a.calls)


def test_its_facts_say_what_it_learned_and_ask_nothing():
    assert hv.HyperVPlugin(system="win32").api_facts() == {}  # nothing read yet: nothing asked
    p, fake = plugin()
    p.status()
    before = len(fake.scripts)
    facts = A.facts_of(p)
    assert len(fake.scripts) == before  # asked nothing to answer
    assert facts[cards.MODULE]["Host"] == "DESKTOP" and facts[cards.MODULE]["A new VM's version"] == "12.0"
    assert facts[cards.MODULE]["Read"].endswith(": 3 VMs, 2 switches, 2 checkpoints")
    assert facts[cards.WINDOWS]["Hyper-V"] == "on" and facts[cards.WINDOWS]["vmms"] == "running, automatic"
    assert facts[cards.WINDOWS]["Rights"] == "a member of Hyper-V Administrators"
    denied, _ = plugin(FakeHyperV(DENIED))
    denied.status()
    assert A.facts_of(denied)[cards.MODULE]["Refused"].startswith("for want of rights: You do not have the required permission")


@pytest.mark.skipif(os.environ.get("LIMINAL_VENDOR_PAGES") != "1", reason="reaches the makers' pages: LIMINAL_VENDOR_PAGES=1")
def test_every_address_on_its_cards_answers(monkeypatch):
    monkeypatch.undo()  # this test alone reaches the network (conftest refuses it to every other)
    assert A.dead_links(hv.MACHINE.apis) == []
