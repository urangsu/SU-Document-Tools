using Filee.Core.Profiles;
namespace Filee.Core.Settings;

public static class OfficeDefaults
{
    public static void Apply(UserDataStore store, bool fresh)
    {
        var settings = store.Settings;
        settings.CheckForUpdates = false;
        settings.Donut.FlipKey = "";
        settings.Donut.FlipWithWheel = false;
        var keep = new HashSet<string> { "images","pdf","office","spreadsheets","presentations","hwp","text","data","archives","folders","mixed" };
        var standard = Presets.BuiltInData.CreateProfiles().Select(p => p.Id).ToHashSet();
        store.Profiles.RemoveAll(p => standard.Contains(p.Id) && !keep.Contains(p.Id));
        foreach (var p in store.Profiles)
        {
            if (fresh) Reset(p);
            else p.BackPresetIds = [];
        }
    }

    public static void Reset(ToolbarProfile p)
    {
            p.BackPresetIds = [];
            p.PresetIds = p.Id switch
            {
                "pdf" => ["su-docs","su-pdf","su-images","su-read","compress-pdf","zip-all","su-ecm"],
                "images" => ["to-pdf","merge-pdf","su-images","su-adjust","su-read","zip-all","su-ecm"],
                "presentations" => ["to-pdf","to-pptx","to-jpg","to-png","merge-pdf","zip-all","su-ecm"],
                "spreadsheets" => ["to-pdf","to-xlsx","to-csv","merge-pdf","zip-all","su-ecm"],
                "office" or "hwp" => ["to-pdf","to-docx","to-hwpx","to-txt","merge-pdf","zip-all","su-ecm"],
                "data" => ["to-xlsx","to-csv","to-json","to-xml","zip-all","su-ecm"],
                "text" => ["to-txt","to-docx","to-pdf","to-html","zip-all","su-ecm"],
                "archives" => ["extract","su-ecm"],
                "folders" => ["zip-all"],
                "mixed" => ["merge-pdf","to-pdf","zip-all","su-files"],
                _ => p.PresetIds
            };
            if (p.Id != "folders" && p.PresetIds.Count < ToolbarProfile.MaxSlices && !p.PresetIds.Contains("su-files"))
                p.PresetIds.Add("su-files");
    }
}
