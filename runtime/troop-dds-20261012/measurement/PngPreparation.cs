using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

// Offline PNG preparation only. No window, Form, Unity or game assembly is used.
internal sealed class PngPreparation : IDisposable
{
    private MemoryStream? stream;
    private Bitmap? bitmap;
    private BitmapData? locked;
    private bool disposed;
    internal int Width { get; private set; }
    internal int Height { get; private set; }
    internal int Stride => locked?.Stride ?? throw new ObjectDisposedException(nameof(PngPreparation));
    internal bool IsDisposed => disposed;
#if MEASUREMENT_TESTS
    internal static Action<string, object>? Observer;
    private static void Observe(string stage, object owned) => Observer?.Invoke(stage, owned);
#else
    private static void Observe(string stage, object owned) { }
#endif

    internal static PngPreparation Open(byte[] encoded)
    {
        if (encoded.Length < 24 || encoded.Length > 128 * 1024 * 1024 ||
            !encoded.AsSpan(0, 8).SequenceEqual(new byte[] {137,80,78,71,13,10,26,10}) ||
            !encoded.AsSpan(12, 4).SequenceEqual("IHDR"u8))
            throw new InvalidDataException("Bounded PNG header required.");
        uint width = System.Buffers.Binary.BinaryPrimitives.ReadUInt32BigEndian(encoded.AsSpan(16,4));
        uint height = System.Buffers.Binary.BinaryPrimitives.ReadUInt32BigEndian(encoded.AsSpan(20,4));
        if (width is 0 or > 4096 || height is 0 or > 4096)
            throw new InvalidDataException("PNG dimensions exceed the actual 4K measurement bound.");
        var result = new PngPreparation();
        try
        {
            result.stream = new MemoryStream(encoded, writable:false);
            Observe("stream", result.stream);
            // Do not apply embedded colour profiles or choose premultiplied PArgb.
            result.bitmap = new Bitmap(result.stream, useIcm:false);
            Observe("bitmap", result.bitmap);
            if (result.bitmap.RawFormat.Guid != ImageFormat.Png.Guid ||
                result.bitmap.Width != width || result.bitmap.Height != height)
                throw new InvalidDataException("PNG decoder dimensions/format differ from the header.");
            result.Width = checked((int)width); result.Height = checked((int)height);
            result.locked = result.bitmap.LockBits(new Rectangle(0,0,result.Width,result.Height),
                ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            Observe("locked", result);
            return result;
        }
        catch (Exception original)
        {
            try { result.Dispose(); }
            catch (Exception cleanup) { original.Data["png_cleanup_failure"] = cleanup.ToString(); }
            throw;
        }
    }

    internal byte[] ExportRgba()
    {
        if (disposed || locked is null) throw new ObjectDisposedException(nameof(PngPreparation));
        return CopyBgraRows(locked.Scan0, locked.Stride, Width, Height);
    }

    // Scan0 denotes the first logical row. A negative stride advances toward lower
    // addresses; padding is omitted, and only B/R are swapped. Alpha is unchanged.
    internal static byte[] CopyBgraRows(IntPtr scan0, int stride, int width, int height)
    {
        if (scan0 == IntPtr.Zero || width is < 1 or > 4096 || height is < 1 or > 4096 ||
            stride == int.MinValue || Math.Abs(stride) < checked(width * 4))
            throw new InvalidDataException("Invalid bounded straight BGRA row layout.");
        int rowBytes=checked(width*4);
        _ = checked((height-1)*stride);
        byte[] rgba=new byte[checked(rowBytes*height)], row=new byte[rowBytes];
        for (int y=0;y<height;y++)
        {
            Marshal.Copy(IntPtr.Add(scan0,checked(y*stride)),row,0,rowBytes);
            for (int x=0;x<width;x++)
            {
                int source=x*4, target=y*rowBytes+source;
                rgba[target]=row[source+2]; rgba[target+1]=row[source+1];
                rgba[target+2]=row[source]; rgba[target+3]=row[source+3];
            }
        }
        return rgba;
    }

    public void Dispose()
    {
        if (disposed) return;
        disposed=true;
        Exception? first=null;
        try { if (locked is not null && bitmap is not null) bitmap.UnlockBits(locked); }
        catch(Exception error) { first=error; }
        finally { locked=null; }
        try { bitmap?.Dispose(); }
        catch(Exception error) { if(first is null) first=error; else first.Data["bitmap_cleanup_failure"]=error.ToString(); }
        finally { bitmap=null; }
        try { stream?.Dispose(); }
        catch(Exception error) { if(first is null) first=error; else first.Data["stream_cleanup_failure"]=error.ToString(); }
        finally { stream=null; }
        if(first is not null) System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(first).Throw();
    }
}
