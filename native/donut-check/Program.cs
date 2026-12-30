// Exercise SU's own input pipeline without injecting any Windows input.
using System.Reflection;
using Avalonia.Threading;
using Filee.App;
using Filee.App.Services;
using Filee.App.Services.Triggers;
using Filee.App.ViewModels;
using Filee.Core.Settings;

class Check
{
    static int exit = 1;
    [STAThread]
    static int Main()
    {
        var temp = Directory.CreateTempSubdirectory("SU-Donut-");
        Environment.SetEnvironmentVariable("FILEE_DATA_DIR",temp.FullName);
        var test = Path.Combine(temp.FullName, "문서.pdf");
        File.WriteAllBytes(test,[]);
        _ = Task.Run(async () =>
        {
            await Task.Delay(3500);
            Dispatcher.UIThread.Post(async () =>
            {
                try
                {
                    var service = AppHost.Get<TriggerService>();
                    var detector = (GestureDetector)typeof(TriggerService).GetField("_detector",BindingFlags.NonPublic|BindingFlags.Instance).GetValue(service);
                    var vm = AppHost.Get<RadialViewModel>();
                    var radial = AppHost.Get<RadialController>();
                    var windows = AppHost.Get<WindowService>();
                    void Assert(bool ok,string what)
                    {
                        if (!ok) throw new Exception(what);
                        Console.WriteLine("PASS "+what);
                    }
                    Assert(windows.Main?.IsVisible!=true,"background launch");
                    radial.ShowForOfficeClick(360,340,[test]);
                    await Task.Delay(250);
                    Assert(vm.Files.Count==1 && vm.Items.Any(i=>i.Id=="su-read" && i.Children.Any(c=>c.Id=="su-instant")),"PDF donut includes OCR and capture");
                    radial.Close(false);
                    if(Environment.GetEnvironmentVariable("SU_TEST_FILE") is { } expected)
                    {
                        Console.WriteLine("Waiting for pointer over test file");
                        for(int i=0;i<600 && !File.Exists(expected+".ready");i++)
                            await Task.Delay(250);
                        if (!File.Exists(expected+".ready")) throw new TimeoutException();
                        var (x,y) = service.LastCursor;
                        Assert(detector.ScopeFilter(new TriggerGesture{Kind=TriggerKind.Click,Button=TriggerMouseButton.Right,Modifiers=ModifierKeys.Alt},x,y),"Explorer scope");
                        detector.MouseDown(TriggerMouseButton.Right,x,y,ModifierKeys.Alt);
                        detector.MouseUp(TriggerMouseButton.Right,x,y);
                        await Task.Delay(1800);
                        Assert(windows.Main?.IsVisible!=true && vm.Files.Count==1 &&
                            string.Equals(Path.GetFullPath(vm.Files[0]),expected,StringComparison.OrdinalIgnoreCase),
                            "Explorer hit test -> correct file only");
                        await Task.Delay(1000);
                        radial.Close(false);
                    }
                    detector.ScopeFilter = (_,_,_)=>true;
                    foreach(var key in new[]{TriggerMouseButton.Right,TriggerMouseButton.Left})
                    {
                        // Outside any file-manager surface, simulate a shell lookup miss.
                        detector.MouseDown(key,-30000,-30000,key == TriggerMouseButton.Right ? ModifierKeys.Alt : ModifierKeys.Ctrl);
                        detector.MouseUp(key,-30000,-30000);
                        await Task.Delay(550);
                        Assert(windows.Main?.IsVisible!=true && vm.IsClickMode && !vm.IsConnectMode && vm.Files.Count==0 &&
                            vm.Items.Select(i=>i.Id).SequenceEqual(new[]{"su-instant","su-paste","su-home","su-pick"}),key+" miss -> quick donut only");
                        radial.Close(false);
                    }
                    Assert(windows.Main?.IsVisible!=true,"no main window after closing donut");
                    var opts=CommandLine.Parse(new[]{"--edit-toolbar"});
                    Assert(opts.EditToolbar && opts.ShowSettings && opts.ConvertFiles.Count==0,"editor command");
                    windows.ShowMain("toolbar");
                    await Task.Delay(450);
                    Assert(windows.Main?.DataContext is MainWindowViewModel model && model.SelectedItem.Key=="toolbar","donut editor opens");
                    exit=0;
                }
                catch(Exception ex) {Console.WriteLine(ex);}
                finally {App.Quit();}
            });
        });
        typeof(App).Assembly.EntryPoint.Invoke(null,new object[]{new[]{"--background"}});
        return exit;
    }
}
