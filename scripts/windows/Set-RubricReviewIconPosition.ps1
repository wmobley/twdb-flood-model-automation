<#
.SYNOPSIS
Moves the "TWDB Rubric Review" desktop shortcut to the top-right corner of the signed-in user's desktop.
.DESCRIPTION
Windows has no setting for where a desktop icon sits; the position lives in each user's desktop view. This script
runs inside the user's own session (Install-RubricReview.ps1 registers it to run hidden at every sign-in, so it also
follows the screen size of each Remote Desktop connection) and asks the desktop's IFolderView to place the item. If
the desktop is set to auto-arrange, auto-arrange is turned off first, since it would ignore the position.
It waits up to -WaitSeconds for Explorer's desktop to appear and writes one line to
%LOCALAPPDATA%\twdb-review\icon-position.log. It never fails the sign-in: errors are logged and the script exits.
.EXAMPLE
.\Set-RubricReviewIconPosition.ps1
#>
#requires -Version 5.1
[CmdletBinding()]
param(
    [string]$ItemName = 'TWDB Rubric Review.lnk',
    [int]$WaitSeconds = 90
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$source = @'
using System;
using System.Runtime.InteropServices;

namespace TwdbDesktop {
    [ComImport, Guid("85CB6900-4D95-11CF-960C-0080C7F4EE85"), InterfaceType(ComInterfaceType.InterfaceIsDual)]
    interface IShellWindows {
        int get_Count(); void Item(); void _NewEnum(); void Register(); void RegisterPending(); void Revoke();
        void OnNavigate(); void OnActivated();
        [return: MarshalAs(UnmanagedType.IDispatch)]
        object FindWindowSW(ref object pvarLoc, ref object pvarLocRoot, int swClass, out int phwnd, int swfwOptions);
    }

    [ComImport, Guid("6D5140C1-7436-11CE-8034-00AA006009FA"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IServiceProvider {
        [return: MarshalAs(UnmanagedType.IUnknown)]
        object QueryService(ref Guid guidService, ref Guid riid);
    }

    [ComImport, Guid("000214E2-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IShellBrowser {
        void GetWindow(); void ContextSensitiveHelp(); void InsertMenusSB(); void SetMenuSB(); void RemoveMenusSB();
        void SetStatusTextSB(); void EnableModelessSB(); void TranslateAcceleratorSB(); void BrowseObject();
        void GetViewStateStream(); void GetControlWindow(); void SendControlMsg();
        [return: MarshalAs(UnmanagedType.IUnknown)]
        object QueryActiveShellView();
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct POINT { public int X; public int Y; }

    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }

    [ComImport, Guid("1AF3A467-214F-4298-908E-06B03E0B39F9"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IFolderView2 {
        void GetCurrentViewMode(); void SetCurrentViewMode(); void GetFolder();
        IntPtr Item(int iItemIndex);
        int ItemCount(int uFlags);
        void Items(); void GetSelectionMarkedItem(); void GetFocusedItem();
        POINT GetItemPosition(IntPtr pidl);
        POINT GetSpacing();
        void GetDefaultSpacing();
        [PreserveSig] int GetAutoArrange();
        void SelectItem();
        void SelectAndPositionItems(int cidl, [MarshalAs(UnmanagedType.LPArray)] IntPtr[] apidl,
            [MarshalAs(UnmanagedType.LPArray)] POINT[] apt, int dwFlags);
        void SetGroupBy(); void GetGroupBy(); void SetViewProperty(); void GetViewProperty();
        void SetTileViewProperties(); void SetExtendedTileViewProperties(); void SetText();
        void SetCurrentFolderFlags(int dwMask, int dwFlags);
    }

    public static class Desktop {
        const int SWC_DESKTOP = 8, SWFO_NEEDDISPATCH = 1, SVGIO_ALLVIEW = 2, SVSI_POSITIONITEM = 0x80;
        const int FWF_AUTOARRANGE = 1, SPI_GETWORKAREA = 0x30, SIGDN_PARENTRELATIVEPARSING = unchecked((int)0x80018001);
        static readonly Guid SID_STopLevelBrowser = new Guid("4C96BE40-915C-11CF-99D3-00AA004AE837");

        [DllImport("shell32.dll", CharSet = CharSet.Unicode, PreserveSig = false)]
        static extern void SHGetNameFromIDList(IntPtr pidl, int sigdnName, out IntPtr ppszName);
        [DllImport("user32.dll")] static extern bool SystemParametersInfo(int uiAction, int uiParam, ref RECT pvParam, int fWinIni);
        [DllImport("user32.dll")] static extern bool ScreenToClient(IntPtr hWnd, ref POINT lpPoint);
        [DllImport("user32.dll")] static extern IntPtr FindWindowEx(IntPtr parent, IntPtr after, string cls, string title);
        [DllImport("user32.dll")] static extern IntPtr GetShellWindow();

        const int SIGDN_NORMALDISPLAY = 0;
        static string Name(IntPtr pidl, int sigdn) {
            IntPtr name;
            try { SHGetNameFromIDList(pidl, sigdn, out name); } catch (COMException) { return null; }
            try { return Marshal.PtrToStringUni(name); } finally { Marshal.FreeCoTaskMem(name); }
        }

        static IFolderView2 View() {
            var shellWindows = (IShellWindows)Activator.CreateInstance(Type.GetTypeFromCLSID(new Guid("9BA05972-F6A8-11CF-A442-00A0C90A8F39")));
            object loc = 0, root = null; int hwnd;  // CSIDL_DESKTOP; root is VT_EMPTY
            object disp = shellWindows.FindWindowSW(ref loc, ref root, SWC_DESKTOP, out hwnd, SWFO_NEEDDISPATCH);
            if (disp == null) throw new InvalidOperationException("The desktop is not ready yet.");
            Guid sid = SID_STopLevelBrowser, iid = typeof(IShellBrowser).GUID;
            var browser = (IShellBrowser)((IServiceProvider)disp).QueryService(ref sid, ref iid);
            return (IFolderView2)browser.QueryActiveShellView();
        }

        // Returns "moved to X,Y" or throws; "missing" when the shortcut is not on this user's desktop.
        public static string MoveToTopRight(string itemName) {
            IFolderView2 view = View();
            IntPtr target = IntPtr.Zero;
            string shown = System.IO.Path.GetFileNameWithoutExtension(itemName);
            int count = view.ItemCount(SVGIO_ALLVIEW);
            for (int i = 0; i < count && target == IntPtr.Zero; i++) {
                IntPtr pidl = view.Item(i);
                if (string.Equals(Name(pidl, SIGDN_PARENTRELATIVEPARSING), itemName, StringComparison.OrdinalIgnoreCase)
                    || string.Equals(Name(pidl, SIGDN_NORMALDISPLAY), shown, StringComparison.OrdinalIgnoreCase)) target = pidl;
                else Marshal.FreeCoTaskMem(pidl);
            }
            if (target == IntPtr.Zero) return "missing";
            try {
                if (view.GetAutoArrange() == 0) view.SetCurrentFolderFlags(FWF_AUTOARRANGE, 0);
                POINT spacing = view.GetSpacing();
                RECT work = new RECT(); SystemParametersInfo(SPI_GETWORKAREA, 0, ref work, 0);
                POINT pt = new POINT { X = work.Right - spacing.X - 8, Y = work.Top + 8 };
                // icon positions are in the desktop list view's client coordinates
                IntPtr defView = FindWindowEx(GetShellWindow(), IntPtr.Zero, "SHELLDLL_DefView", null);
                IntPtr list = defView == IntPtr.Zero ? IntPtr.Zero : FindWindowEx(defView, IntPtr.Zero, "SysListView32", null);
                if (list != IntPtr.Zero) ScreenToClient(list, ref pt);
                view.SelectAndPositionItems(1, new[] { target }, new[] { pt }, SVSI_POSITIONITEM);
                POINT now = view.GetItemPosition(target);
                return "moved to " + now.X + "," + now.Y + " (work area " + work.Right + "x" + work.Bottom + ")";
            } finally { Marshal.FreeCoTaskMem(target); }
        }
    }
}
'@

$logDir = Join-Path $env:LOCALAPPDATA 'twdb-review'
function Write-Log([string]$Message) {
    try {
        [void](New-Item -ItemType Directory -Force -Path $logDir)
        Add-Content -LiteralPath (Join-Path $logDir 'icon-position.log') -Value ("{0:s} {1}" -f (Get-Date), $Message)
    } catch { }
}

try {
    Add-Type -TypeDefinition $source -Language CSharp
    $deadline = (Get-Date).AddSeconds($WaitSeconds)
    while ($true) {
        try {
            $result = [TwdbDesktop.Desktop]::MoveToTopRight($ItemName)
            if ($result -ne 'missing' -or (Get-Date) -gt $deadline) { break }
        } catch {
            if ((Get-Date) -gt $deadline) { throw }
        }
        Start-Sleep -Seconds 3   # Explorer is still starting, or the shortcut has not appeared yet
    }
    Write-Log "$ItemName $result"
    if ($result -eq 'missing') { exit 1 }
} catch {
    Write-Log "$ItemName not moved: $($_.Exception.Message)"
    exit 1
}
