using System.Text;

namespace Gabagool.Save
{
    public static class SaveSlotId
    {
        public static string Sanitize(string slotId)
        {
            if (string.IsNullOrWhiteSpace(slotId))
                return SaveFormat.QuicksaveSlotId;

            var builder = new StringBuilder(slotId.Length);
            for (int i = 0; i < slotId.Length; i++)
            {
                char c = slotId[i];
                if ((c >= 'a' && c <= 'z') ||
                    (c >= 'A' && c <= 'Z') ||
                    (c >= '0' && c <= '9') ||
                    c == '-' || c == '_')
                {
                    builder.Append(c);
                }
            }

            return builder.Length == 0 ? SaveFormat.QuicksaveSlotId : builder.ToString();
        }
    }
}
