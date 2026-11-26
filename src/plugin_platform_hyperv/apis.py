"""What the Hyper-V plugin attaches to (plugin API 2.2; the user, 2026-11-11: "each plugin should reflect the the API its
attached to, and present links that provide documentation ... it should also expose more of what the API is about"):
Hyper-V's PowerShell module, and what Windows says of itself (CIM classes, services, rights) before Hyper-V is asked
anything. Each part is named with what the plugin does with it, each cmdlet it runs with what for, and the module's
others; every address was read on Microsoft Learn on 2026-11-11. Microsoft's system requirements for Hyper-V, the page
the plugin's NEEDS rows are written from (0.3.0), was read again on 2026-11-26 (REQUIREMENTS_VERIFIED): it says Windows
10 or 11 Professional or Enterprise; a 64-bit processor with SLAT; VM Monitor Mode extensions; at least 4 GB of RAM;
virtualization on in the BIOS or UEFI (Intel VT or AMD-V) and hardware-enforced DEP available and on (Intel's XD bit,
AMD's NX bit). Windows 10 and 11's own requirements page now leads there."""
from __future__ import annotations

from liminal_libs.sources.apis import Api, Area, Call, Link

VERIFIED = "2026-11-11"
MODULE = "Hyper-V PowerShell module"
WINDOWS = "Windows (CIM, services, rights)"

_LEARN = "https://learn.microsoft.com/en-us"
_HV = "https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/"
_PS51 = "?view=powershell-5.1"

# Microsoft's "System Requirements for Hyper-V on Windows and Windows Server" (its ms.date 2025-06-26), the page NEEDS is
# written from, read on Microsoft Learn on REQUIREMENTS_VERIFIED; the older client page
# (virtualization/hyper-v-on-windows/reference/hyper-v-requirements) now leads to it
REQUIREMENTS_TITLE = "System Requirements for Hyper-V on Windows and Windows Server"
REQUIREMENTS = _HV + "host-hardware-requirements"
REQUIREMENTS_VERIFIED = "2026-11-26"
REQUIREMENTS_SAYS = (f"read on Microsoft Learn on {REQUIREMENTS_VERIFIED}: Windows 10 or 11 Professional or Enterprise "
                     "(Home has no Hyper-V); a 64-bit processor with second level address translation (SLAT); VM Monitor "
                     "Mode extensions; at least 4 GB of RAM; virtualization on in the BIOS or UEFI (Intel VT or AMD-V); "
                     "hardware-enforced DEP available and on (Intel's XD bit, AMD's NX bit)")


def _cmdlet(name: str) -> str:
    """A Hyper-V cmdlet's page on Microsoft Learn (the Windows Server 2025 view)."""
    return f"{_LEARN}/powershell/module/hyper-v/{name.lower()}?view=windowsserver2025-ps"


def _call(name: str, about: str, area: str, used: str = "", writes: bool = False) -> Call:
    return Call(name, about, area, used=used, docs=_cmdlet(name), writes=writes)


