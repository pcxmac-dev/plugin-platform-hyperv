"""The PowerShell the Hyper-V plugin runs, through the library's machines.windows.PowerShell (windowless, given as
-EncodedCommand, a failure coming back as one line of its own words): one read of everything the platform's page shows,
and each change, the VM always named by its Id and every value given as a quoted string (windows.quote).

The read asks nothing of Hyper-V that needs rights before it knows it may: the rights (elevated, a member of Hyper-V
Administrators: S-1-5-32-578), the Windows features (Win32_OptionalFeature, readable by anyone), the module and the
Virtual Machine Management service (vmms) first; then the host, the VMs, the switches and the checkpoints, a denial
coming back as `Failed` beside the rest. Windows PowerShell 5.1's ConvertTo-Json gives an enum as a number and a date as
"/Date(...)/": every value is turned into a string or a number here, and nothing is nested deeper than the library's
json() reads (-Depth 5)."""
from __future__ import annotations

from liminal_libs.machines.windows import quote

READ_MARK = "# liminal-hyperv: read"
ASKED = "LIMINAL-ASKED: "  # a change's line: Hyper-V asked a question first (a locked VM shut down), nothing was changed
RESULT = "LIMINAL-RESULT: "  # a change's line: what it made (a checkpoint's name)
GROUP_SID = "S-1-5-32-578"  # Hyper-V Administrators, in every language

READ = READ_MARK + r"""
$principal = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
$cv = Get-ItemProperty -Path 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' -ErrorAction SilentlyContinue
$out = [ordered]@{
    Elevated = $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    Group = $principal.IsInRole([Security.Principal.SecurityIdentifier]'""" + GROUP_SID + r"""')
    Windows = $null
    Hypervisor = $null
    Features = @()
    FeaturesRead = $false
    Module = $false
    Service = $null
    Failed = $null
    FailedType = $null
    Host = $null
    VMs = @()
    Switches = @()
    Checkpoints = @()
}
try {
    $os = Get-CimInstance -ClassName Win32_OperatingSystem -ErrorAction Stop
    $out.Windows = [pscustomobject]@{ Caption = [string]$os.Caption; Build = [string]$os.BuildNumber
        Release = [string]$cv.DisplayVersion; Revision = [string]$cv.UBR; Kind = [string]$cv.InstallationType }
} catch { }
try { $out.Hypervisor = [bool](Get-CimInstance -ClassName Win32_ComputerSystem -ErrorAction Stop).HypervisorPresent } catch { }
try {
    $out.Features = @(Get-CimInstance -ClassName Win32_OptionalFeature -Filter "Name LIKE 'Microsoft-Hyper-V%'" -ErrorAction Stop |
        ForEach-Object { [pscustomobject]@{ Name = [string]$_.Name; State = [int]$_.InstallState; Title = [string]$_.Caption } })
    $out.FeaturesRead = $true
} catch { }
$out.Module = [bool](Get-Module -ListAvailable -Name Hyper-V)
$svc = Get-Service -Name vmms -ErrorAction SilentlyContinue
if ($svc) { $out.Service = [pscustomobject]@{ Status = $svc.Status.ToString(); StartType = $svc.StartType.ToString() } }
if ($out.Module -and $svc -and $svc.Status.ToString() -eq 'Running') {
    try {
        Import-Module -Name Hyper-V -ErrorAction Stop
        $h = Get-VMHost -ErrorAction Stop
        $default = ''
        try { $default = [string](Get-VMHostSupportedVersion -Default -ErrorAction Stop).Version } catch { }
        $out.Host = [pscustomobject]@{ Name = [string]$h.ComputerName; Processors = [int]$h.LogicalProcessorCount
            Memory = [int64]$h.MemoryCapacity; VmPath = [string]$h.VirtualMachinePath; DiskPath = [string]$h.VirtualHardDiskPath
            EnhancedSession = [bool]$h.EnableEnhancedSessionMode; NumaSpanning = [bool]$h.NumaSpanningEnabled; DefaultVersion = $default }
        $all = @(Get-VM -ErrorAction Stop)
        $out.VMs = @($all | ForEach-Object {
            $vm = $_
            $nets = @($vm.NetworkAdapters | ForEach-Object {
                ([string]$_.SwitchName) + '|' + ((@($_.IPAddresses) | ForEach-Object { [string]$_ }) -join ',') }) -join ';'
            [pscustomobject]@{ Id = [string]$vm.Id; Name = [string]$vm.Name; State = $vm.State.ToString(); Status = [string]$vm.Status
                Cpu = [int]$vm.CPUUsage; Processors = [int]$vm.ProcessorCount; Assigned = [int64]$vm.MemoryAssigned
                Demand = [int64]$vm.MemoryDemand; Startup = [int64]$vm.MemoryStartup; Dynamic = [bool]$vm.DynamicMemoryEnabled
                Minimum = [int64]$vm.MemoryMinimum; Maximum = [int64]$vm.MemoryMaximum; Uptime = [int64]$vm.Uptime.TotalSeconds
                Generation = [int]$vm.Generation; Version = [string]$vm.Version; CheckpointType = [string]$vm.CheckpointType
                Heartbeat = [string]$vm.Heartbeat; Notes = [string]$vm.Notes; Parent = [string]$vm.ParentSnapshotName; Networks = $nets } })
        $out.Switches = @(Get-VMSwitch -ErrorAction Stop | ForEach-Object {
            [pscustomobject]@{ Id = [string]$_.Id; Name = [string]$_.Name; Type = $_.SwitchType.ToString()
                Adapter = [string]$_.NetAdapterInterfaceDescription; Shared = [bool]$_.AllowManagementOS; Notes = [string]$_.Notes } })
        if ($all.Count) {
            $out.Checkpoints = @($all | Get-VMSnapshot -ErrorAction Stop | ForEach-Object {
                [pscustomobject]@{ Id = [string]$_.Id; VmId = [string]$_.VMId; VmName = [string]$_.VMName; Name = [string]$_.Name
                    Type = $_.SnapshotType.ToString(); Created = $_.CreationTime.ToUniversalTime().ToString('s') + 'Z'
                    Parent = [string]$_.ParentSnapshotName } })
        }
    } catch {
        $out.Failed = $_.Exception.Message
        $out.FailedType = $_.Exception.GetType().FullName
    }
}
[pscustomobject]$out
"""

