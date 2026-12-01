"""Who may ask the plugin's changes (0.2.2, the sweep after the review's PLT-H1, 2026-11-25). Its changes are asked only
from its page (PAGE_ONLY_HOOKS, as liminal-libs 1.66.0's apps/asking.py and liminal-platform 0.34.0 read them): a VM
started, shut down, turned off, saved, checkpointed, or restored to a checkpoint. Another plugin's ask is refused, and
so is an ask that names no one; over HTTP the platform also asks its login whether you are at the page. Before, any
program on this PC asked them with two headers, a second confirmation being only an argument: on a platform with
Hyper-V's rights a VM's power was cut, or its state thrown back to a checkpoint, with no prompt; on one without them,
with LIMINAL_ELEVATE=prompt, Windows asked you (UAC) for a change nobody had asked for. Its lists made with Hyper-V's
rights (vms, switches, checkpoints) are the page's alone too (0.2.3; the user, 2026-11-26: "Page-only"); present and
status are asked by anyone, as before, but a status another plugin asks leaves those lists out (0.2.4), and so does one
that names no one (0.2.5, Monday list item 7: the page's alone holds them, the command line's naming its page). Asked
through the library's own App (its ask names who asks as the platform's does), over a stand-in powershell.exe and a
stand-in for Windows' prompt: nothing runs, nothing is elevated."""
from __future__ import annotations

import json

import pytest

pytest.importorskip("liminal_libs.apps.asking", reason="no hook is asked only from its page before liminal-libs 1.66.0")

from liminal_libs import internal  # noqa: E402 - after the skip, as each of these
from liminal_libs.apps import App, asking  # noqa: E402
from liminal_libs.apps.authorization import EnvironmentLogin  # noqa: E402
from liminal_libs.machines.plugin import MachinePlugin  # noqa: E402
import plugin_platform_hyperv as hv  # noqa: E402
import plugin_platform_hyperv.__main__ as cli  # noqa: E402
from plugin_platform_hyperv import MACHINE  # noqa: E402
from test_plugin import FRESH, TEST, UBUNTU, WIN11, FakeHyperV, plugin  # noqa: E402

CHANGES = ("start_vm", "stop_vm", "turn_off_vm", "save_vm", "checkpoint_vm", "restore_checkpoint")
PAGE_READS = ("vms", "switches", "checkpoints")  # what Hyper-V's rights read here: the page's alone since 0.2.3
READS = ("present", "status")
ASKS = {  # each change as an ask, every confirmation said, and what Hyper-V is asked when its page asks it (in order)
    "start_vm": (("Windows 11 dev", WIN11), "Start-VM -VM $vm -Confirm:$false"),
    "stop_vm": (("Windows 11 dev", WIN11, True), "Stop-VM -VM $vm -Force -Confirm:$false"),
    "turn_off_vm": (("Ubuntu 24.04", UBUNTU, True), "Stop-VM -VM $vm -TurnOff -Force -Confirm:$false"),
    "save_vm": (("Test", TEST), "Save-VM -VM $vm -Confirm:$false"),
    "checkpoint_vm": (("Windows 11 dev", "before", WIN11), "Checkpoint-VM -VM $vm -SnapshotName 'before'"),
    "restore_checkpoint": (("Ubuntu 24.04", "fresh install", FRESH, True),
                           "Restore-VMSnapshot -VMSnapshot $s[0] -Confirm:$false"),
}


class Neighbour(MachinePlugin):
    """Another plugin of the platform, asking the Hyper-V plugin through its app as any plugin may (a container plugin,
    or the MCP plugin for a local agent)."""

    name, title = "neighbour", "Neighbour"

    def wants(self, hook, *args):
        """Not a hook: one of the Hyper-V plugin's asked through the app."""
        return self.app.ask("hyperv", hook, *args)


class Platform(App):
    """The library's App asking as the platform does: from its page's route, the page named in so many words, or from
    its own code, no one named."""

    NAME, TITLE, ICON = "platform", "Platform", "chip"

    def from_page(self, hook, *args):
        """As the page's route asks a hook."""
        with asking.asking(asking.PAGE):
            return self.ask("hyperv", hook, *args)

    def on_its_own(self, hook, *args):
        """As the app's own code asks a hook, or a program over HTTP whom the login does not show at the page: no one
        named."""
        with asking.asking(None):
            return self.ask("hyperv", hook, *args)