HYPERV_MODULE = Api(
    name=MODULE, maker="Microsoft", kind="powershell",
    about=("Hyper-V's own cmdlets, the Hyper-V module of Windows PowerShell: the host, its virtual machines and their "
           "hardware, checkpoints, virtual switches and network adapters, virtual disks, replication and migration. The "
           "plugin runs them windowless (the library's PowerShell, -EncodedCommand), the VM always named by its Id, a change "
           "only once the platform's page has confirmed it."),
    base="powershell.exe (Windows PowerShell 5.1): Import-Module Hyper-V",
    version="the Hyper-V module as Windows 11 and Windows Server 2025 ship it (the reference's windowsserver2025-ps view)",
    auth=("administrators and members of Hyper-V Administrators (S-1-5-32-578) alone; a change denied is asked again "
          "through Windows' prompt (UAC) when LIMINAL_ELEVATE=prompt"),
    limits=("no request limits (this PC's own Virtual Machine Management service); Hyper-V's maximums: 1,024 running VMs a "
            "host, 50 checkpoints a VM (Windows Server 2016 to 2025)"),
    costs="",
    links=(
        Link("Hyper-V module reference", f"{_LEARN}/powershell/module/hyper-v/?view=windowsserver2025-ps", "reference"),
        Link("Hyper-V virtualization in Windows Server and Windows", _HV + "overview", "docs"),
        Link("Install Hyper-V", _HV + "get-started/Install-Hyper-V", "guide"),
        Link("Using checkpoints", _HV + "checkpoints", "guide"),
        Link("Manage Hyper-V integration services", _HV + "manage/manage-hyper-v-integration-services", "guide"),
        Link("Upgrade virtual machine version",
             _HV + "deploy/upgrade-virtual-machine-version-in-hyper-v-on-windows-or-windows-server", "guide"),
        Link("PowerShell Direct", _HV + "powershell-direct", "guide"),
        Link(REQUIREMENTS_TITLE, REQUIREMENTS, "guide"),
        Link("Hyper-V maximum scale limits", _HV + "maximum-scale-limits", "limits"),
        Link("Hyper-V WMI provider (V2), under the module", f"{_LEARN}/windows/win32/hyperv_v2/windows-virtualization-portal",
             "spec"),
        Link("What is Windows PowerShell?", f"{_LEARN}/powershell/scripting/what-is-windows-powershell{_PS51}", "tool"),
    ),
    areas=(
        Area("Virtual machines", "VMs made, listed, set, started, stopped, saved, paused, resumed, renamed, removed",
             _cmdlet("Get-VM"), covered="listed with their state, processor, memory, uptime, generation and network; started, "
                                         "resumed, shut down, turned off and saved"),
        Area("Checkpoints", "a VM's checkpoints made, listed, restored, renamed, exported, removed", _cmdlet("Get-VMSnapshot"),
             covered="listed; one made; a VM restored to one"),
        Area("The host", "the host's settings, folders, NUMA nodes and supported VM versions", _cmdlet("Get-VMHost"),
             covered="its processors, memory, folders, enhanced session, and the version a new VM gets"),
        Area("Virtual switches", "switches made, set, teamed, extended, removed", _cmdlet("Get-VMSwitch"),
             covered="listed with how many VMs each connects"),
        Area("Network adapters", "a VM's adapters, their VLANs, ACLs, isolation and routing domains",
             _cmdlet("Get-VMNetworkAdapter"), covered="each VM's adapters' switch and address, read through Get-VM"),
        Area("Processor and memory", "a VM's virtual processors and memory, read and set", _cmdlet("Get-VMProcessor"),
             covered="the counts, the memory assigned and the dynamic range, read through Get-VM; never set"),
        Area("Virtual hard disks", "VHD and VHDX files made, resized, converted, merged, mounted, optimized", _cmdlet("Get-VHD")),
        Area("Drives and controllers", "a VM's hard disk, DVD and floppy drives, its SCSI and IDE controllers",
             _cmdlet("Get-VMHardDiskDrive")),
        Area("Firmware and security", "a VM's firmware, BIOS, TPM, key protector and security policy",
             _cmdlet("Get-VMFirmware")),
        Area("Integration services", "the services the host offers a VM's system (shutdown, time, heartbeat, backup)",
             _cmdlet("Get-VMIntegrationService")),
        Area("Replication", "Hyper-V Replica: a VM copied to another host, failed over", _cmdlet("Enable-VMReplication")),
        Area("Migration and storage moves", "a VM or its storage moved to another host or place", _cmdlet("Move-VM")),
        Area("Import and export", "a VM exported to files, imported from them", _cmdlet("Export-VM")),
        Area("Assigned devices and GPU partitions", "a host's devices and GPU shares given to a VM",
             _cmdlet("Add-VMAssignableDevice")),
        Area("Resource pools and metering", "resources pooled and a VM's use measured", _cmdlet("Measure-VM")),
        Area("VM groups", "VMs grouped", _cmdlet("Get-VMGroup")),
        Area("Virtual Fibre Channel", "virtual SANs and a VM's Fibre Channel adapters", _cmdlet("Get-VMSan")),
        Area("Console and access", "who may connect to a VM's console, its COM ports and video", _cmdlet("Grant-VMConnectAccess")),
    ),
    calls=(
        _call("Get-VMHost", "the host's settings", "The host", used="the host facts (processors, memory, folders)"),
        _call("Get-VMHostSupportedVersion", "the VM configuration versions the host supports (-Default: a new VM's)",
              "The host", used="the version a new VM gets"),
        _call("Get-VM", "the VMs and their state, processor, memory, uptime and adapters", "Virtual machines",
              used="the Virtual machines table; every change finds its VM by Id"),
        _call("Get-VMSwitch", "the virtual switches", "Virtual switches", used="the Virtual switches table"),
        _call("Get-VMSnapshot", "the VMs' checkpoints", "Checkpoints", used="the Checkpoints table; Restore finds its checkpoint"),
        _call("Start-VM", "a VM started (a saved one goes on from where it was)", "Virtual machines", used="Start…", writes=True),
        _call("Resume-VM", "a paused VM resumed", "Virtual machines", used="Resume… (a paused VM's Start)", writes=True),
        _call("Stop-VM", "a VM shut down through its guest (-Force: five minutes to save; -TurnOff: its power cut)",
              "Virtual machines", used="Shut down… (forced only once accepted again) and Turn off… (-TurnOff, asked twice)",
              writes=True),
        _call("Save-VM", "a VM's memory written to disk, the VM stopped", "Virtual machines", used="Save…", writes=True),
        _call("Checkpoint-VM", "a checkpoint made, of the type the VM's settings say", "Checkpoints",
              used="Make a checkpoint…", writes=True),
        _call("Restore-VMSnapshot", "a VM put back as it was at a checkpoint", "Checkpoints",
              used="Restore… (asked twice; a running VM turned off first)", writes=True),
        _call("New-VM", "a VM made", "Virtual machines", writes=True),
        _call("Set-VM", "a VM's settings changed", "Virtual machines", writes=True),
        _call("Suspend-VM", "a VM paused", "Virtual machines", writes=True),
        _call("Restart-VM", "a VM restarted", "Virtual machines", writes=True),
        _call("Remove-VM", "a VM removed", "Virtual machines", writes=True),
        _call("Remove-VMSnapshot", "a checkpoint removed (merged into its VM's disks)", "Checkpoints", writes=True),
        _call("Get-VMNetworkAdapter", "a VM's network adapters", "Network adapters"),
        _call("Get-VHD", "a virtual hard disk's format, size and parent", "Virtual hard disks"),
        _call("Resize-VHD", "a virtual hard disk grown or shrunk", "Virtual hard disks", writes=True),
        _call("Get-VMIntegrationService", "a VM's integration services", "Integration services"),
        _call("Enable-VMReplication", "a VM replicated to another host", "Replication", writes=True),
        _call("Export-VM", "a VM exported to a folder", "Import and export", writes=True),
        _call("Measure-VM", "a VM's measured resource use", "Resource pools and metering"),
        _call("Update-VMVersion", "a VM's configuration version raised", "Virtual machines", writes=True),
    ),
    verified=VERIFIED)