# every change: no confirmation prompt of PowerShell's own (the page confirmed it), Hyper-V's module, the VM by its Id
CHANGE = "$ConfirmPreference = 'None'\nImport-Module -Name Hyper-V -ErrorAction Stop\n"


def the_vm(vm_id: str) -> str:
    return f"$vm = Get-VM -Id {quote(vm_id)} -ErrorAction Stop\n"


def start(vm_id: str, resume: bool = False) -> str:
    """A VM that is off or saved started; a paused one resumed."""
    return CHANGE + the_vm(vm_id) + ("Resume-VM" if resume else "Start-VM") + " -VM $vm -Confirm:$false"


def stop(vm_id: str, force: bool = False) -> str:
    """A VM shut down through its guest (Hyper-V's shutdown integration service). Hyper-V asks first when the VM is
    locked or someone is signed in to it, which a windowless PowerShell cannot answer: that question comes back as the
    ASKED line (nothing changed), and `force` (Stop-VM -Force: five minutes for its programs to save) answers it. The
    lines a change says are output (Write-Output), never the console's own, so an elevated run's file holds them too."""
    return CHANGE + the_vm(vm_id) + (
        "try { Stop-VM -VM $vm" + (" -Force" if force else "") + " -Confirm:$false -ErrorAction Stop } catch {\n"
        "    $e = $_.Exception\n"
        "    $asked = ($e -is [System.Management.Automation.PSInvalidOperationException]) -or "
        "($e.InnerException -is [System.Management.Automation.PSInvalidOperationException]) -or "
        "([string]$_.FullyQualifiedErrorId -like 'PSInvalidOperationException*')\n"
        "    if (-not $asked) { throw }\n"
        f"    Write-Output ('{ASKED}' + $e.Message)\n}}")


def turn_off(vm_id: str) -> str:
    """A VM's power cut: nothing in it is asked to close."""
    return CHANGE + the_vm(vm_id) + "Stop-VM -VM $vm -TurnOff -Force -Confirm:$false"


def save(vm_id: str) -> str:
    """A VM's memory written to disk, the VM stopped (Start goes on from there)."""
    return CHANGE + the_vm(vm_id) + "Save-VM -VM $vm -Confirm:$false"


def checkpoint(vm_id: str, title: str | None = None) -> str:
    """A checkpoint of the VM made (of the type its settings say), its name said back on the RESULT line."""
    named = f" -SnapshotName {quote(title)}" if title else ""
    return (CHANGE + the_vm(vm_id) + f"$s = Checkpoint-VM -VM $vm{named} -Passthru -Confirm:$false\n"
            f"Write-Output ('{RESULT}' + [string]$s.Name)")


def restore(vm_id: str, checkpoint_id: str) -> str:
    """The VM restored to one of its checkpoints, by the checkpoint's Id; a running or paused VM turned off first (as
    Hyper-V Manager's Revert does)."""
    return (CHANGE + the_vm(vm_id)
            + f"$s = @(Get-VMSnapshot -VM $vm -ErrorAction Stop | Where-Object {{ [string]$_.Id -eq {quote(checkpoint_id)} }})\n"
            "if ($s.Count -ne 1) { throw 'that checkpoint is not there any more' }\n"
            "if (@('Running', 'Paused') -contains $vm.State.ToString()) { Stop-VM -VM $vm -TurnOff -Force -Confirm:$false }\n"
            "Restore-VMSnapshot -VMSnapshot $s[0] -Confirm:$false")
