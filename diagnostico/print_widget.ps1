# Tira um print só da área do widget (para conferir o visual).
param([string]$Saida)
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System; using System.Runtime.InteropServices;
public class Jan {
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr FindWindowW(string c, string t);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  public struct RECT { public int L, T, R, B; }
}
'@
[Jan]::SetProcessDPIAware() | Out-Null
$h = [Jan]::FindWindowW("PainelBateriasWidget", [NullString]::Value)
if ($h -eq [IntPtr]::Zero) { 'widget não encontrado'; exit 1 }
$r = New-Object Jan+RECT
[Jan]::GetWindowRect($h, [ref]$r) | Out-Null
$m = 40
$w = $r.R - $r.L + 2*$m; $hh = $r.B - $r.T + 2*$m
$bmp = New-Object System.Drawing.Bitmap $w, $hh
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($r.L - $m, $r.T - $m, 0, 0, $bmp.Size)
$bmp.Save($Saida)
"janela em $($r.L),$($r.T) tamanho $($r.R-$r.L)x$($r.B-$r.T)"