WINDOWS_SYSTEM = Api(
    name=WINDOWS, maker="Microsoft", kind="system",
    about=("What Windows says of itself, read by anyone: its CIM (WMI) classes (whether Hyper-V's features are turned on, "
           "whether the hypervisor runs, the edition and build), its services (the Virtual Machine Management service, "
           "vmms) and whether the platform runs elevated or in Hyper-V Administrators. The plugin reads these before it asks "
           "Hyper-V anything, so a PC without Hyper-V, or without the rights, is said as such (Windows Home has no Hyper-V)."),
    base="Get-CimInstance (root/cimv2), Get-Service, HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion",
    version="Windows 10 and 11, Windows Server 2016 to 2025 (Windows PowerShell 5.1)",
    auth="none: every user may read these; turning a feature on or starting a service is an administrator's",
    limits="none",
    costs="",
    links=(
        Link("Win32 Provider (the CIM classes)", f"{_LEARN}/windows/win32/cimwin32prov/win32-provider", "reference"),
        Link("Win32_OptionalFeature", f"{_LEARN}/windows/win32/cimwin32prov/win32-optionalfeature", "reference"),
        Link("Win32_ComputerSystem", f"{_LEARN}/windows/win32/cimwin32prov/win32-computersystem", "reference"),
        Link("Win32_OperatingSystem", f"{_LEARN}/windows/win32/cimwin32prov/win32-operatingsystem", "reference"),
        Link("Get-CimInstance", f"{_LEARN}/powershell/module/cimcmdlets/get-ciminstance{_PS51}", "reference"),
        Link("Get-Service", f"{_LEARN}/powershell/module/microsoft.powershell.management/get-service{_PS51}", "reference"),
        Link("Security identifiers (S-1-5-32-578: Hyper-V Administrators)",
             f"{_LEARN}/windows-server/identity/ad-ds/manage/understand-security-identifiers", "auth"),
        Link("Install Hyper-V", _HV + "get-started/Install-Hyper-V", "guide"),
        Link(REQUIREMENTS_TITLE, REQUIREMENTS, "guide"),
    ),
    areas=(
        Area("Hardware and edition requirements",
             "what a machine must have for Hyper-V: its Windows edition, processor, firmware settings and memory, and what "
             "discrete device assignment and shielded VMs add", REQUIREMENTS,
             covered=f"the plugin's needs (NEEDS), one row each, {REQUIREMENTS_SAYS}"),
        Area("Optional features", "Windows' features and whether each is on (Win32_OptionalFeature)",
             f"{_LEARN}/windows/win32/cimwin32prov/win32-optionalfeature",
             covered="Hyper-V's features: on, off, or not in this edition of Windows"),
        Area("The computer", "the machine as Windows sees it (Win32_ComputerSystem)",
             f"{_LEARN}/windows/win32/cimwin32prov/win32-computersystem", covered="whether the hypervisor runs"),
        Area("The operating system", "the edition, version and build (Win32_OperatingSystem, the registry's CurrentVersion)",
             f"{_LEARN}/windows/win32/cimwin32prov/win32-operatingsystem", covered="Windows' edition, release and build"),
        Area("Services", "Windows' services and their state",
             f"{_LEARN}/powershell/module/microsoft.powershell.management/get-service{_PS51}",
             covered="vmms: its state and how it starts (the plugin is valid only while it runs)"),
        Area("Rights", "the user's groups and whether the process is elevated",
             f"{_LEARN}/windows-server/identity/ad-ds/manage/understand-security-identifiers",
             covered="elevated, or a member of Hyper-V Administrators"),
        Area("PowerShell modules", "the modules installed and loaded",
             f"{_LEARN}/powershell/module/microsoft.powershell.core/get-module{_PS51}",
             covered="whether Hyper-V's module is installed; it is loaded before every change"),
        Area("Turning features on", "a feature turned on or off (DISM's cmdlets)",
             f"{_LEARN}/powershell/module/dism/enable-windowsoptionalfeature"),
    ),
    calls=(
        Call("Get-CimInstance -ClassName Win32_OptionalFeature", "Hyper-V's features (Name LIKE 'Microsoft-Hyper-V%')",
             "Optional features", used="the hyperV fact; present only when Hyper-V is on",
             docs=f"{_LEARN}/windows/win32/cimwin32prov/win32-optionalfeature"),
        Call("Get-CimInstance -ClassName Win32_ComputerSystem", "the machine, its HypervisorPresent", "The computer",
             used="the hypervisor fact (no VM starts without it)",
             docs=f"{_LEARN}/windows/win32/cimwin32prov/win32-computersystem"),
        Call("Get-CimInstance -ClassName Win32_OperatingSystem", "the edition and build", "The operating system",
             used="the windows fact", docs=f"{_LEARN}/windows/win32/cimwin32prov/win32-operatingsystem"),
        Call("Get-ItemProperty", "the registry's CurrentVersion: the release (DisplayVersion) and revision (UBR)",
             "The operating system", used="the windows fact",
             docs=f"{_LEARN}/powershell/module/microsoft.powershell.management/get-itemproperty{_PS51}"),
        Call("Get-Service -Name vmms", "the Virtual Machine Management service", "Services", used="the vmms fact",
             docs=f"{_LEARN}/powershell/module/microsoft.powershell.management/get-service{_PS51}"),
        Call("Get-Module -ListAvailable -Name Hyper-V", "whether the module is installed", "PowerShell modules",
             used="the module fact", docs=f"{_LEARN}/powershell/module/microsoft.powershell.core/get-module{_PS51}"),
        Call("Import-Module -Name Hyper-V", "the module loaded", "PowerShell modules", used="before every read and change",
             docs=f"{_LEARN}/powershell/module/microsoft.powershell.core/import-module{_PS51}"),
        Call("Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V -All", "Hyper-V turned on (then a "
             "restart)", "Turning features on", docs=f"{_LEARN}/powershell/module/dism/enable-windowsoptionalfeature",
             writes=True),
        Call("Start-Service -Name vmms", "the Virtual Machine Management service started", "Services",
             docs=f"{_LEARN}/powershell/module/microsoft.powershell.management/start-service{_PS51}", writes=True),
    ),
    verified=VERIFIED)

APIS = (HYPERV_MODULE, WINDOWS_SYSTEM)
