"""为技术标保留可核对的轮次、反馈和增量文件副本。"""
import argparse,json,os,shutil,tempfile,re
from pathlib import Path
from datetime import datetime
from urllib.parse import quote
from bid import digest,sources,dirs

history='06-协作记录'
board='本轮交接.md'
ignored={'00-底稿/进度.md','04-质检/关联检查.md','00-底稿/本轮记录.json'}
def files(out):
 for name in dirs:
  for f in sorted((out/name).rglob('*')):
   rel=f.relative_to(out)
   if not f.is_file() or rel.as_posix() in ignored or f.name.startswith(('~$','.~')):continue
   if any(s.startswith('.') or s in ('node_modules','__pycache__','venv') for s in rel.parts):continue
   if f.is_symlink() or not f.resolve().is_relative_to(out):raise ValueError('工作区链接需另行核对 '+str(rel))
   yield rel.as_posix(),digest(f)
def last(out):
 root=out/history
 names=sorted([p for p in root.glob('R*') if re.fullmatch('R[0-9]{5}',p.name)])
 if not names:return {'轮次':'R00000','事项':{},'文件':{},'来源':{}}
 a=json.loads((names[-1]/'记录.json').read_text(encoding='utf8'))
 if a['轮次']!=names[-1].name:raise ValueError('轮次目录与记录不一致')
 return a
def diff(old,new):
 return [f'{("新增" if p not in old else "移除" if p not in new else "修改")} {p}' for p in sorted(old.keys()|new.keys()) if old.get(p)!=new.get(p)]
def changes(root,out,prev):
 source={p:h for _,p,h in sources(root)}
 work=dict(files(out))
 return source,work,diff(prev['来源'],source),diff({p:v['指纹'] for p,v in prev['文件'].items()},work)
def blockers(a):
 return [i+' '+r['状态']+' '+r['内容'] for i,r in a['事项'].items() if r['状态'] not in ['已确认','已取消']]
def issues(root,out):
 a=last(out)
 if a['轮次']=='R00000':return ['未建立轮次记录，先核实当前基稿和反馈']
 _,_,u,v=changes(root,out,a)
 return blockers(a)+['上一轮后有变化 '+s for s in u+v]
def summary(a):
 lines=['# '+a['轮次']+'　'+a['阶段'],'',a['时间']+'　·　接续 '+a['基于'],'','## 这一轮做了什么',a['变更'],'','## 核验范围',a['核验'],'','## 先看这些文件']
 for p in a['审阅']:
  lines.append('- ['+p+']('+quote(p)+')　归档于 '+a['文件'][p]['轮次'])
 lines+=['','## 未决与返工']
 for i,r in a['事项'].items():
  if r['状态'] not in ['已确认','已取消']:lines.append('- '+i+'　'+r['状态']+'　'+r['内容']+'　影响 '+r['影响']+'　'+r['依据'])
 if not blockers(a):lines.append('无已记录的未决事项。仍需执行交付核查。')
 lines+=['','## 已确认与已取消']
 for i,r in a['事项'].items():
  if r['状态'] in ['已确认','已取消']:lines.append('- '+i+'　'+r['状态']+'　'+r['内容']+'　'+r['依据']+'　记录于 '+r['轮次'])
 lines+=['','## 下次从这里继续',a['下一步'],'','[本轮完整记录与文件清单]('+history+'/'+a['轮次']+'/记录.json)','']
 return '\n'.join(lines)
