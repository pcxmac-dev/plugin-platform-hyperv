# Changelog

## 0.3.0 (2026-12-01)

What it needs of a machine, said for the platform (Monday list item 19, part two; the user, 2026-11-18: a plugin whose
needs this machine cannot meet is not shown in the list on the left). `NEEDS` (liminal-libs 1.103.0's `needs`, read
by name and never called): Microsoft's "System Requirements for Hyper-V on Windows and Windows Server" as rows, each
required: Windows ("Hyper-V is Windows' own", as `not_for_here()` says elsewhere); the Microsoft-Hyper-V feature ("an
edition whose Windows Features list Hyper-V (Pro and Enterprise do; Home does not)", the page's words now, not the
older "Pro, Enterprise or Education"); a 64-bit processor (x86-64 or arm64) with VM Monitor Mode extensions and SLAT;
virtualization on in the BIOS or UEFI; hardware DEP; at least 4 GiB of memory. And Windows' hypervisor running, a part
("its machines start only while Windows' hypervisor runs"). Its module, vmms and the rights stay its validity.

A platform that judges needs then leaves it out of its list on Windows Home and on a Linux (shaded on Connections'
Plugins tab: nothing changes it there), and on a Windows with Hyper-V or the firmware's virtualization off (red: what
turns it on is said). What cannot be read never hides it: a Windows Server, whose Hyper-V is a role, and a virtual
machine, whose processor's flags are its host's, are judged by the plugin's own status as before. Its base's rows are
read through `getattr` alone, so an older library loads it as before, and the floor stays at liminal-libs 1.66.0.

