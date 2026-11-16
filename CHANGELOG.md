# Changelog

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
