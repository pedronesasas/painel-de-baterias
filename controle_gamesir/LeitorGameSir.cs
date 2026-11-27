// Ajudante de 32 bits que lê a bateria do GameSir Nova 2 Lite (T4N2) usando a DLL
// do próprio GameSir Connect (sapjoyuniapis_t4n2_x86_*.dll). Só usa funções de leitura:
// SAPJoyUni_Create (abre a biblioteca), SAPJoyUniDevice_GetDeviceInfo (lê id, firmware,
// MAC, bateria e tipo) e SAPJoyUni_Release (fecha). Nada de configuração ou firmware.
//
// Protocolo com o Painel de Baterias (stdin/stdout, uma linha por mensagem):
//   recebe "ler"  -> responde {"ok":true,"bateria":NN,"carregando":false,...} ou {"ok":false,...}
//   stdin fechado -> libera a DLL e sai.
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;

static class LeitorGameSir
{
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    delegate void CbMudanca(IntPtr device, int status, int deviceId, IntPtr ctx, IntPtr x4, IntPtr x5);

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    delegate void CbVazio();   // cdecl: quem chama limpa a pilha, então ignorar argumentos é seguro

    [StructLayout(LayoutKind.Sequential, Pack = 4)]
    struct Atributos
    {
        public uint size;
        public IntPtr pcwszName;
        [MarshalAs(UnmanagedType.ByValArray, SizeConst = 16)] public ushort[] vid;
        [MarshalAs(UnmanagedType.ByValArray, SizeConst = 16)] public ushort[] pid;
        public IntPtr pfnEvtFirmwareUpdate;
        public IntPtr pfnEvtDeviceChange;
        public IntPtr pfnEvtGamepadStateNotfication;
        public IntPtr pvContext;
    }

    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    struct InfoAparelho
    {
        public byte id;
        public byte fw0, fw1;
        [MarshalAs(UnmanagedType.ByValArray, SizeConst = 6)] public byte[] mac;
        public byte battery;
        public byte type;
    }

    [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern IntPtr LoadLibraryW(string caminho);
    [DllImport("kernel32", CharSet = CharSet.Unicode)]
    static extern bool SetDllDirectoryW(string pasta);
    [DllImport("kernel32", CharSet = CharSet.Ansi)]
    static extern IntPtr GetProcAddress(IntPtr mod, string nome);

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    delegate int FnCreate(ref Atributos a, IntPtr saida);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    delegate int FnInfo(IntPtr device, ref InfoAparelho info);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    delegate void FnRelease(IntPtr x);

    static readonly object trava = new object();
    static IntPtr aparelho = IntPtr.Zero;
    static bool conectado = false;
    static CbMudanca cbMudanca;      // referências vivas para o GC não recolher
    static CbVazio cbVazio;

    static void Responder(string json)
    {
        lock (trava) { Console.Out.WriteLine(json); Console.Out.Flush(); }
    }

    static int Main(string[] args)
    {
        if (args.Length < 1 || !File.Exists(args[0]))
        {
            Responder("{\"ok\":false,\"erro\":\"dll nao encontrada\"}");
            return 1;
        }
        string dll = args[0];
        SetDllDirectoryW(Path.GetDirectoryName(dll));
        IntPtr mod = LoadLibraryW(dll);
        if (mod == IntPtr.Zero)
        {
            Responder("{\"ok\":false,\"erro\":\"LoadLibrary " + Marshal.GetLastWin32Error() + "\"}");
            return 1;
        }
        var create = (FnCreate)Marshal.GetDelegateForFunctionPointer(GetProcAddress(mod, "SAPJoyUni_Create"), typeof(FnCreate));
        var info = (FnInfo)Marshal.GetDelegateForFunctionPointer(GetProcAddress(mod, "SAPJoyUniDevice_GetDeviceInfo"), typeof(FnInfo));
        var release = (FnRelease)Marshal.GetDelegateForFunctionPointer(GetProcAddress(mod, "SAPJoyUni_Release"), typeof(FnRelease));

        cbMudanca = (dev, status, devId, ctx, x4, x5) =>
        {
            lock (trava) { aparelho = status != 0 ? dev : IntPtr.Zero; conectado = status != 0; }
            Responder("{\"evento\":\"" + (status != 0 ? "conectou" : "desconectou") + "\",\"id\":" + devId
                      + ",\"status\":" + status + ",\"ptr\":" + dev.ToInt64() + ",\"ctx\":" + ctx.ToInt64() + ",\"x4\":" + x4.ToInt64() + ",\"x5\":" + x5.ToInt64() + "}");
        };
        cbVazio = () => { };

        var a = new Atributos();
        a.size = (uint)Marshal.SizeOf(typeof(Atributos));
        a.pcwszName = Marshal.StringToHGlobalAnsi("GameSirConnect");
        a.vid = new ushort[16];
        a.pid = new ushort[16];
        a.vid[0] = 0x3537;
        // PIDs que o GameSir Connect passa para esta DLL + o do receptor no modo atual (0x1098)
        ushort[] pids = { 0x100F, 0x1141, 0x105A, 0x1098 };
        for (int i = 0; i < pids.Length; i++) a.pid[i] = pids[i];
        a.pfnEvtFirmwareUpdate = Marshal.GetFunctionPointerForDelegate(cbVazio);
        a.pfnEvtDeviceChange = Marshal.GetFunctionPointerForDelegate(cbMudanca);
        a.pfnEvtGamepadStateNotfication = IntPtr.Zero;
        a.pvContext = IntPtr.Zero;

        IntPtr saida = Marshal.AllocHGlobal(IntPtr.Size);
        Marshal.WriteIntPtr(saida, IntPtr.Zero);
        int r = create(ref a, saida);
        Responder("{\"evento\":\"iniciou\",\"status\":" + r + "}");
        if (r != 0) return 2;

        string linha;
        while ((linha = Console.In.ReadLine()) != null)
        {
            if (linha.Trim() != "ler") continue;
            IntPtr dev;
            bool con;
            lock (trava) { dev = aparelho; con = conectado; }
            if (!con)
            {
                Responder("{\"ok\":false,\"erro\":\"sem controle\"}");
                continue;
            }
            var inf = new InfoAparelho();
            inf.mac = new byte[6];
            int st;
            try { st = info(dev, ref inf); }
            catch (Exception e) { Responder("{\"ok\":false,\"erro\":\"" + e.GetType().Name + "\"}"); continue; }
            if (st != 0)
            {
                Responder("{\"ok\":false,\"erro\":\"status " + st + "\"}");
                continue;
            }
            bool carregando = inf.battery == 255;
            int nivel = carregando ? -1 : Math.Min(100, (int)inf.battery);
            Responder("{\"ok\":true,\"bateria\":" + nivel + ",\"carregando\":" + (carregando ? "true" : "false")
                      + ",\"bruto\":" + inf.battery + ",\"tipo\":" + inf.type
                      + ",\"firmware\":\"" + inf.fw0.ToString("x2") + inf.fw1.ToString("x2") + "\"}");
        }
        try { release(Marshal.ReadIntPtr(saida)); } catch { }
        return 0;
    }
}