def save(root,out,prev,patch):
 for k in ['基于','阶段','变更','核验','下一步']:
  if not isinstance(patch.get(k),str) or not patch[k].strip():raise ValueError('缺 '+k)
 if patch['基于']!=prev['轮次']:raise ValueError('已出现新轮次，请重新 status 并合并')
 seq=f"R{int(prev['轮次'][1:])+1:05d}"
 if not isinstance(patch.get('审阅'),list) or not patch['审阅']:raise ValueError('列出本轮实际审阅文件')
 src,work,u,v=changes(root,out,prev)
 for p in patch['审阅']:
  if p not in work:raise ValueError('审阅文件不在工作区 '+p)
 items=prev['事项'].copy()
 for i,r in patch.get('事项',{}).items():
  if not re.fullmatch('M[0-9]+',i) or r.get('状态') not in ['待确认','待修改','待复核','已确认','已取消','暂缓']:raise ValueError('无效事项或状态 '+i)
  if not all(isinstance(r.get(k),str) and r[k].strip() for k in ['内容','影响','依据']):raise ValueError('事项缺少内容、影响或依据 '+i)
  if r['状态'] in ['已确认','已取消'] and not r['依据'].startswith(('用户明确','采购原文','正式澄清')):raise ValueError('关闭事项需明确的可追溯依据 '+i)
  items[i]={**r,'轮次':seq}
 records={}
 folder=out/history;folder.mkdir(exist_ok=True)
 tmp=Path(tempfile.mkdtemp(prefix='.round-',dir=folder))
 try:
  for p,h in work.items():
   old=prev['文件'].get(p)
   if old and old['指纹']==h:
    archived=folder/old['轮次']/'副本'/p
    if not archived.is_file() or digest(archived)!=h:raise ValueError('历史副本丢失或被改动 '+p)
    records[p]=old
   else:
    copy=tmp/'副本'/p;copy.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(out/p,copy)
    if digest(copy)!=h:raise ValueError('保存时文件发生变化 '+p)
    records[p]={'轮次':seq,'指纹':h}
  a={**patch,'轮次':seq,'时间':datetime.now().astimezone().isoformat(timespec='seconds'),'事项':items,'文件':records,'来源':src,'输入变化':u,'工作稿变化':v}
  (tmp/'记录.json').write_text(json.dumps(a,ensure_ascii=False,indent=2),encoding='utf8')
  if (folder/seq).exists():raise ValueError('轮次冲突')
  tmp.rename(folder/seq)
 finally:
  if tmp.exists():shutil.rmtree(tmp)
 doc=out/board
 if not doc.exists() or (prev['轮次']!='R00000' and doc.read_text(encoding='utf8')==summary(prev)):
  doc.write_text(summary(a),encoding='utf8')
 else:
  (out/(seq+'-'+board)).write_text(summary(a),encoding='utf8');print('保留人工编辑的交接页，另存新一轮')
 print(seq,'已保存。未关闭事项',len(blockers(a)))
def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('action',choices=['status','save','recover']);parser.add_argument('project',type=Path)
 parser.add_argument('--out',type=Path);parser.add_argument('--record',type=Path);parser.add_argument('--round')
 args=parser.parse_args();root=args.project.resolve();out=(args.out or root/'03-技术标成果').resolve()
 if not (out/'00-底稿/来源.csv').is_file():raise ValueError('请先初始化')
 a=last(out)
 if args.action=='status':
  if a['轮次']=='R00000':print('尚无历史。初次保存基于 R00000。');return
  print(summary(a));_,_,u,v=changes(root,out,a)
  print('上次保存后发生的变化',len(u+v));print('\n'.join(u+v))
 elif args.action=='save':
  if not args.record:raise ValueError('请提供 --record')
  save(root,out,a,json.loads(args.record.read_text(encoding='utf-8-sig')))
 else:
  if not re.fullmatch('R[0-9]{5}',args.round or ''):raise ValueError('指定 --round R00001')
  folder=out/history;rec=json.loads((folder/args.round/'记录.json').read_text(encoding='utf8'))
  dest=folder/('恢复-'+args.round+'-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'));dest.mkdir()
  for p,r in rec['文件'].items():
   src=folder/r['轮次']/'副本'/p;target=dest/p
   if not src.resolve().is_relative_to(folder.resolve()) or not target.resolve().is_relative_to(dest) or digest(src)!=r['指纹']:raise ValueError('历史副本异常 '+p)
   target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,target)
  print('已恢复至独立副本',dest)
if __name__=='__main__':
 try:main()
 except (ValueError,OSError,KeyError) as e:sys.exit(str(e))
