using Avalonia;
using Avalonia.Controls;
using Avalonia.Layout;
using Filee.App.Services;

namespace Filee.App.Views.Pages;
public sealed class OcrPage : UserControl
{
    public OcrPage()
    {
        var panel = new StackPanel { Spacing = 16, Margin = new Thickness(4) };
        panel.Children.Add(new TextBlock { Text = "OCR", FontSize = 28 });
        void Action(string title, string hint, string task)
        {
            var button = new Button { Content = new TextBlock { Text = title, FontSize = 16 }, HorizontalAlignment = HorizontalAlignment.Stretch,
                HorizontalContentAlignment = HorizontalAlignment.Left, Padding = new Thickness(20,16) };
            ToolTip.SetTip(button, hint);
            button.Click += (_, _) => AppHost.Get<WindowService>().OpenSu(task, []);
            panel.Children.Add(button);
        }
        Action("즉석 OCR", "화면 영역 선택", "su-instant");
        Action("이미지 붙여넣기", "복사한 이미지 → 텍스트", "su-paste");
        Action("문서 OCR", "PDF · 이미지 → TXT, Excel, 검색 PDF, 세금계산서 검토", "su-home");
        Action("인식 결과 열기", "최근 캡처 확인", "su-workspace");
        Content = panel;
    }
}
