"""从已填写的工作表生成三种 Mermaid 源图、字段字典和需求追踪矩阵。"""
from bid import *
def label(v):
 return re.sub(r'[\x00-\x1f]', ' ', v).replace('"','＂').replace('<','＜').replace('>','＞').replace('|','｜').replace('&','＆')
def derive(out):
 b=out/'00-底稿';dest=out/'01-架构与数据/自动生成';dest.mkdir(exist_ok=True,parents=True)
 data={k:read(b/(k+'.csv')) for k in spec}
 flow=['flowchart LR'];states=['flowchart LR'];er=['erDiagram'];names={}
 def node(title,lines):
  key=(id(lines),title)
  if key not in names:
   names[key]='N'+str(len(names)+1);lines.append(f'  {names[key]}["{label(title)}"]')
  return names[key]
 def edge(lines,start,msg,end):
  a=node(start,lines);c=node(end,lines);lines.append(f'  {a} -->|"{label(msg)}"| {c}')
 for r in data['业务']:
  edge(states,r['场景']+' / '+r['前态'],r['编号']+' '+r['角色']+'·'+r['动作'],r['场景']+' / '+r['后态'])
 for r in data['数据流']:
  edge(flow,r['来源'],r['编号']+' '+r['接口或事件']+' / '+r['输入字段'],r['去向'])
  for table in refs(r['表名']):
   if '读' in r['读写']:edge(flow,table,r['编号']+' 读',r['去向'])
   if '写' in r['读写']:edge(flow,r['去向'],r['编号']+' 写',table)
  if r['输出及回执']!='无':edge(flow,r['去向'],r['输出及回执'],r['来源'])
 table=defaultdict(list);rel=set()
 for r in data['字段']:
  name=r['表名'];col=r['字段名']
  if not all(re.fullmatch('[a-zA-Z_][a-zA-Z_0-9]*',s) for s in [name,col]):sys.exit('请用英文物理表名及字段名 '+r['编号'])
  typ=re.sub('[^a-zA-Z0-9_]','_',r['类型']);keys=', '.join(x for x in ['PK','FK','UK'] if x in r['键'])
  table[name].append('    '+typ+' '+col+' '+keys)
  if r['外键目标']!='无':
   parent=r['外键目标'].split('.')[0];card='|o' if r['可空']=='是' else '||'
   rel.add('  '+parent+' '+card+'..'+('o|' if 'UK' in keys else 'o{')+' '+name+' : "'+col+'"')
 for t,cols in table.items():er.extend(['  '+t+' {',*cols,'  }'])
 er.extend(sorted(rel))
 for n,lines in [('业务状态',states),('数据流向',flow),('核心表关系',er)]:
  (dest/(n+'.mmd')).write_text('\n'.join(lines)+'\n',encoding='utf8')
 matrix=[]
 for r in data['需求']:
  jobs=[a['编号'] for a in data['业务'] if r['编号'] in refs(a['需求ID'])]
  def match(k):return [x for x in data[k] if set(refs(x['业务ID']))&set(jobs)]
  flows=match('数据流')
  matrix.append([r['编号'],r['原文定位'],r['章节'],r['印刷页码'],'、'.join(jobs),'、'.join(x['编号'] for x in flows),'、'.join(sorted({t for x in flows for t in refs(x['表名'])})),'、'.join(x['编号'] for x in match('原型')),'、'.join(x['编号'] for x in data['验收'] if r['编号'] in refs(x['需求ID'])),r['状态']])
 write(dest/'追踪矩阵.csv','需求 原文 章节 页码 业务 流向 表 原型 验收 状态'.split(),matrix)
 html=['<!doctype html><meta charset="utf-8"><title>设计核对</title><style>body{font:15px/1.6 sans-serif;margin:3%;color:#163448}table{border-collapse:collapse}td,th{border:1px solid #bad0da;padding:7px;min-width:65px;overflow-wrap:anywhere}th{background:#e9f4f7}section{overflow:auto}a{color:#006568}</style><h1>需求与设计核对</h1><p>内部复核用。表格由底稿生成，重新生成会覆盖本目录。</p>']
 for k,rows in [('追踪矩阵',read(dest/'追踪矩阵.csv')),*data.items()]:
  if not rows:continue
  html+=['<h2>'+k+'</h2><section><table><tr>'+''.join('<th>'+escape(c)+'</th>' for c in rows[0])+'</tr>']
  for row in rows:html+=['<tr>'+''.join('<td>'+escape(v)+'</td>' for v in row.values())+'</tr>']
  html+=['</table></section>']
 (dest/'设计核对.html').write_text(''.join(html),encoding='utf8')
if __name__=='__main__':derive(Path(sys.argv[1]).resolve())
