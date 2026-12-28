"""Optional, deterministic OCR smoke benchmark. No downloads/network by this script.
Supply separately approved RapidOCR model JSON and a local CJK font.
All documents are synthetic. Scores are not population accuracy estimates.
"""
import argparse,json,re,socket,tempfile,time
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from su_document_tools.extract import extract
from su_document_tools.invoice import recognize
from su_document_tools.safety import ToolError
from su_document_tools.workbook import export_workbook

def normalize(text):return re.sub(r'\s+','',text)
def score(spans,expected):
    unmatched=list(spans);exact=0;differences=[]
    for x,y,t in expected:
        if unmatched:
            s=min(unmatched,key=lambda a:abs(a.x0-x)+abs(a.y0-y));unmatched.remove(s)
            if abs(s.x0-x)+abs(s.y0-y)<75 and normalize(s.text)==normalize(t):exact+=1;continue
            differences.append({'expected':t,'actual':s.text,'confidence':s.confidence})
        else:differences.append({'expected':t,'actual':None})
    return {'exact_no_space':exact,'expected_regions':len(expected),'detected_regions':len(spans),'differences':differences}

def run(args):
    font=ImageFont.truetype(args.font,34,index=args.korean_font_index);small=ImageFont.truetype(args.font,27,index=args.korean_font_index)
    pairs=[(60,35,'전자세금계산서 (가상 테스트)'),(60,110,'승인번호: SYNTH-TEST-001'),(820,110,'작성일: 2026-12-28'),(60,195,'공급자'),(760,195,'공급받는자'),(60,260,'등록번호'),(270,260,'120-00-00003'),(760,260,'등록번호'),(970,260,'130-00-00001'),(60,325,'상호'),(270,325,'가상공급회사'),(760,325,'상호'),(970,325,'가상구매회사'),(60,435,'품목'),(535,435,'수량'),(670,435,'단가'),(920,435,'공급가액'),(1220,435,'세액'),(60,510,'가상 자재 A'),(535,510,'2'),(670,510,'1,234,500'),(920,510,'2,469,000'),(1220,510,'246,900'),(60,580,'가상 자재 B'),(535,580,'1'),(670,580,'500,000'),(920,580,'500,000'),(1220,580,'50,000'),(60,720,'공급가액: 2,969,000'),(60,790,'세액: 296,900'),(60,860,'합계금액: 3,265,900')]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);im=Image.new('RGB',(1420,1050),'white');d=ImageDraw.Draw(im)
        for x,y,t in pairs:d.text((x,y),t,fill='black',font=small if 435<=y<=580 else font)
        p=root/'synthetic_invoice.png';im.save(p)
        start=time.perf_counter();spans=extract(p,args.korean_config);result=recognize(spans)
        out={'korean':score(spans,pairs),'field_candidates':{k:f.raw for k,f in result['fields'].items()},'line_items':[i['values'] for i in result['items']],'review':result['review'],'korean_seconds':round(time.perf_counter()-start,2)}
        if args.workbook:export_workbook(spans,Path(args.workbook),p.name)
        if args.chinese_config:
            im=Image.new('RGB',(1100,440),'white');d=ImageDraw.Draw(im);f=ImageFont.truetype(args.font,35,index=args.chinese_font_index)
            en=[(45,30+i*76,t) for i,t in enumerate(['合成测试 / Synthetic report','营业收入 1,234,567.89 元','营业成本 (1,000.50) 元','金属回收 Ni 22.32%','总计 3,265,900'])]
            for x,y,t in en:d.text((x,y),t,font=f,fill='black')
            p=root/'synthetic_chinese.png';im.save(p);start=time.perf_counter();spans=extract(p,args.chinese_config);out['chinese_english']=score(spans,en);out['chinese_seconds']=round(time.perf_counter()-start,2)
        try:socket.getaddrinfo('localhost',80)
        except ToolError:out['python_network_guard']='blocked'
        else:raise RuntimeError('Python network guard not effective')
        print(json.dumps(out,ensure_ascii=False,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--korean-config',required=True);p.add_argument('--chinese-config');p.add_argument('--font',required=True);p.add_argument('--korean-font-index',type=int,default=0);p.add_argument('--chinese-font-index',type=int,default=0);p.add_argument('--workbook');run(p.parse_args())
