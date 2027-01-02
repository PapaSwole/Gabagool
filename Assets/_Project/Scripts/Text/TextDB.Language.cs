using System;
using System.Collections.Generic;
using System.Text;
using System.Text.RegularExpressions;

namespace Gabagool.Writing
{
    public static partial class TextDB
    {
        private static Translation CurrentTranslation;

        /// <summary>Maps already displayed text to the same key during a language change.</summary>
        public static string TranslateCurrent(string text)
        {
            return CurrentTranslation != null ? CurrentTranslation.Apply(text) : text;
        }

        private sealed class Template
        {
            public Regex Pattern;
            public string Target;
        }

        private sealed class Translation
        {
            private readonly Dictionary<string, string> _exact = new Dictionary<string, string>(StringComparer.Ordinal);
            private readonly List<KeyValuePair<string, string>> _fragments = new List<KeyValuePair<string, string>>();
            private readonly List<Template> _templates = new List<Template>();

            public Translation(Dictionary<string, string> previous, Dictionary<string, string> next)
            {
                foreach (var pair in previous)
                {
                    if (!next.TryGetValue(pair.Key, out string target) || pair.Value == target) continue;
                    string source = pair.Value;
                    if (!_exact.ContainsKey(source)) _exact[source] = target;
                    string upper = source.ToUpperInvariant();
                    if (!_exact.ContainsKey(upper)) _exact[upper] = target.ToUpperInvariant();

                    MatchCollection placeholders = Regex.Matches(source, @"\{[A-Za-z0-9_]+\}");
                    if (placeholders.Count > 0)
                    {
                        var pattern = new StringBuilder("^");
                        int end = 0;
                        foreach (Match m in placeholders)
                        {
                            pattern.Append(Regex.Escape(source.Substring(end, m.Index - end)));
                            pattern.Append("(?<").Append(m.Value.Substring(1, m.Value.Length - 2)).Append(">.*?)");
                            end = m.Index + m.Length;
                        }
                        pattern.Append(Regex.Escape(source.Substring(end))).Append("$");
                        _templates.Add(new Template { Pattern = new Regex(pattern.ToString(), RegexOptions.CultureInvariant), Target = target });
                    }
                }
                foreach (var pair in _exact)
                    if (pair.Key.Length >= 12 && pair.Key.IndexOf('{') < 0)
                        _fragments.Add(pair);
                _fragments.Sort((a, b) => b.Key.Length.CompareTo(a.Key.Length));
            }

            public string Apply(string text)
            {
                if (string.IsNullOrEmpty(text)) return text;
                if (_exact.TryGetValue(text, out string exact)) return exact;
                string[] lines = text.Split('\n');
                bool changed = false;
                for (int i = 0; i < lines.Length; i++)
                {
                    string translated = ApplyLine(lines[i]);
                    if (translated != lines[i]) { lines[i] = translated; changed = true; }
                }
                return changed ? string.Join("\n", lines) : text;
            }

            private string ApplyLine(string line)
            {
                if (string.IsNullOrEmpty(line)) return line;
                if (_exact.TryGetValue(line, out string exact)) return exact;
                foreach (Template template in _templates)
                {
                    Match m = template.Pattern.Match(line);
                    if (!m.Success) continue;
                    return Regex.Replace(template.Target, @"\{([A-Za-z0-9_]+)\}",
                        match => m.Groups[match.Groups[1].Value].Success
                            ? m.Groups[match.Groups[1].Value].Value : match.Value);
                }
                if (line.Length < 12) return line;

                // Single pass: newly inserted text must not be translated a second time.
                var matches = new List<KeyValuePair<int, KeyValuePair<string, string>>>();
                foreach (var fragment in _fragments)
                {
                    int start = line.IndexOf(fragment.Key, StringComparison.Ordinal);
                    while (start >= 0)
                    {
                        matches.Add(new KeyValuePair<int, KeyValuePair<string, string>>(start, fragment));
                        start = line.IndexOf(fragment.Key, start + fragment.Key.Length, StringComparison.Ordinal);
                    }
                }
                if (matches.Count == 0) return line;
                matches.Sort((a, b) =>
                {
                    int order = a.Key.CompareTo(b.Key);
                    return order != 0 ? order : b.Value.Key.Length.CompareTo(a.Value.Key.Length);
                });
                var result = new StringBuilder();
                int position = 0;
                foreach (var match in matches)
                {
                    if (match.Key < position) continue;
                    result.Append(line, position, match.Key - position);
                    result.Append(match.Value.Value);
                    position = match.Key + match.Value.Key.Length;
                }
                result.Append(line, position, line.Length - position);
                return result.ToString();
            }
        }
    }
}
