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
  foreach(var id in new[]{"su-txt","su-excel","su-ecm","su-ocr"})
    if(!p.PresetIds.Contains(id)|| !store.Presets.Any(k=>k.Id==id && k.IsTool)) throw new Exception(id);
}
