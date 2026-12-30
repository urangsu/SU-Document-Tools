using Filee.Core.Settings;
using Filee.App.Services.Triggers;
var store = new UserDataStore(Directory.CreateTempSubdirectory().FullName);
store.Load();
var detector = new GestureDetector();
detector.Configure(store.Settings.Triggers);
int clicks = 0, drags = 0;
detector.ClickTriggered += (g,x,y) => { Console.WriteLine($"Click {g.Button}"); clicks++; };
detector.DragStarted += (g,x,y) => drags++;
foreach (var btn in new[] {TriggerMouseButton.Right, TriggerMouseButton.Left}) {
  detector.MouseDown(btn,50,50,ModifierKeys.Ctrl);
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
if (!read.IsGroup || read.SubPresetIds.Count!=5 ||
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
var second = Path.Combine(Path.GetDirectoryName(clicked)!, "추가.pdf");
File.WriteAllText(second, "");
if (Filee.Core.Platform.ClickTarget.Verify("추가", [clicked, second], 2).Count != 2 ||
    Filee.Core.Platform.ClickTarget.Verify("다른 파일", [clicked, second], 2).Count != 0 ||
    Filee.Core.Platform.ClickTarget.Verify("추가", [clicked, second], 3).Count != 0)
    throw new Exception("Explorer batch mismatch");
File.Delete(second);
if (Filee.Core.Platform.ClickTarget.Verify("한글 문서", [clicked, second], 2).Count != 0)
    throw new Exception("Partial batch accepted");
File.Delete(clicked);
if (Filee.Core.Platform.ClickTarget.Verify("한글 문서", [clicked], 1).Count != 0)
    throw new Exception("Missing file accepted");
Console.WriteLine("Clicked file and picker fallback checks passed");