The page the rows are written from is on its External API cards (read on Microsoft Learn on 2026-11-26, its ms.date
2025-06-26; Windows 10 and 11's older requirements page now leads to it): linked as "System Requirements for Hyper-V
on Windows and Windows Server" on both cards (the module card's link was "System requirements"), and on the Windows
card a part of its own, "Hardware and edition requirements", covered by `NEEDS` and saying what the page said that day
(`apis.REQUIREMENTS`, `REQUIREMENTS_VERIFIED`): Windows 10 or 11 Professional or Enterprise; a 64-bit processor with
SLAT; VM Monitor Mode extensions; at least 4 GB of RAM; virtualization on in the BIOS or UEFI (Intel VT or AMD-V);
hardware-enforced DEP available and on (the XD or NX bit). Every row agrees with it. What Windows Home is told now
agrees too: "Pro and Enterprise have it", the page's editions, not "Pro, Enterprise or Education".

- Made as 0.2.3 on 0.2.2 (2026-11-26), then 0.3.0 with the card that day (the user's choice: "0.3.0 with the card"),
  and carried onto 0.2.5: main's own 0.2.3 to 0.2.5 came first. Its rows are as they were; main's `PAGE_ONLY_HOOKS`
  stay.
- Tests: `tests/test_needs.py`: the getattr idiom by ast, its nine rows and their words, `not_for_here()` agreeing
  with its Windows row, the library's own check of them, and their judgement against the library's recorded machines
  (this PC; Hyper-V off; the firmware off; Windows 11 Home; Windows Server; the two virtual machines; Windows on Arm;
  every Linux). `tests/test_apis.py`: the requirements page on both cards, its area, its date and its words, each
  requirement a row; `tests/test_plugin.py`: Windows Home's words in full.

## 0.2.5 (2026-12-01)

A status that names no one is no longer its page's (Monday list item 7; the user: "Yes, change it"). `for_its_page`
took an ask naming no asker for the page's, since liminal-platform 0.42.1 drew the page from `GET
/api/machines/hyperv` naming no one: any program on this PC reading that route got every VM, checkpoint and switch.
liminal-platform 0.42.2 names its page there when its login shows you at it, so the page's status is told apart now.

- **Only an ask that names its page** (`asking.asker() == asking.PAGE`) gets the VM, checkpoint and switch tables and
  the page's forms. One that names no one (a program's read, the platform's own code) gets what another plugin gets:
  the counts, the host's facts and the `lists` line.
- **The command line names its page** for `status` (`as_its_page`), so `python -m plugin_platform_hyperv status`
  prints the status its page draws, as before, though the shell it runs in names no one. Its other commands call the
  plugin's code as before.
- **It needs liminal-libs 1.66.0 or newer** (the floor was 1.49.0; the user, 2026-12-01: "Raise floor to 1.66.0"):
  1.66.0's `apps/asking.py` names who asks. Were the module missing all the same, no status would be its page's, not
  even one the page asks; until now every status was whole there.
- Its page draws the tables on liminal-platform 0.42.2 or newer: an older platform asks the page's status naming no
  one, which now gets it without them.

Tests: `for_its_page` is true for its page's ask alone (not for no one, another plugin, the plugin's own name or a word
almost the page's), and never where the asking module is missing, not even for the page's ask or the command line's;
pyproject's floor is 1.66.0; a status naming no one holds none of the lists, as another plugin's; the command line
prints its page's status from a shell that names no one. Each fails with its part undone. The suite's other tests ask
as its page, as the platform's page does.

Needs liminal-libs>=1.66.0.

## 0.2.4 (2026-11-26)

A status another plugin asks no longer hands out the lists only the page asks: Liminal's complete review (Monday-list
item 14, finding P2-2). 0.2.3 made `vms`, `switches` and `checkpoints` page-only (the user, 2026-11-26: "Page-only"),
yet `status`, which anyone may ask and the MCP plugin hands to an agent you granted it, still carried the same rows in
its VM, checkpoint and switch tables (every VM's Id, state, networks and notes, each checkpoint's name). The words of
0.2.3 ("its lists made with Hyper-V's rights ... are the page's too") said more than the code did.

- **Another plugin's `status`** (the asker the library hands over, `asking.asker()`, names a plugin): its tables and
  forms are empty, and a `lists` line says the VMs, checkpoints and switches are on its page alone. Its summary, the
  counts and the host's facts stay. `status` stays open to anyone.
- **The page's `status`** (asked as `asking.PAGE`) holds everything, as before. So does a status that names no one:
  liminal-platform 0.42.1 draws the page from `GET /api/machines/hyperv`, which asks it naming no one, so the page
  cannot be told apart there. A program on this PC reading that route still gets the tables until the platform names
  its page on that route; this plugin then needs one word changed (`for_its_page`).
- On a library older than 1.66.0, which hands no asker over, every status is whole, as before.

Tests: another plugin's status holds no VM's, checkpoint's or switch's name or Id and no table; the page's holds all
three tables, and so does one naming no one. They fail when the lists are put back for every asker. No new requirement.

## 0.2.3 (2026-11-26)

Its lists made with Hyper-V's rights are asked only from the page too. The user, 2026-11-26: "Yes, closed by default"
(liminal-libs 1.107.0: a hook a plugin declares for no one is its page's alone), and of the reads made with a key or
with rights: "Page-only".

- **What only the page asks now, beside its changes**: `vms`, `switches`, `checkpoints`. Each hands out what Hyper-V's
  rights read on this PC: every VM's Id, state, networks and notes, each switch, each checkpoint's name. Until now any
  plugin, and any program on this machine through the platform, could ask them. Another plugin's ask and an ask that
  names no one are refused (403) in words, and liminal-platform asks its login whether you are at the page (401
  otherwise).
- `present` and `status` stay reads anyone here may ask. The command line calls the code itself: that is not an ask.
- Every hook now says who may ask it, so the library's `conformance.warnings` is empty.

Tests: "its reads by anyone" became "its lists by the page alone": each list refused to another plugin and to no one,
nothing run for it, and answered for the page; a test that no hook is left undeclared. They fail when a list is taken
out of `PAGE_ONLY_HOOKS`, on liminal-libs 1.106.0 and on 1.107.0 alike. No new requirement: the word is liminal-libs
1.66.0's.

## 0.2.2 (2026-11-25)

Its changes are asked only from the page (the sweep after the independent review's finding PLT-H1; the user's choice,
2026-11-25: plugin releases, each plugin declaring its change actions page-only). The platform hands an ask over HTTP
(`POST /api/machines/hyperv/ask`, two headers and no sign-in) straight to a hook, so any program on this PC asked every
hook this plugin has.

- **`PAGE_ONLY_HOOKS`** (liminal-libs 1.66.0's word): `start_vm`, `stop_vm`, `turn_off_vm`, `save_vm`, `checkpoint_vm`
  and `restore_checkpoint`. Another plugin's ask of one is refused (403), and liminal-platform 0.34.0 refuses one over
  HTTP (401) unless its login shows that you are at the page. Before, a program of any account on this PC asked them,
  a second confirmation (`accept_force`, `accept_turn_off`, `accept_restore`) being an argument the asker sets: on a
  platform with Hyper-V's rights (run as administrator, or a member of Hyper-V Administrators) a VM was started or shut
  down, its power cut, or its state thrown back to a checkpoint, with no prompt; on one without them, with
  `LIMINAL_ELEVATE=prompt`, Windows asked you (UAC) for a change nobody had asked for. A platform that holds no login
  asks them as before. The 401 rests on the login's word that your browser is signed in, and a local login signs
  `secret` and `default` in with no password, so a program on this PC can sign itself in and ask them still: a proof
  that a program cannot make is the login's and the platform's to give.
- Asked by anyone, as before: `present`, `status`, `vms`, `switches` and `checkpoints` (reads). No plugin's code asks
  any hook of this one (2026-11-25). The command line calls the plugin's code in its own process, not through an ask,
  so it works as before.
- No new floor: a liminal-libs before 1.66.0 holds no hook to who asks it, and liminal-platform 0.34.0 then reads the
  word from the plugin itself.
- Tests: `tests/test_who_asks.py`, through the library's own App over the stand-in powershell.exe and a stand-in for
  Windows' prompt (skipped on a liminal-libs before 1.66.0): each of the six changes refused to another plugin and to
  an ask that names no one, every confirmation said, nothing run or read and Windows not asked; each run when the page
  asks it, at once with Hyper-V's rights and through UAC without them; the reads answered to a plugin. Taking a hook
  out of the word fails them.

Needs liminal-libs>=1.49.0.

## 0.2.1 (2026-11-15)

Drawn under the platform's Virtualization plugins section, in the list on the left (the user: "platform needs a virtualization plugins section"; "just like cloud plugins"; "docker, libvirt, kubernetes, lxc should be in virtualization"): `SECTION = "virtualization"`, liminal-libs 1.51.0's machine-plugin attribute. liminal-platform 0.26.0 draws it; an older platform keeps the plugin under Machine plugins. Nothing else changes.

## 0.2.0 (2026-11-11)

Its API on its page (plugin API 2.2, liminal-libs 1.49.0; the user: "each plugin should reflect the the API its attached
to, and present links that provide documentation, the plugin interface should more or less contain what it already has,
BUT, it should also expose more of what the API is about"). Needs liminal-libs>=1.49.0.

- `apis` (apis.py): two cards, read on Microsoft Learn on 2026-11-11. The **Hyper-V PowerShell module**: the module's
  reference, Hyper-V's overview, install, checkpoints, integration services, VM versions, PowerShell Direct, the
  requirements, its maximum scale limits (1,024 running VMs a host, 50 checkpoints a VM) and the WMI provider under it;
  18 parts of the module by its nouns (VMs, checkpoints, the host, switches, adapters, processor and memory used; disks,
  drives, firmware, integration services, replication, migration, import and export, assigned devices, resource pools,
  groups, Fibre Channel, console access not), and 25 cmdlets: the 11 it runs, each with what it runs it for, and the
  module's notable others. **Windows (CIM, services, rights)**: what it reads before asking Hyper-V anything
  (Win32_OptionalFeature, Win32_ComputerSystem, Win32_OperatingSystem, the registry's CurrentVersion, vmms, the module,
  the rights: Hyper-V Administrators is S-1-5-32-578), and the two it only names for the user to run (turning Hyper-V
  on, starting vmms).
- `api_facts()`: what the last read holds, asking nothing: the host, the version a new VM gets, how many VMs, switches
  and checkpoints, a refusal and whether for want of rights; Windows' line, Hyper-V's feature, the hypervisor, vmms, the
  rights; how long ago it was read.
- Tests: the cards are sound; they name every cmdlet the plugin runs (read from the scripts the stand-in powershell.exe
  is given) and no other; the facts ask nothing; with LIMINAL_VENDOR_PAGES=1, every address on the cards answers (all did
  on 2026-11-11).

## 0.1.0 (2026-11-08)

Its icon is Hyper-V's machine within a machine, drawn in the library's line (liminal-libs 1.33.0's `hyperv`; the user: "same with LXD and hyperv for windows"). Needs liminal-libs>=1.33.0.

The first release: Hyper-V for the platform (the user: "and a plugin for windows virtualization too"), on the library's
MachinePlugin and machines.windows.PowerShell (liminal-libs 1.30.0):

- One read of the rights (elevated, Hyper-V Administrators), the features, the hypervisor, the module and `vmms`, then
  the host, the VMs, the checkpoints and the switches; kept 10 s, read again after a change.
- Valid only when Hyper-V is on and readable: denied, it says to run the platform as administrator or join Hyper-V
  Administrators; off, without its module, or with `vmms` stopped, it says what to turn on; not for Linux or macOS.
- The page's tables (Virtual machines, Checkpoints, Virtual switches) with each row's buttons, and six forms: start
  (resume), shut down (Hyper-V's question for a locked VM asked as a second confirmation), turn off and restore (each
  confirmed twice), save, checkpoint.
- A denied change asked again through UAC with `LIMINAL_ELEVATE=prompt`.
- `python -m plugin_platform_hyperv status | vms | switches | checkpoints | start | stop | turn-off | save | checkpoint |
  restore`.
