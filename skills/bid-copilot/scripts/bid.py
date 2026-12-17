"""本地清点、需求关联检查、流程图底稿与交付预检。Python 3.9+。"""
from pathlib import Path
import argparse, csv, hashlib, json, re, sys, zipfile
from xml.etree import ElementTree as ET
from collections import defaultdict
from datetime import datetime
from html import escape

spec={
'需求':'编号 来源ID 原文定位 原文摘录 类别 分值或强制性 响应内容 响应依据 偏离 章节 印刷页码 状态',
'业务':'编号 需求ID 场景 角色 触发条件 前态 动作 规则 后态 异常处理 审计 设计依据',
'数据流':'编号 业务ID 来源 去向 接口或事件 输入字段 校验 表名 读写 事务及幂等 输出及回执 失败恢复 安全边界',
'字段':'编号 表名 字段名 类型 可空 默认值 键 外键目标 唯一约束及索引 含义 来源及权威端 权限及保留',
'原型':'编号 业务ID 终端 角色 页面 场景状态 演示入口 截图路径 图题 章节',
'验收':'编号 需求ID 业务ID 测试类型 前提与样本 操作 预期与判据 证据形式',
'决策':'编号 关联需求 事项 类型 依据 当前取值 影响范围 状态'}
dirs=['00-底稿','01-架构与数据','02-原型','03-技术标','04-质检','05-提交候选']
def write(path,headers,rows):
 with path.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(headers);w.writerows(rows)
