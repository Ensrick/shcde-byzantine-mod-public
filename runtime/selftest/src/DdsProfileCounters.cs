using System;
using System.Reflection;

namespace ByzantineSelfTest
{
    // Narrow decoded contract over two already-admitted exact owner modules.
    // Getter/DTO IL was audited offline from the complete pinned PE buffers.
    // This does not compare a loaded getter raw body or make the 3 reads atomic.
    internal sealed class DdsProfileCounters
    {
        internal readonly string OwnerIdentityJson;
        private readonly MethodInfo[] getters = new MethodInfo[2];
        private readonly Type[] dtos = new Type[2];
        private readonly FieldInfo[,] fields = new FieldInfo[2, 3];
        internal DdsProfileCounters(Assembly units, Assembly preview)
        {
            Bind(0, units, 0x06000034, 0x0200000e, new[] { 0x04000031, 0x04000032, 0x04000034 });
            Bind(1, preview, 0x06000016, 0x02000008, new[] { 0x04000012, 0x04000013, 0x04000015 });
            OwnerIdentityJson = "[" + Owner(1, units, "9a49091d9cd87de59951607d6dc7e0bb1cad28bae5ccd57813661fa9b216cb21") + "," +
                Owner(2, preview, "6d904c3e4c730ae14e7e2978c81d9f962b91c1982909fc470ec5d38fe85e0daa") + "]";
        }
        private static string Owner(int owner, Assembly assembly, string sha)
        {
            string identity = assembly.FullName;
            if (identity == null || identity.Length > 256 || identity.IndexOfAny(new[] { '"', '\\', '\r', '\n' }) >= 0)
                throw new InvalidOperationException("DDS counter owner identity.");
            return "{\"owner\":" + owner + ",\"identity\":\"" + identity + "\",\"mvid\":\"" +
                assembly.ManifestModule.ModuleVersionId.ToString() + "\",\"canonical_disk_sha256\":\"" + sha +
                "\",\"loaded_image_sha256_checked\":false}";
        }
        private void Bind(int owner, Assembly assembly, int getterToken, int dtoToken, int[] fieldTokens)
        {
            Module module = assembly.ManifestModule;
            Type texture = assembly.GetType("ByzantineTroopDds.DdsTexture", true);
            Type dto = module.ResolveType(dtoToken);
            MethodInfo getter = module.ResolveMethod(getterToken) as MethodInfo;
            if (texture.Module != module || dto.Module != module || dto.MetadataToken != dtoToken ||
                dto.FullName != "ByzantineTroopDds.DdsStatistics" || dto.Assembly != assembly || dto.ContainsGenericParameters ||
                getter == null || getter.Module != module || getter.MetadataToken != getterToken ||
                getter.DeclaringType != texture || getter.Name != "GetStatistics" || getter.ReturnType != dto ||
                getter.Attributes != (MethodAttributes.Public | MethodAttributes.Static | MethodAttributes.HideBySig) ||
                getter.CallingConvention != CallingConventions.Standard || getter.IsGenericMethod || getter.ContainsGenericParameters ||
                getter.GetParameters().Length != 0 || getter.ReturnParameter.GetRequiredCustomModifiers().Length != 0 ||
                getter.ReturnParameter.GetOptionalCustomModifiers().Length != 0)
                throw new InvalidOperationException("DDS counter getter contract.");
            string[] names = { "UploadAttempts", "TexturesCreated", "Failures" };
            for (int i = 0; i < 3; i++)
            {
                FieldInfo field = module.ResolveField(fieldTokens[i]);
                if (field.Module != module || field.MetadataToken != fieldTokens[i] || field.DeclaringType != dto ||
                    field.Name != names[i] || field.FieldType != typeof(long) || field.Attributes != FieldAttributes.Public ||
                    field.GetRequiredCustomModifiers().Length != 0 || field.GetOptionalCustomModifiers().Length != 0)
                    throw new InvalidOperationException("DDS counter DTO field contract.");
                fields[owner, i] = field;
            }
            getters[owner] = getter; dtos[owner] = dto;
        }
        internal DdsProfileSnapshot Read()
        {
            var uploads = new long[2]; var created = new long[2]; var failures = new long[2];
            for (int i = 0; i < 2; i++)
            {
                object dto = getters[i].Invoke(null, null);
                if (dto == null || dto.GetType() != dtos[i]) throw new InvalidOperationException("DDS counter DTO result.");
                uploads[i] = (long)fields[i, 0].GetValue(dto);
                created[i] = (long)fields[i, 1].GetValue(dto);
                failures[i] = (long)fields[i, 2].GetValue(dto);
            }
            return new DdsProfileSnapshot(uploads, created, failures);
        }
    }
}
