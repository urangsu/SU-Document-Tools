using Filee.Core.Settings;
using Filee.App.Services.Triggers;
var store = new UserDataStore(Directory.CreateTempSubdirectory().FullName);
store.Load();
var detector = new GestureDetector();
detector.Configure(store.Settings.Triggers);
int clicks = 0, drags = 0;
detector.ClickTriggered += (g,x,y) => { Console.WriteLine($"Click {g.Button}"); clicks++; };
detector.DragStarted += (g,x,y) => drags++;
detector.MouseDown(TriggerMouseButton.Right,50,50,ModifierKeys.Ctrl);
detector.MouseUp(TriggerMouseButton.Right,50,50);
if(clicks!=0) throw new Exception("Ctrl right must pass through");
foreach (var btn in new[] {TriggerMouseButton.Right, TriggerMouseButton.Left}) {
  detector.MouseDown(btn,50,50,btn == TriggerMouseButton.Right ? ModifierKeys.Alt : ModifierKeys.Ctrl);
  detector.MouseUp(btn,50,50);
  detector.MouseDown(btn,50,50,ModifierKeys.None);
  detector.MouseUp(btn,50,50);
}
detector.MouseDown(TriggerMouseButton.Left,50,50,ModifierKeys.Ctrl);
detector.MouseMove(100,100,ModifierKeys.Ctrl,TriggerMouseButton.Left);
detector.MouseUp(TriggerMouseButton.Left,100,100);
Console.WriteLine($"Clicks={clicks}, drags={drags}");
if (clicks!=2 || drags!=1) throw new Exception("gestures");
foreach (var p in store.Profiles.Where(p=>p.Id=="pdf"||p.Id=="images")) {
  Console.WriteLine(p.Id+" "+string.Join(",",p.PresetIds));
  if (!p.PresetIds.Contains("su-ecm") || !p.PresetIds.Contains("su-read")) throw new Exception(p.Id);
  if (p.Id=="pdf" && !p.PresetIds.Contains("su-pdf")) throw new Exception("PDF group");
}
var pdf = store.Profiles.Single(p => p.Id=="pdf");
string[] original = ["to-png","to-jpg","to-docx","to-xlsx","pdf-slides","to-txt","to-hwpx","to-hwp"];
string[] back = ["pdf-edit","pdf-split","merge-pdf","compress-pdf","remove-metadata","to-tiff","to-html","zip-all"];
string[] pdfTools = ["merge-pdf","to-png","pdf-split","tool-pdf-pages","pdf-rotate-left","pdf-rotate-right"];
if (!pdf.PresetIds.Take(original.Length).SequenceEqual(original) || !pdf.BackPresetIds!.SequenceEqual(back))
    throw new Exception("Original PDF toolbar changed");
var group = store.Presets.Single(k=>k.Id=="su-pdf");
if (!group.IsGroup || !group.SubPresetIds.SequenceEqual(pdfTools) ||
    pdfTools.Any(id => !store.Presets.Any(p=>p.Id==id && !p.IsGroup)))
    throw new Exception("Missing native PDF actions");
var read = store.Presets.Single(k=>k.Id=="su-read");
if (!read.IsGroup || read.SubPresetIds.Count!=6 || !read.SubPresetIds.Contains("su-instant") ||
    read.SubPresetIds.Any(id=>!store.Presets.Any(p=>p.Id==id && p.IsTool)))
    throw new Exception("OCR group");
store.Settings.SchemaVersion = 158;
store.Settings.Donut.ActionFan = false;
store.SaveSettings();
pdf.PresetIds = ["su-read","su-pdf","su-ecm",..original];
group.SubPresetIds = ["su-merge","su-render","su-split","su-edit"];
var edited = store.Profiles.Single(p=>p.Id=="images");
edited.PresetIds = ["su-read","to-jpg","to-png"];
store.SaveLibrary();
var loaded = new UserDataStore(store.Directory);
loaded.Load();
if (loaded.Settings.Donut.ActionFan || !loaded.Profiles.Single(p=>p.Id=="pdf").PresetIds.Take(original.Length).SequenceEqual(original)
    || !loaded.Presets.Single(p=>p.Id=="su-pdf").SubPresetIds.SequenceEqual(pdfTools)
    || !loaded.Profiles.Single(p=>p.Id=="images").PresetIds.SequenceEqual(edited.PresetIds))
    throw new Exception("Upgrade changed an edited profile or failed to restore native actions");
Console.WriteLine("Filee toolbar order, native PDF actions and custom profile persistence passed");

var clicked = Path.Combine(Directory.CreateTempSubdirectory().FullName, "한글 문서.pdf");
File.WriteAllText(clicked, "");
foreach (var label in new[] { "한글 문서", "한글 문서.pdf" })
    if (Filee.Core.Platform.ClickTarget.Verify(label, [clicked], 1).Single() != clicked)
        throw new Exception("Clicked file was lost");
if (Filee.Core.Platform.ClickTarget.Verify("다른 파일", [clicked], 1).Count != 0 ||
    Filee.Core.Platform.ClickTarget.Verify(null, [clicked], 1).Count != 0 ||
    Filee.Core.Platform.ClickTarget.Verify("한글 문서", [clicked], 2).Count != 0 ||
    Filee.Core.Platform.ClickTarget.Verify("한글 문서", [], 0).Count != 0)
    throw new Exception("Unconfirmed selection accepted");
var other = Path.ChangeExtension(clicked, "txt");
File.WriteAllText(other, "");
string[] selected = [other, clicked];
if (!Filee.Core.Platform.ClickTarget.Verify("한글 문서.pdf", selected, 2, true).SequenceEqual(selected) ||
    Filee.Core.Platform.ClickTarget.Verify("한글 문서.pdf", selected, 2).Count != 0 ||
    Filee.Core.Platform.ClickTarget.Verify("다른 파일", selected, 2, true).Count != 0 ||
    Filee.Core.Platform.ClickTarget.Verify("한글 문서", selected, 3, true).Count != 0)
    throw new Exception("Explorer group selection mismatch");
File.Delete(other);
File.Delete(clicked);
if (Filee.Core.Platform.ClickTarget.Verify("한글 문서", [clicked], 1).Count != 0)
    throw new Exception("Missing file accepted");
Console.WriteLine("Clicked file and picker fallback checks passed");
OfficeDefaults.Apply(loaded, true);
if (loaded.Profiles.Any(p => p.Id is "video" or "audio" || p.BackPresetIds?.Count > 0))
    throw new Exception("Office profile policy");
foreach (var id in loaded.Profiles.SelectMany(p=>p.PresetIds).Concat(new[]{"su-docs","su-images","su-adjust"}.SelectMany(id=>loaded.FindPreset(id)!.SubPresetIds)))
    if (loaded.FindPreset(id)==null) throw new Exception("Missing office action "+id);
var output = loaded.Settings.WithDefaultOutput(loaded.FindPreset("to-png")!).Output;
if(output.FileNamePattern!="{name}_변환" || output.Location!=Filee.Core.Presets.OutputLocation.SameFolder) throw new Exception("Office output rule");
Console.WriteLine("Office profiles and file naming passed");
