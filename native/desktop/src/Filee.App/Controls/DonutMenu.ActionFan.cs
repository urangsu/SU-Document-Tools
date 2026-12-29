using Avalonia;
using Avalonia.Media;

namespace Filee.App.Controls;

public sealed partial class DonutMenu
{
    // Each 108 x 36 button fits inside a 57 DIP radius. Adjacent centres stay at
    // least 118 DIP apart at the smallest spread, including across twelve o'clock.
    private static double FanScale(double radius, double size) =>
        Math.Clamp(RingScaleFor(radius, size), 0.85, 1.2);
    private double FanSize => FanScale(OuterRadius, GroupRingSize);
    private double FanRadius => OuterRadius + PopOut + 65 * FanSize;

    private Rect FanButton(Point center, int index, int count, double mid, double span)
    {
        var p = DonutGeometry.PointAt(center, FanRadius, DonutGeometry.SubMidAngle(mid, index, count, span));
        return new Rect(p.X - 54 * FanSize, p.Y - 18 * FanSize, 108 * FanSize, 36 * FanSize);
    }

    private int FanHit(Point p, int count, double mid, double span)
    {
        for (var i = 0; i < count; i++)
        {
            var rect = FanButton(Center, i, count, mid, span);
            var nearest = new Point(Math.Clamp(p.X, rect.Left + rect.Height / 2, rect.Right - rect.Height / 2), rect.Center.Y);
            if (Distance(p, nearest) <= rect.Height / 2)
                return i;
        }
        return -1;
    }

    private void DrawFan(DrawingContext context, Point center, Typeface bold, IReadOnlyList<DonutItem> children,
        double mid, double span, int hovered)
    {
        var size = FanSize;
        for (var i = 0; i < children.Count; i++)
        {
            var item = children[i];
            var hot = i == hovered && item.IsEnabled;
            var rect = FanButton(center, i, children.Count, mid, span);
            var ink = hot ? OnAccentBrush : item.IsEnabled ? Foreground : SecondaryForeground;
            using var opacity = context.PushOpacity(item.IsEnabled ? 1 : .6);
            context.DrawRectangle(WithOpacity(Brushes.Black, .12), null,
                rect.Translate(new Vector(0, 2 * size)), 18 * size, 18 * size);
            context.DrawRectangle(hot ? AccentBrush : SliceBrush, BorderPen(), rect, 18 * size, 18 * size);
            var icon = SliceIcons.Geometry(item.IconKey ?? (item.Id == "to-png" ? "file-image-outline" : null));
            var show = item.Show ?? DefaultShow;
            var hasIcon = icon is not null && show != Filee.Core.Presets.LabelShow.TextOnly;
            var hasName = !hasIcon || show != Filee.Core.Presets.LabelShow.IconOnly;
            if (hasIcon)
            {
                var at = new Point(hasName ? rect.Left + 18 * size : rect.Center.X, rect.Center.Y);
                context.DrawEllipse(ink, null, at, 14 * size, 14 * size);
                var k = 17 * size / SliceIcons.Box;
                using (context.PushTransform(Matrix.CreateTranslation(-12, -12) * Matrix.CreateScale(k, k)
                                             * Matrix.CreateTranslation(at.X, at.Y)))
                    context.DrawGeometry(hot ? AccentBrush : SliceBrush, null, icon!);
            }
            if (hasName)
            {
                var text = CachedText(item.Label, bold, 12 * size * Math.Clamp(LabelScale, .85, 1.2),
                    ink, (hasIcon ? 68 : 94) * size, 2);
                DrawCentered(context, text, rect.Center.X + (hasIcon ? 14 * size : 0), rect.Center.Y - text.Height / 2);
            }
        }
    }
}