@pytest.fixture(params=[False, True], ids=["with-hyper-vs-rights", "asked-through-uac"])
def attached(request):
    """The plugin on a platform with Hyper-V's rights, where a change runs at once and Windows asks nothing; and on one
    without them and LIMINAL_ELEVATE=prompt, where Hyper-V refuses the change and Windows is asked (UAC): a stand-in
    that notes each ask and runs it as if you said yes. Attached with another plugin to an app, let go after."""
    denied = request.param
    fake, asked = FakeHyperV(denied=denied), []
    hyperv, _ = plugin(fake, env={"LIMINAL_ELEVATE": "prompt"} if denied else None)

    def run_elevated(script, timeout=600.0):
        asked.append(script)
        fake.denied = False
        try:
            return hyperv.ps.run(script, timeout)
        finally:
            fake.denied = True
    hyperv.ps.run_elevated = run_elevated
    neighbour = Neighbour()
    app = Platform(log=lambda m: None, login=EnvironmentLogin(env={}))
    app.attach(hyperv)
    app.attach(neighbour)
    yield app, neighbour, fake, asked, denied
    app.detach(neighbour.name)
    app.detach(hyperv.name)


def test_its_changes_are_said_to_be_asked_only_from_its_page_and_its_lists_by_the_page_alone():
    assert set(ASKS) == set(CHANGES)
    assert set(internal.page_only(MACHINE)) == {*CHANGES, *PAGE_READS}  # what the platform reads
    assert internal.plugin_only(MACHINE) == ()
    # each a hook of its own, and someone may ask it (what else problems() says is not of who asks: two reads' lines)
    assert [p for p in internal.problems(MACHINE) if "_ONLY_HOOKS" in p] == []
    assert set(MACHINE.HOOKS) >= {*CHANGES, *PAGE_READS, *READS}
    for hook in (*CHANGES, *PAGE_READS):
        assert asking.refusal(MACHINE, hook, asking.PAGE) == ""
        assert asking.refusal(MACHINE, hook, "neighbour") == (f"hyperv's {hook} is asked only from its page, never by "
                                                              "another plugin: neighbour asked it.")
        assert asking.refusal(MACHINE, hook, None).endswith("This ask names no asker: neither the page nor a plugin.")
    for hook in READS:
        assert {asking.refusal(MACHINE, hook, who) for who in (asking.PAGE, "neighbour", None)} == {""}


def test_another_plugin_or_no_one_asking_a_change_runs_nothing_and_its_page_does(attached):
    app, neighbour, fake, asked, denied = attached
    for hook in CHANGES:  # each with its confirmation said, as a program would send it
        args, _ = ASKS[hook]
        for ask in (lambda: neighbour.wants(hook, *args), lambda: app.on_its_own(hook, *args)):
            with pytest.raises(asking.AskRefused, match=f"hyperv's {hook} is asked only from its page") as refused:
                ask()
            assert refused.value.status == 403 and refused.value.hook == hook
    assert fake.scripts == [] and asked == []  # nothing run nor read, and Windows not asked (UAC)
    assert fake.vm(UBUNTU)["State"] == "Running" and fake.vm(WIN11)["State"] == "Off"
    assert neighbour.wants("present") is True and neighbour.wants("status")["valid"]  # its reads, as before
    ran = len(fake.scripts)  # the one read its status made
    for hook in PAGE_READS:  # its lists: the page's alone
        for ask in (lambda: neighbour.wants(hook), lambda: app.on_its_own(hook)):
            with pytest.raises(asking.AskRefused, match=f"hyperv's {hook} is asked only from its page") as refused:
                ask()
            assert refused.value.status == 403 and refused.value.hook == hook
    assert len(fake.scripts) == ran and asked == []  # nothing run for them
    assert [v["name"] for v in app.from_page("vms")] == ["Ubuntu 24.04", "Windows 11 dev", "Test"]
    assert len(app.from_page("switches")) == 2 and len(app.from_page("checkpoints")) == 2
    assert fake.changes == [] and asked == []
    for done, hook in enumerate(CHANGES, 1):  # its page's form, confirmed
        args, script = ASKS[hook]
        assert app.from_page(hook, *args)["ok"] is True
        assert script in fake.changes[-1]
        assert len(asked) == (done if denied else 0)  # at once with the rights, else through UAC, once each
    assert [fake.vm(v)["State"] for v in (WIN11, UBUNTU, TEST)] == ["Off", "Off", "Saved"]


def test_no_hook_is_left_undeclared():
    """0.2.3, closed by default (liminal-libs 1.107.0): every hook it answers says who may ask it, so none is left to
    the default and the library's conformance has no warning. Read from its words, so it holds on an older library."""
    from liminal_libs.sources import conformance

    said = {h for word in ("READ_HOOKS", "SERVICE_HOOKS", "PLUGIN_ONLY_HOOKS", "PAGE_ONLY_HOOKS")
            for h in internal.declared(MACHINE, word)} | {t.as_dict()["hook"] for t in getattr(MACHINE, "TABS", ())}
    own = [h for h in MACHINE.interface()["hooks"] if h not in ("setup", "run", "scan")]
    assert own and [h for h in own if h not in said] == []
    assert set(PAGE_READS) <= set(internal.declared(MACHINE, "PAGE_ONLY_HOOKS"))
    assert not set(PAGE_READS) & set(internal.declared(MACHINE, "READ_HOOKS"))  # none is opened again as a read
    warnings = getattr(conformance, "warnings", None)  # liminal-libs 1.107.0
    assert warnings is None or warnings(MACHINE) == []


