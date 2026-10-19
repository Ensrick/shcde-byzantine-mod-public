using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;

namespace ByzantineSelfTest
{
    /// <summary>Read-only identity of the calling thread's desktop; never opens or switches desktops.</summary>
    internal static class PrivateDesktopIdentity
    {
        private const int UserObjectName = 2;
        private const int InsufficientBuffer = 122;
        private const uint MaximumNameBytes = 1024;

        internal static string CurrentThreadDesktopName()
        {
            // GetThreadDesktop returns a borrowed handle: it must never be passed to CloseDesktop.
            IntPtr desktop = GetThreadDesktop(GetCurrentThreadId());
            if (desktop == IntPtr.Zero)
                throw new Win32Exception(Marshal.GetLastWin32Error(), "GetThreadDesktop failed.");

            bool emptyRead = GetUserObjectInformationW(desktop, UserObjectName, null, 0, out uint required);
            int error = Marshal.GetLastWin32Error();
            if (emptyRead || error != InsufficientBuffer)
                throw new Win32Exception(error, "The desktop name size query did not report a required buffer.");
            if (required < 2 || required > MaximumNameBytes || (required & 1) != 0)
                throw new InvalidOperationException("The desktop name exceeds the bounded UTF-16 identity buffer.");

            var bytes = new byte[(int)required];
            if (!GetUserObjectInformationW(desktop, UserObjectName, bytes, required, out uint written))
                throw new Win32Exception(Marshal.GetLastWin32Error(), "GetUserObjectInformationW(UOI_NAME) failed.");
            if (written < 2 || written > required || (written & 1) != 0 ||
                bytes[(int)written - 2] != 0 || bytes[(int)written - 1] != 0)
                throw new InvalidOperationException("The desktop name is not a bounded, terminated UTF-16 value.");
            string name = new UnicodeEncoding(false, false, true).GetString(bytes, 0, (int)written - 2);
            if (name.Length == 0 || name.IndexOf('\0') >= 0)
                throw new InvalidOperationException("The desktop name is empty or contains an embedded terminator.");
            return name;
        }

        [DllImport("kernel32.dll", ExactSpelling = true)]
        private static extern uint GetCurrentThreadId();

        [DllImport("user32.dll", ExactSpelling = true, SetLastError = true)]
        private static extern IntPtr GetThreadDesktop(uint threadId);

        [DllImport("user32.dll", ExactSpelling = true, CharSet = CharSet.Unicode, SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool GetUserObjectInformationW(IntPtr desktop, int index,
            [Out] byte[] information, uint length, out uint needed);
    }
}
