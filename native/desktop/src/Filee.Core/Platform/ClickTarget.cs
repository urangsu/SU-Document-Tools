namespace Filee.Core.Platform;

public static class ClickTarget
{
    // Only keep a batch if Explorer confirms the hit belongs to the selected files.
    public static IReadOnlyList<string> Verify(string? label, IReadOnlyList<string> paths, int reported)
    {
        if (reported != paths.Count || paths.Count == 0 || string.IsNullOrWhiteSpace(label)
            || paths.Any(path => !File.Exists(path)))
            return [];
        return paths.Any(path => Path.GetFileName(path).Equals(label, StringComparison.OrdinalIgnoreCase)
            || Path.GetFileNameWithoutExtension(path).Equals(label, StringComparison.OrdinalIgnoreCase))
            ? paths : [];
    }
}
