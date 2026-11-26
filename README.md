# plugin-platform-hyperv

Hyper-V for Liminal: this PC's virtual machines, switches and checkpoints; a VM started, shut down, turned off, saved,
checkpointed or restored from the platform's page, each change confirmed.

The user's words (2026-11-08): "also if there is a windows container format, a plugin for that, ... and a plugin for
windows virtualization too"; earlier: "basically the platform is the interface for the software/hardware which
facilitates the liminal framework".

## What it does

A machine plugin of the platform (`liminal_libs.machines.MachinePlugin`, plugin API 2.2, its icon the terminal's
screen) over Hyper-V's own PowerShell module, run through the library's `machines.windows.PowerShell` (windowless, the
script given as `-EncodedCommand`). One read gives everything the page shows:

- **The rights**: whether the platform runs elevated, whether its user is in Hyper-V Administrators (`S-1-5-32-578`,
  the same in every language).
- **Hyper-V itself**: its Windows features (`Win32_OptionalFeature`, readable by anyone), whether the hypervisor runs,
  the module, the Virtual Machine Management service (`vmms`).
- **The host** (`Get-VMHost`): its name, logical processors, memory, the folders for VMs and their disks, enhanced
  session mode, the version a new VM gets.
- **The VMs** (`Get-VM`): name, state and Hyper-V's status words, CPU (a share of this PC's processors) and virtual
  processors, memory assigned (static, or dynamic with its range), uptime, generation, configuration version, network
  (switch and IPv4 address), checkpoint count.