def read(path):
 with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def extract(p):
 ext=p.suffix.lower()
 if ext in ('.md','.txt'):
  return '\n'.join(f'L{i} {v}' for i,v in enumerate(p.read_text(encoding='utf-8-sig').splitlines(),1) if v.strip()),'核原文'
 if ext in ('.docx','.pptx'):
  with zipfile.ZipFile(p) as z:
   files=['word/document.xml'] if ext=='.docx' else sorted((n for n in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+.xml',n)),key=lambda n:int(re.search(r'\d+',n)[0]))
   lines=[]
   for n in files:
    for i,a in enumerate(ET.fromstring(z.read(n)).findall('.//{*}p'),1):
     v=''.join(t.text or '' for t in a.findall('.//{*}t')).strip()
     if v:lines.append(f'{Path(n).stem} P{i} {v}')
   return '\n'.join(lines),'核表格、图片和页眉页脚'
 if ext=='.pdf':
  import fitz
  with fitz.open(p) as d:
   pages=[x.get_text().strip() for x in d]
   thin=[str(i) for i,t in enumerate(pages,1) if len(t)<24]
   return '\n'.join(f'【PDF {i}】\n{t}' for i,t in enumerate(pages,1)),('需目检或本地OCR '+','.join(thin)) if thin else '核图表及印刷页码'
 if ext=='.xlsx':
  import openpyxl
  book=openpyxl.load_workbook(p,read_only=True,data_only=False);rows=[]
  for sheet in book:
   for row in sheet:
    v=' | '.join(f'{c.coordinate}={c.value}' for c in row if c.value is not None)
    if v:rows.append(sheet.title+' '+v)
  book.close();return '\n'.join(rows),'核公式缓存、隐藏行及图表'
 return '','需原软件或本地识别'
def sources(root):
 for label,prefix in [('采购依据','P'),('参考资料','R')]:
  paths=[root/v for v in (label,('01-' if prefix=='P' else '02-')+label) if (root/v).is_dir()]
  if len(paths)!=1:sys.exit('请检查输入目录是否缺失或重名 '+label)
  for p in sorted(paths[0].rglob('*')):
   if p.is_file() and not p.name.startswith(('~$','.')) and not any(s.startswith('.') for s in p.relative_to(root).parts):
    if not p.resolve().is_relative_to(root):sys.exit('外部链接需单独确认 '+p.name)
    yield prefix,p.relative_to(root).as_posix(),digest(p)
def init(root):
 paths=list(sources(root))
 if not any(x[0]=='P' for x in paths):sys.exit('采购依据为空，尚未开始')
 if not any(x[0]=='R' for x in paths):print('参考资料为空，供应商事实须待核')
 for sub in dirs:(out/sub).mkdir(parents=True,exist_ok=True)
 folder=b/'原文定位';folder.mkdir(exist_ok=True)
 for k,s in spec.items():
  f=b/(k+'.csv')
  if not f.exists():write(f,s.split(),[])
 old=read(man) if man.exists() else [];prev={r['路径']:r for r in old}
 ids=defaultdict(int)
 for x in old:ids[x['编号'][0]]=max(ids[x['编号'][0]],int(x['编号'][1:]))
 rows=[];changes=[]
 for pre,rel,h in paths:
  x=prev.pop(rel,None)
  if x and x['SHA256']==h and (folder/(x['编号']+'.txt')).exists() and not args.refresh:
   rows.append([x['编号'],rel,h,x['核读提示']]);continue
  if not x:ids[pre]+=1
  num=x['编号'] if x else f'{pre}{ids[pre]:03d}'
  try:t,n=extract(root/rel)
  except Exception as err:t,n='','提取失败，需补读 '+str(err)[:140]
  (folder/(num+'.txt')).write_text(t or '未提取到正文，须打开原件核实。',encoding='utf8')
  rows.append([num,rel,h,n])
  if not x or x['SHA256']!=h:changes.append([num,'修改' if x else '新增',rel,h])
 for rel,x in prev.items():
  rows.append([x['编号'],rel,'已移除','旧摘录失效'])
  if x['SHA256']!='已移除':changes.append([x['编号'],'移除',rel,'已移除'])
 write(man,'编号 路径 SHA256 核读提示'.split(),rows)
 if changes:
  stamp=datetime.now().strftime('%Y%m%d-%H%M%S-%f')
  write(b/('输入变化-'+stamp+'.csv'),['编号','变化','路径','新指纹'],changes)
  (b/'待复核.txt').write_text('输入有变化，请核对来源、条款及下游影响。完成后记录复核结论并移走本提示。',encoding='utf8')
 print(len(paths),'份输入，新增或改变',len(changes),'份。已有设计表保留。',out)
def refs(s):return [v.strip() for v in re.split('[,，;；、]',s) if v.strip()]
def check():
 errors=[]
 def err(v):errors.append(v)
 sourceset={x['编号']:x for x in read(man) if x['SHA256']!='已移除'}
 if {(p,h) for _,p,h in sources(root)}!={(x['路径'],x['SHA256']) for x in sourceset.values()}:err('输入已变化，重跑 init')
 if (b/'待复核.txt').exists():err('输入变更尚未复核')
 tab={};links=defaultdict(set)
 for k,s in spec.items():
  records=read(b/(k+'.csv'));tab[k]={}
  if not records and k!='决策':err(k+'表为空')
  for i,r in enumerate(records,2):
   if None in r or set(r)!=set(s.split()) or None in r.values():err(f'{k}第{i}行列数或表头异常');continue
   key=r['编号'].strip()
   if not re.fullmatch('[A-Za-z0-9_-]+',key) or key in tab[k]:err(k+'编号重复或格式错误 '+key);continue
   tab[k][key]=r
   for field,v in r.items():
    if not v.strip() or re.search('待定|待确认|TODO|TBD|待核实|未填',v,re.I):err(f'{k} {key} {field} 需补核')
   if k=='需求':
    if r['状态']!='已核':err(key+' 尚未核实')
    if not any(j.startswith('P') for j in refs(r['来源ID'])):err(key+' 缺采购来源')
    if not re.fullmatch(r'[1-9]\d{0,3}(?:[-–—][1-9]\d{0,3})?(?:[、,，][1-9]\d{0,3}(?:[-–—][1-9]\d{0,3})?)*',r['印刷页码']):err(key+' 页码格式异常')
    for lo,hi in re.findall(r'(\d+)[-–—](\d+)',r['印刷页码']):
     if int(lo)>int(hi):err(key+' 页码倒序')
   if k=='决策' and r['状态']!='已关闭':err(key+' 决策尚未关闭')
 tables=defaultdict(dict)
 for i,r in tab['字段'].items():
  t=r['表名'];c=r['字段名']
  if c in tables[t]:err(i+' 重复字段')
  tables[t][c]=r
 for t,cs in tables.items():
  if not any('PK' in r['键'] for r in cs.values()):err(t+' 缺主键')
  for r in cs.values():
   v=r['外键目标']
   if v!='无':
    a,_,c=v.partition('.');target=tables.get(a,{}).get(c)
    if not target or target['类型']!=r['类型']:err(r['编号']+' 外键不存在或类型不符')
   elif 'FK' in r['键']:err(r['编号']+' 缺外键目标')
 for k,rows in tab.items():
  for i,r in rows.items():
   for field,target in [('来源ID','来源'),('需求ID','需求'),('业务ID','业务'),('表名','表'),('关联需求','需求')]:
    if field not in r or k=='字段':continue
    for j in refs(r[field]):
     if j=='不涉及' and k=='验收' and field=='业务ID':continue
     if j not in (sourceset if target=='来源' else tables if target=='表' else tab[target]):err(i+' 无效引用 '+j)
     links[k,target].add(j)
   if k=='原型':
    for field in ['演示入口','截图路径']:
     f=(out/r[field].split('#')[0]).resolve()
     if not f.is_relative_to(out) or not f.is_file() or not f.stat().st_size:err(i+' 文件不存在或路径越界 '+field)
 for k,dest in [('验收','需求'),('数据流','业务'),('表','字段')]:
  if k=='表':continue
  for key in set(tab[dest])-links[k,dest]:err(key+' 缺'+k)
 for key,r in tab['需求'].items():
  if '功能'==r['类别'] and key not in links['业务','需求']:err(key+' 缺业务场景')
 for key in tab['业务']:
  if key not in links['原型','业务'] and not tab['业务'][key]['角色'].startswith('系统'):err(key+' 缺原型')
  if key not in links['验收','业务']:err(key+' 缺验收')
 for t in set(tables)-links['数据流','表']:err(t+' 无读写流向')
 if args.final:
  from rounds import issues
  errors.extend(issues(root,out))
  for ext in ('docx','pdf'):
   if not list((out/'05-提交候选').rglob('*.'+ext)):err('提交候选缺 '+ext)
  for f in ['逐页核查.md','评分复核.md']:
   if not (out/'04-质检'/f).is_file():err('缺 '+f)
 report=['# 关联检查','',*['- '+k+' '+str(len(v)) for k,v in tab.items()],'',*['- '+s for s in errors]]
 report+=['','只核结构与路径。原文覆盖、数值、版面、签章和实际交互需另核。']
 (out/'04-质检/关联检查.md').write_text('\n'.join(report),encoding='utf8')
 print(len(errors),'个待处理项，见 04-质检/关联检查.md')
 return int(bool(errors))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('action',choices=['init','check']);a.add_argument('project',type=Path);a.add_argument('--out',type=Path);a.add_argument('--refresh',action='store_true');a.add_argument('--final',action='store_true');args=a.parse_args()
 root=args.project.resolve();out=(args.out or root/'03-技术标成果').resolve();b=out/'00-底稿';man=b/'来源.csv'
 if out==root or any(out.is_relative_to(root/n) for n in ('采购依据','参考资料','01-采购依据','02-参考资料')):sys.exit('输出目录不能覆盖输入')
 if args.action=='init':init(root)
 elif not man.exists():sys.exit('先执行 init')
 else:sys.exit(check())
