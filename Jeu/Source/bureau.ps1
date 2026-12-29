# bureau.ps1 <dossier> <options...> : joue un essai de l'application sur un bureau Windows separe, invisible, en priorite basse. 400 s au plus.
param([Parameter(Mandatory)][string]$Dossier, [Parameter(ValueFromRemainingArguments)][string[]]$Options)
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class BureauSepare
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct Depart { public int cb; public string r1, bureau, titre; public int x, y, l, h, cx, cy, remplir, drapeaux; public short montrer, r2; public IntPtr r3, entree, sortie, erreur; }
    [StructLayout(LayoutKind.Sequential)]
    struct Infos { public IntPtr processus, fil; public int id, idFil; }
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern IntPtr CreateDesktopW(string nom, IntPtr a, IntPtr b, int c, uint droits, IntPtr d);
    [DllImport("user32.dll")] static extern bool CloseDesktop(IntPtr b);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool CreateProcessW(string appli, string ligne, IntPtr a, IntPtr b, bool herite, uint drapeaux, IntPtr env, string dossier, ref Depart d, out Infos i);
    [DllImport("kernel32.dll")] static extern uint WaitForSingleObject(IntPtr h, uint ms);
    [DllImport("kernel32.dll")] static extern bool TerminateProcess(IntPtr h, uint code);
    [DllImport("kernel32.dll")] static extern bool GetExitCodeProcess(IntPtr h, out uint code);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    const uint TousDroits = 0x01FF, PrioriteBasse = 0x4000, Expire = 0x102;
    public static string Jouer(string exe, string arguments, uint ms)
    {
        const string Nom = "valmyr_essais";
        IntPtr b = CreateDesktopW(Nom, IntPtr.Zero, IntPtr.Zero, 0, TousDroits, IntPtr.Zero);
        if (b == IntPtr.Zero) return "bureau refuse, erreur " + Marshal.GetLastWin32Error();
        var d = new Depart(); d.cb = Marshal.SizeOf(typeof(Depart)); d.bureau = "winsta0\\" + Nom;
        Infos i;
        if (!CreateProcessW(exe, "\"" + exe + "\" " + arguments, IntPtr.Zero, IntPtr.Zero, false, PrioriteBasse, IntPtr.Zero, null, ref d, out i)) { int e = Marshal.GetLastWin32Error(); CloseDesktop(b); return "lancement refuse, erreur " + e; }
        uint code; string bilan;
        if (WaitForSingleObject(i.processus, ms) == Expire) { TerminateProcess(i.processus, 124); bilan = "code 124 (trop long)"; }
        else { GetExitCodeProcess(i.processus, out code); bilan = "code " + code; }
        CloseHandle(i.fil); CloseHandle(i.processus); CloseDesktop(b);
        return bilan;
    }
}
'@
New-Item -ItemType Directory -Force $Dossier | Out-Null
$largeur, $hauteur = if ($env:VALMYR_TAILLE) { $env:VALMYR_TAILLE -split 'x' } else { 960, 540 } # par exemple 1920x1080
$exe = Join-Path $PSScriptRoot '..\..\Application\Valmyr.exe' | Resolve-Path
$ligne = "-screen-fullscreen 0 -screen-width $largeur -screen-height $hauteur -logFile `"$Dossier\journal.log`" -sortie `"$Dossier`" -doux $($Options -join ' ')"
[BureauSepare]::Jouer("$exe", $ligne, 400000)
