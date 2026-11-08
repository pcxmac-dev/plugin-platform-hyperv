# Changelog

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