- **The checkpoints** (`Get-VMSnapshot`): each VM's, the oldest first, the one the VM's state goes on from marked.
- **The virtual switches** (`Get-VMSwitch`): type (Windows' Default Switch named as the NAT it is), adapter, whether
  this PC is on it, how many VMs it connects.

What is read is kept 10 s, so the page's refreshes and the tray's presence share one read; a change reads again.
Nothing runs between asks.

### Valid only when Hyper-V is there and readable

Hyper-V answers administrators and members of Hyper-V Administrators only. The plugin reads as the platform runs and,
when denied, says so: it is not valid (the platform disables it, the facts still shown) with why: run the platform as
administrator, or join Hyper-V Administrators (`Add-LocalGroupMember -SID S-1-5-32-578 -Member <you>`, as
administrator, then sign out of Windows and in again). It is not present when Hyper-V is off (Windows Features turns it
on) or the edition has none (Windows Home), and not valid without its module or with `vmms` stopped. On Linux or macOS
it is not for this machine at all (`applies` false): nothing is asked.

### The changes, each confirmed on the page

Each VM's row has the buttons its state allows; each opens a form whose fields are the hook's arguments, asked once the
change is confirmed:

| Button | Hook | What Hyper-V is asked |
| --- | --- | --- |
| Start / Resume | `start_vm(name, vm_id)` | `Start-VM` (a saved VM goes on from where it was), `Resume-VM` for a paused one |
| Shut down | `stop_vm(name, vm_id, accept_force)` | `Stop-VM` through the guest; when Hyper-V would ask first (a locked VM, someone signed in), the page asks again and `-Force` gives its programs five minutes |
| Turn off | `turn_off_vm(name, vm_id, accept_turn_off)` | `Stop-VM -TurnOff`: confirmed, then confirmed again (the power is cut) |
| Save | `save_vm(name, vm_id)` | `Save-VM` |
| Checkpoint… | `checkpoint_vm(name, title, vm_id)` | `Checkpoint-VM`, named as typed or by Hyper-V |
| Restore… (a checkpoint's row) | `restore_checkpoint(name, checkpoint, checkpoint_id, accept_restore)` | `Restore-VMSnapshot`, a running VM turned off first: confirmed, then confirmed again |

A VM is always named by its Id to Hyper-V, and the name the page showed must still be its name; every value is given
to PowerShell quoted. A second confirmation is a refusal naming the argument that accepts it (`Refusal.accept`), which
the platform's page (0.6.0) asks as its own step. A change runs as the platform does; denied, it is asked again through
Windows' prompt (UAC) when `LIMINAL_ELEVATE=prompt`, else it fails saying how to give it the rights.

The hooks `vms`, `switches` and `checkpoints` give the same as lists, asked from its page alone since 0.2.3.

Who may ask its changes (0.2.2; the sweep after the independent review's finding PLT-H1, 2026-11-25): `start_vm`,
`stop_vm`, `turn_off_vm`, `save_vm`, `checkpoint_vm` and `restore_checkpoint` are the plugin's `PAGE_ONLY_HOOKS`
(liminal-libs 1.66.0's word). Another plugin's ask of one is refused, and liminal-platform 0.34.0 refuses one over HTTP
unless its login shows that you are at the page. Before, any program on this PC could ask them with two headers and
send a second confirmation itself: on a platform with Hyper-V's rights a VM's power was cut, or its state thrown back
to a checkpoint, with no prompt; with `LIMINAL_ELEVATE=prompt`, Windows asked you (UAC) for a change nobody had asked
for. Since 0.2.3 the lists made with Hyper-V's rights (`vms`, `switches`, `checkpoints`) are the page's as well (the
user, 2026-11-26: "Page-only"); `present` and `status` are asked by anyone, as before, and the command
line calls the same code in its own process. Since 0.2.4 a `status` another plugin asks (the MCP plugin's, for an
agent you granted it, or any plugin's through the app) holds none of those lists: no VM, checkpoint or switch table
and none of the page's forms, only the counts, the host's facts and a `lists` line saying where they are. The page's
status holds them all. Since 0.2.5 a status that names no one holds none of them either: liminal-platform 0.42.2
names its page on `GET /api/machines/hyperv` when its login shows you there, so a program on this PC reading that
route gets what another plugin gets, and the command line names its page for `status`. It needs liminal-libs 1.66.0
or newer, which names who asks: were that missing, no status would be its page's. The platform's check rests on its
login's word that your browser is signed in, and a local login signs `secret` and `default` in with no password: it
does not stop a program on this PC that signs itself in.

## Its API

What it attaches to, as its page shows it (plugin API 2.2: `apis.py`, read on Microsoft Learn on 2026-11-11), each one's
parts and cmdlets, those the plugin uses first and the rest after them:

- **Hyper-V PowerShell module**: the [module's reference](https://learn.microsoft.com/en-us/powershell/module/hyper-v/?view=windowsserver2025-ps)
  (each cmdlet the plugin runs links its own page), [Hyper-V](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/overview),
  [checkpoints](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/checkpoints) and
  [Hyper-V's maximum scale limits](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/maximum-scale-limits).
- **Windows (CIM, services, rights)**: [Win32_OptionalFeature](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-optionalfeature),
  [Win32_ComputerSystem](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-computersystem),
  [Get-Service](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/get-service?view=powershell-5.1)
  and [the security identifiers](https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/manage/understand-security-identifiers)
  (Hyper-V Administrators: S-1-5-32-578).

`api_facts()` says what the last read holds, asking nothing: the host and the version a new VM gets, the counts, a
refusal, what Windows said, how long ago. `LIMINAL_VENDOR_PAGES=1 pytest tests/test_apis.py` checks that every address on
the cards still answers.

## What it needs of a machine

Since 0.3.0 it says so in `NEEDS` (liminal-libs 1.103.0's `needs`): Microsoft's
[system requirements for Hyper-V](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/host-hardware-requirements)
(read 2026-11-26, and on its Windows card as "Hardware and edition requirements"), each
required (Windows; an edition whose Windows Features list Hyper-V, as Pro and Enterprise do and Home does not; a 64-bit
processor with VM Monitor Mode extensions and SLAT; virtualization on in the BIOS or UEFI; hardware DEP; 4 GiB), and
Windows' hypervisor running for its machines, a part. A platform that judges needs leaves it out of its list where
one is not met and says which, and what would meet it; what it cannot read (a Windows Server's role, a virtual
machine's processor) never hides it.

## From the command line

```
python -m plugin_platform_hyperv status
python -m plugin_platform_hyperv vms | switches | checkpoints
python -m plugin_platform_hyperv start "Ubuntu 24.04"
python -m plugin_platform_hyperv stop "Ubuntu 24.04" [--force]
python -m plugin_platform_hyperv turn-off "Ubuntu 24.04" --accept
python -m plugin_platform_hyperv save "Ubuntu 24.04"
python -m plugin_platform_hyperv checkpoint "Ubuntu 24.04" "before the update"
python -m plugin_platform_hyperv restore "Ubuntu 24.04" "before the update" --accept
```

A VM may be named by its Id, or by its name with `--id ID` beside it (two VMs may share a name). Without `--accept` a
turn-off or a restore is refused, saying what it would lose.

## Tests

```
python -m pytest -q
```

Over a stand-in for `powershell.exe` only (recorded JSON: this PC's own denied read, and a readable one in the same
shape); no test starts a process or reaches the network. `tests/test_who_asks.py` asks through the library's own App
(skipped on a liminal-libs before 1.66.0): each change refused to another plugin and to an ask that names no one,
nothing run or read and Windows not asked; each run when the page asks it; the reads answered to a plugin; a status
another plugin or no one asks holding none of the page's lists, and the command line's holding them all (0.2.5).
