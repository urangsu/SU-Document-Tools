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
foreach (var group in new[]{"su-read","su-pdf"}) {
  var preset = store.Presets.Single(k=>k.Id==group);
  if (!preset.IsGroup || preset.SubPresetIds.Count != (group=="su-read"?5:4)) throw new Exception(group);
  foreach (var id in preset.SubPresetIds)
    if (!store.Presets.Any(k=>k.Id==id && k.IsTool)) throw new Exception(id);
}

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
File.Delete(clicked);
if (Filee.Core.Platform.ClickTarget.Verify("한글 문서", [clicked], 1).Count != 0)
    throw new Exception("Missing file accepted");
Console.WriteLine("Clicked file and picker fallback checks passed");
