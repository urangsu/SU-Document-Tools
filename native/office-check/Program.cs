using Filee.Core.Conversion;
using Filee.Core.Presets;
using Filee.Engines.Pdf;
using Filee.Engines.Hwp;
using Filee.Engines.Hwp.Hwpx;
using Filee.Engines.Office;
using System.IO.Compression;

var root = Directory.CreateTempSubdirectory("su-office-check-").FullName;
var allocator = new Allocator(root);
async Task<string> Run(IConverter engine, string input, string target)
{
    var from = Path.GetExtension(input).TrimStart('.');
    var step = new ConversionStep(input, from, target, new Preset { TargetFormat = target }, allocator, root);
    Console.WriteLine($"{from} -> {target}: {engine.GetStatus()}");
    var path = (await engine.ConvertAsync(step, null, CancellationToken.None)).Single();
    if (new FileInfo(path).Length < 100) throw new Exception("Empty output");
    if (target=="pptx")
    {
        using var z = ZipFile.OpenRead(path);
        if (z.GetEntry("ppt/slides/slide1.xml")==null) throw new Exception("No slide");
    }
    if (target=="pdf" && !File.ReadAllBytes(path).Take(5).SequenceEqual("%PDF-"u8.ToArray())) throw new Exception("Invalid PDF");
    Console.WriteLine(path);
    return path;
}
var slides = await Run(new PdfSlidesConverter(),args[0],"pptx");
var doc = await Run(new HwpxConverter(),slides,"hwpx");
await Run(new RhwpConverter(),doc,"pdf");
var md = Path.Combine(root,"test.md");
File.WriteAllText(md,"# SU Docs\n\nInvoice 12345");
await Run(new PandocConverter(),md,"pptx");
sealed class Allocator(string folder) : IOutputAllocator
{
    public string Allocate(string ext, string? suffix = null) => Path.Combine(folder,Guid.NewGuid()+suffix+"."+ext);
}