def test_a_status_another_plugin_or_no_one_asks_holds_none_of_the_page_s_lists_and_its_page_s_holds_them_all(attached):
    """0.2.4 (Liminal's complete review, item 14's P2-2): status is anyone's, but another plugin's ask of it (the MCP
    plugin's, for an agent you granted it) gets no VM, checkpoint or switch table, nor the page's forms: what vms,
    switches and checkpoints refuse it. Its page's status holds them all. 0.2.5 (Monday list item 7; the user: "Yes,
    change it"): so does a status naming no one, which was whole while the platform (0.42.1) drew the page from GET
    /api/machines/hyperv naming no one; 0.42.2 names its page there, so a program's read of that route is told from
    it."""
    app, neighbour, fake, asked, denied = attached
    for told in (neighbour.wants("status"), app.on_its_own("status")):
        assert told["valid"] is True and told["present"] is True and told["tables"] == [] and told["forms"] == []
        assert "listed on its page alone" in told["lists"] and told["vms"].startswith("3")  # the counts stay
        said = repr(told)
        for v in fake.reading["VMs"]:  # no VM's name or Id, no checkpoint's, no switch's
            assert str(v["Name"]) not in said and str(v["Id"]) not in said
        for c in fake.reading["Checkpoints"]:
            assert str(c["Name"]) not in said and str(c["Id"]) not in said
        for s in fake.reading["Switches"]:
            assert str(s["Name"]) not in said and str(s["Id"]) not in said
    whole = app.from_page("status")
    assert len(whole["tables"]) == 3 and whole["forms"] and "lists" not in whole
    shown = repr(whole["tables"])
    assert all(str(v["Name"]) in shown for v in fake.reading["VMs"]) and all(str(c["Name"]) in shown for c in fake.reading["Checkpoints"])
    assert fake.changes == [] and asked == []


def test_only_an_ask_that_names_its_page_is_its_page_s():
    """0.2.5 (Monday list item 7): for_its_page is true for an ask naming its page (asking.PAGE) alone: not for one
    that names no one, nor another plugin's, nor one naming the plugin itself, nor a word that is almost the page's."""
    assert asking.asker() is None and hv.for_its_page() is False  # no one named
    for who, mine in ((asking.PAGE, True), (None, False), ("neighbour", False), ("mcp", False), ("hyperv", False),
                      ("PAGE", False), ("page ", False)):
        with asking.asking(who):
            assert hv.for_its_page() is mine, who
    with hv.as_its_page():
        assert asking.asker() == asking.PAGE and hv.for_its_page() is True
    assert asking.asker() is None  # the asker before, put back


def test_a_library_that_names_no_asker_never_counts_as_its_page(monkeypatch):
    """0.2.5 (the user, 2026-12-01: "Raise floor to 1.66.0"): the plugin needs liminal-libs 1.66.0, whose
    apps/asking.py names who asks. Were the module missing all the same (a library below the floor), no ask would be
    its page's, not even one the page makes, nor the command line's: until now every one was."""
    p, fake = plugin()
    monkeypatch.setattr(hv, "asking", None)  # the module missing, as on a library before 1.66.0
    assert hv.for_its_page() is False
    with hv.as_its_page():  # nothing to name its page with
        assert hv.for_its_page() is False
    with asking.asking(asking.PAGE):  # the page's ask, which the plugin cannot hear
        st = p.status()
    assert st["valid"] is True and st["tables"] == [] and st["forms"] == []
    assert "listed on its page alone" in st["lists"]
    said, told = [], []
    assert cli.main(["status"], plugin=p, out=said.append, err=told.append) == 0
    assert json.loads(said[-1])["tables"] == [] and all(str(v["Name"]) not in said[-1] for v in fake.reading["VMs"])


def test_the_command_line_prints_the_status_its_page_draws_from_a_shell_that_names_no_one():
    """0.2.5: python -m plugin_platform_hyperv status prints the status its page draws, as before: it names its page for
    it, since a status naming no one now holds none of the lists. The asker before is put back after."""
    p, fake = plugin()
    said, told = [], []
    with asking.asking(None):  # a shell, as the platform's own code: no one named
        assert cli.main(["status"], plugin=p, out=said.append, err=told.append) == 0
        assert asking.asker() is None
    st = json.loads(said[-1])
    assert st["valid"] is True and len(st["tables"]) == 3 and st["forms"] and "lists" not in st and told == []
    assert all(str(v["Name"]) in said[-1] for v in fake.reading["VMs"])
    assert all(str(c["Name"]) in said[-1] for c in fake.reading["Checkpoints"])

