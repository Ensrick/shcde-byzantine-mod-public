using System;
using System.Collections.Generic;
using System.IO;

namespace ByzantineTroopDds
{
    // Frozen transport identities only. This class never reads or hashes a payload.
    internal sealed class TrustedPageIndex
    {
        internal sealed class PageIdentity
        {
            internal readonly string RelativePath, Role, Hash;
            internal readonly int Width, Height;
            internal PageIdentity(string path,string role,string hash,int width,int height)
            { RelativePath=path;Role=role;Hash=hash;Width=width;Height=height; }
        }
        private readonly string ownerRoot;
        private readonly Dictionary<string,PageIdentity> pages;
        private static readonly Lazy<TrustedPageIndex> current = new Lazy<TrustedPageIndex>(
            () => new TrustedPageIndex(TrustedPageIndexData.OwnerRoot(),TrustedPageIndexData.Rows()));

        internal TrustedPageIndex(string root,string[] rows)
        {
            if(string.IsNullOrEmpty(root)||!Path.IsPathRooted(root)||rows==null||rows.Length==0)
                throw new InvalidDataException("Missing trusted Preview page declarations.");
            ownerRoot=Path.GetFullPath(root).TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)
                +Path.DirectorySeparatorChar;
            pages=new Dictionary<string,PageIdentity>(StringComparer.OrdinalIgnoreCase);
            foreach(string row in rows)
            {
                string[] parts=row==null?new string[0]:row.Split('\t');
                int width,height;
                if(parts.Length!=5||!Relative(parts[0])||!ValidHash(parts[2])||
                    !int.TryParse(parts[3],System.Globalization.NumberStyles.None,System.Globalization.CultureInfo.InvariantCulture,out width)||
                    !int.TryParse(parts[4],System.Globalization.NumberStyles.None,System.Globalization.CultureInfo.InvariantCulture,out height)||
                    width<=0||height<=0||width>16384||height>16384)
                    throw new InvalidDataException("Invalid trusted Preview page declaration.");
                bool mask=parts[0].EndsWith("_m.dds",StringComparison.Ordinal);
                if(parts[1]!=(mask?"mask":"colour")||pages.ContainsKey(parts[0]))
                    throw new InvalidDataException("Duplicate or wrong-role trusted Preview page declaration.");
                pages.Add(parts[0],new PageIdentity(parts[0],parts[1],parts[2],width,height));
            }
        }
        internal static PageIdentity Resolve(string path) { return current.Value.Lookup(path); }
        internal PageIdentity Lookup(string path)
        {
            if(string.IsNullOrEmpty(path)||!Path.IsPathRooted(path))
                throw new InvalidDataException("Preview page path must be absolute.");
            foreach(string part in path.Replace('\\','/').Split('/'))
                if(part=="."||part=="..")throw new InvalidDataException("Noncanonical Preview page path.");
            string resolved=Path.GetFullPath(path);
            if(!resolved.StartsWith(ownerRoot,StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Preview page is outside its owning package.");
            string relative=resolved.Substring(ownerRoot.Length).Replace(Path.DirectorySeparatorChar,'/');
            PageIdentity page;
            if(!Relative(relative)||!pages.TryGetValue(relative,out page))
                throw new InvalidDataException("Preview page has no frozen identity: "+relative);
            return page;
        }
        internal static void Dimensions(PageIdentity page,int width,int height)
        {
            if(page==null||page.Width!=width||page.Height!=height)
                throw new InvalidDataException("Preview page differs from its frozen dimensions.");
        }
        private static bool Relative(string path)
        {
            if(string.IsNullOrEmpty(path)||!path.StartsWith("units/",StringComparison.Ordinal)||
                path.IndexOf('\\')>=0||path.IndexOf(':')>=0||path.IndexOf('\0')>=0)
                return false;
            string[] parts=path.Split('/');
            foreach(string part in parts)
                if(part.Length==0||part=="."||part=="..")return false;
            string name=parts[parts.Length-1];
            if(!name.StartsWith("page",StringComparison.Ordinal)||!name.EndsWith(".dds",StringComparison.Ordinal))return false;
            string number=name.Substring(4,name.Length-8);
            if(number.EndsWith("_m",StringComparison.Ordinal))number=number.Substring(0,number.Length-2);
            if(number.Length==0)return false;
            foreach(char digit in number)if(digit<'0'||digit>'9')return false;
            return true;
        }
        private static bool ValidHash(string value)
        {
            if(value==null||value.Length!=64)return false;
            foreach(char c in value)if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')||(c>='A'&&c<='F')))return false;
            return true;
        }
    }
}

