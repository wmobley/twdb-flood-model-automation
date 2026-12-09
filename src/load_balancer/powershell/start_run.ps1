# Starts one HEC-RAS plan or HEC-HMS run detached from this session and returns at once; poll_run.ps1 follows it.
param(
    [Parameter(Mandatory)][ValidateSet('ras', 'hms')][string]$Kind,
    [Parameter(Mandatory)][string]$Exe,
    [Parameter(Mandatory)][string]$Target,  # .prj (HEC-RAS) or .hms (HEC-HMS)
    [Parameter(Mandatory)][string]$Unit     # plan file (HEC-RAS) or simulation run name (HEC-HMS)
)
$ErrorActionPreference = 'Stop'
function Q([string]$s) { "'" + $s.Replace("'", "''") + "'" }
$started = (Get-Date).ToUniversalTime()
$dir = Join-Path $env:TEMP ('rubric-run-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $dir | Out-Null
$exitFile = Join-Path $dir 'exit.txt'

if ($Kind -eq 'ras') {
    $body = '$p = Start-Process -FilePath {0} -ArgumentList @(''-c'', {1}, {2}) -WindowStyle Hidden -PassThru -Wait' -f (Q $Exe), (Q ('"' + $Target + '"')), (Q ('"' + $Unit + '"'))
} else {
    $py = Join-Path $dir 'run.py'
    $out = Join-Path $dir 'out.txt'
    @(
        'from hms.model import Project'
        ('project = Project.open(r"{0}")' -f $Target)
        ('project.computeRun("{0}")' -f $Unit)
        'project.close()'
    ) | Set-Content -LiteralPath $py -Encoding ASCII
    $cmdline = '""' + $Exe + '" -script "' + $py + '" > "' + $out + '" 2>&1"'
    $body = '$p = Start-Process -FilePath cmd.exe -ArgumentList @(''/c'', {0}) -WindowStyle Hidden -PassThru -Wait' -f (Q $cmdline)
}
$wrapper = Join-Path $dir 'wrapper.ps1'
($body + "`r`n" + ('Set-Content -LiteralPath {0} -Value $p.ExitCode' -f (Q $exitFile))) | Set-Content -LiteralPath $wrapper -Encoding UTF8

$command = 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "' + $wrapper + '"'
$station = $null
if ([Environment]::UserInteractive) {
    # Local mode, inside a user's RDP session. Ras.exe started on a visible desktop shows its Terms and Conditions
    # dialog every time and never remembers the answer, which would stop every plan until someone clicks. Started on
    # a private window station that is not visible (as services and remote WinRM runs are), it computes without the
    # dialog and nothing appears on the user's screen. The station is created under the user's own account.
    Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Threading;

public static class HiddenStation {
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFO {
        public int cb; public string lpReserved; public string lpDesktop; public string lpTitle;
        public int dwX, dwY, dwXSize, dwYSize, dwXCountChars, dwYCountChars, dwFillAttribute, dwFlags;
        public short wShowWindow, cbReserved2; public IntPtr lpReserved2, hStdInput, hStdOutput, hStdError;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct PROCESS_INFORMATION { public IntPtr hProcess, hThread; public int dwProcessId, dwThreadId; }

    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern IntPtr CreateWindowStation(string name, int flags, int access, IntPtr sa);
    [DllImport("user32.dll", SetLastError = true)] static extern IntPtr GetProcessWindowStation();
    [DllImport("user32.dll", SetLastError = true)] static extern bool SetProcessWindowStation(IntPtr station);
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern IntPtr CreateDesktop(string name, IntPtr device, IntPtr mode, int flags, int access, IntPtr sa);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool CreateProcess(string app, string cmd, IntPtr pa, IntPtr ta, bool inherit, int flags,
        IntPtr env, string dir, ref STARTUPINFO si, out PROCESS_INFORMATION pi);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr handle);

    const int GENERIC_ALL = 0x10000000, CREATE_NEW_CONSOLE = 0x10, CREATE_BREAKAWAY_FROM_JOB = 0x01000000;

    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool GetUserObjectInformation(IntPtr obj, int index, System.Text.StringBuilder info, int length, out int needed);

    static Win32Exception Fail(string call) {
        int code = Marshal.GetLastWin32Error();
        return new Win32Exception(code, call + " failed: " + new Win32Exception(code).Message + " (" + code + ")");
    }

    // Where the last Start put the process: "station:<name>\Default" or "desktop:<station>\<name>".
    public static string Where;

    // Starts commandLine out of sight and returns its process id: on a new non-visible window station when the
    // account may create one, otherwise on a new hidden desktop in the current station. Either lives as long as a
    // process is attached to it, so it disappears when the compute ends.
    public static int Start(string name, string commandLine, string directory) {
        string target;
        IntPtr station = CreateWindowStation(name, 0, GENERIC_ALL, IntPtr.Zero);
        if (station != IntPtr.Zero) {
            IntPtr original = GetProcessWindowStation();
            if (!SetProcessWindowStation(station)) throw Fail("SetProcessWindowStation");
            IntPtr stationDesktop;
            try { stationDesktop = CreateDesktop("Default", IntPtr.Zero, IntPtr.Zero, 0, GENERIC_ALL, IntPtr.Zero); }
            finally { SetProcessWindowStation(original); }
            if (stationDesktop == IntPtr.Zero) throw Fail("CreateDesktop");
            target = name + "\\Default"; Where = "station:" + target;
        } else {
            // Ordinary users may not create window stations (access denied); a desktop in their own station is allowed.
            if (CreateDesktop(name, IntPtr.Zero, IntPtr.Zero, 0, GENERIC_ALL, IntPtr.Zero) == IntPtr.Zero) throw Fail("CreateDesktop");
            var current = new System.Text.StringBuilder(256); int needed;
            GetUserObjectInformation(GetProcessWindowStation(), 2 /* UOI_NAME */, current, current.Capacity * 2, out needed);
            target = current + "\\" + name; Where = "desktop:" + target;
        }
        var si = new STARTUPINFO { cb = Marshal.SizeOf(typeof(STARTUPINFO)), lpDesktop = target };
        PROCESS_INFORMATION pi;
        // Break away from any job (e.g. the notebook kernel's) so the compute outlives this script, as before.
        if (!CreateProcess(null, commandLine, IntPtr.Zero, IntPtr.Zero, false, CREATE_NEW_CONSOLE | CREATE_BREAKAWAY_FROM_JOB,
                IntPtr.Zero, directory, ref si, out pi)
            && !CreateProcess(null, commandLine, IntPtr.Zero, IntPtr.Zero, false, CREATE_NEW_CONSOLE,
                IntPtr.Zero, directory, ref si, out pi))
            throw Fail("CreateProcess");
        Thread.Sleep(3000);  // let the process attach to the desktop before this script's handles close
        CloseHandle(pi.hThread); CloseHandle(pi.hProcess);
        return pi.dwProcessId;
    }
}
'@
    $processId = [HiddenStation]::Start('twdb-' + [guid]::NewGuid().ToString('N').Substring(0, 12), $command, $dir)
    $station = [HiddenStation]::Where
} else {
    # Remote (WinRM): a WMI-created process lives outside the remoting session, so it keeps running between polls.
    $created = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $command; CurrentDirectory = $dir }
    if ($created.ReturnValue -ne 0) { throw "Could not start the compute process (Win32_Process.Create returned $($created.ReturnValue))" }
    $processId = [int]$created.ProcessId
}
[pscustomobject]@{
    runDir = $dir; processId = $processId; windowStation = $station
    startedUtc = $started.ToString('o'); projectDir = (Split-Path -Parent $Target)
} | ConvertTo-Json -Compress
