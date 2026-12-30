namespace Filee.Core.Platform;

public static class ClickTarget
{
    // Explorer may hide extensions. Keep a group only when UI Automation confirmed the hit was selected.
    public static IReadOnlyList<string> Verify(string? label, IReadOnlyList<string> paths, int reported, bool keptSelection = false)
    {
        if (reported != paths.Count || (!keptSelection && reported != 1) ||
            string.IsNullOrWhiteSpace(label) || !paths.All(File.Exists))
            return [];
        return paths.Any(path =>
            Path.GetFileName(path).Equals(label, StringComparison.OrdinalIgnoreCase) ||
            Path.GetFileNameWithoutExtension(path).Equals(label, StringComparison.OrdinalIgnoreCase))
            ? paths : [];
    }
}
