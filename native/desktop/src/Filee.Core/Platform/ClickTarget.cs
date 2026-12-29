namespace Filee.Core.Platform;

public static class ClickTarget
{
    // Explorer may hide extensions. Only accept a single item confirmed by the shell.
    public static IReadOnlyList<string> Verify(string? label, IReadOnlyList<string> paths, int reported)
    {
        if (reported != 1 || paths.Count != 1 || string.IsNullOrWhiteSpace(label) || !File.Exists(paths[0]))
            return [];
        var name = Path.GetFileName(paths[0]);
        return name.Equals(label, StringComparison.OrdinalIgnoreCase)
            || Path.GetFileNameWithoutExtension(name).Equals(label, StringComparison.OrdinalIgnoreCase)
            ? paths : [];
    }
}
