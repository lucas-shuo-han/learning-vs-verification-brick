"""Read saved evaluation artifacts and refresh a compact local Markdown dashboard."""
import argparse,json,time,traceback,hashlib
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'output/overnight_20261122'
TESTS=OUT/'tests_remote_8way'
TARGET=OUT/'TEST_PROGRESS.md'
LABELS=[('le15','第一份 checkpoint（≤15 轮训练组）'),('16to30_partial','第二份 checkpoint（16–30 轮训练组，未训完）')]
STAGES={'generating':'生成中','prefilling':'预填充中','waiting_prefill':'等待预填充','preparing':'准备输入',
        'request_error':'推理异常','idle':'工具执行 / 等待下一轮'}

def read(path,default=None):
    try:return json.loads(path.read_text(encoding='utf-8'))
    except (OSError,ValueError):return default

def cell(value,limit=140):
    value=' '.join(str(value or '').split()).replace('|','&#124;').replace('<','&lt;').replace('>','&gt;')
    return value if len(value)<=limit else value[:limit]+'…'

def link(path):
    import os
    return quote(os.path.relpath(path,TARGET.parent).replace('\\','/'),safe='/')

def rounds(record):
    """Use completed tool snapshots as evidence; requested tools remain marked pending."""
    tools=defaultdict(list)
    for path in sorted((record/'tool_states').glob('*/tool.json')):
        data=read(path,{})
        if data.get('turn'):tools[int(data['turn'])].append(data)
    rows=[];seen={}
    for folder in sorted((record/'requests').glob('*')):
        if not folder.is_dir() or not folder.name.isdigit():continue
        turn=int(folder.name);response=read(folder/'response.json')
        message=(response or {}).get('choices',[{}])[0].get('message',{})
        calls=message.get('tool_calls') or [];saved=tools.get(turn,[])
        by_id={tool.get('tool_call_id'):tool for tool in saved if tool.get('tool_call_id')}
        actions=[]
        for call in calls:
            tool=by_id.get(call.get('id'));name=call.get('function',{}).get('name','?')
            actions.append(name+(' ✓' if tool and tool.get('ok') else ' ✗' if tool else '（待执行 / 执行中）'))
        if not calls:actions=[tool.get('name','?')+(' ✓' if tool.get('ok') else ' ✗') for tool in saved]
        if not actions:actions=['等待模型回复' if not response else '文本回复：'+cell(message.get('content'),85)]
        raw=read(folder/'raw_generation.json',{}) or {}
        repeat_of=None
        if raw.get('text'):
            digest=hashlib.sha256(raw['text'].encode()).hexdigest()
            repeat_of=seen.get(digest)
            if repeat_of is None:seen[digest]=turn
            else:actions.append(f'⚠ 与第 {repeat_of} 轮输出完全相同')
        usage=read(folder/'usage.json',{}).get('usage',{})
        images=[]
        for tool in saved:
            candidates=[record/path for path in tool.get('images',[]) if (record/path).is_file()]
            if candidates:
                # Show one contact sheet per tool, with links to additional views.
                images.append(f'![{tool.get("name","图片")}]({link(candidates[0])})')
                images.extend(f'[图{i+2}]({link(path)})' for i,path in enumerate(candidates[1:]))
        rows.append({'turn':turn,'actions':' → '.join(actions),'images':' '.join(images) or '—',
                     'tokens':usage.get('completion_tokens'),'response':bool(response),'repeat_of':repeat_of})
    return rows

def refresh():
    global TESTS
    active=read(OUT/'active_agent_test.json',{}) or {}
    TESTS=Path(active.get('tests_dir',str(TESTS)))
    groups=read(ROOT/'test_assets/test_cases.json',{})
    cases=[case for values in groups.values() for case in values]
    status=read(OUT/'monitor_status.json',{})
    stopped=status.get('stage')=='stopped_by_user'
    health=read(TESTS/'worker_health.json',[]) or []
    details=[];completed=finalized=0
    selected_labels=[pair for pair in LABELS if pair[0] in active.get('labels',['le15','16to30_partial'])]
    for label,title in selected_labels:
        items=[]
        for case in cases:
            job=TESTS/label/'jobs'/case['sample_id'];task=job/case['sample_id']
            configuration=read(job/'configuration.json',{}) or {}
            record_root=Path(configuration['record_root']) if configuration.get('record_root') else task/'records'
            records=sorted(record_root.glob('*'),key=lambda path:path.name)
            record=records[-1] if records else None
            receipt=read(task/'receipt.json');exit_status=read(job/'exit.json')
            rows=rounds(record) if record else []
            worker=next((x for x in health if x.get('checkpoint')==label and x.get('sample_id')==case['sample_id']),{})
            turn=rows[-1]['turn'] if rows else 0
            current=STAGES.get(worker.get('stage'),'运行中')
            if not (job/'dispatch.json').exists():current='排队中'
            elif not rows:current='启动中'
            if receipt:
                completed+=1;finalized+=bool(receipt.get('finalized'))
                current='异常结束' if receipt.get('error') else '已 finalize' if receipt.get('finalized') else '已结束，未 finalize'
            elif exit_status:current='进程已退出，缺少回执'
            if not receipt and rows and not rows[-1]['response'] and worker.get('stage')=='generating':
                current+=f"（{worker.get('tokens',0):,} token）"
            if stopped and not receipt:current='已停止（本轮未完成）' if rows else '未开始（测试已停止）'
            finished=[row for row in rows if row['response']]
            if not stopped and not receipt and finished and finished[-1].get('repeat_of'):
                current+=' · 重复动作'
            items.append(dict(case=case,job=job,record=record,receipt=receipt,rows=rows,turn=turn,current=current))
        details.append((title,items))
    now=datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S %Z')
    snapshot=datetime.fromtimestamp(status['time']).astimezone().strftime('%H:%M:%S') if status.get('time') else '未知'
    total=len(cases)*len(selected_labels)
    concurrency=active.get('concurrency',8)
    max_new_tokens=active.get('max_new_tokens',65536)
    lines=['# '+active.get('title','测试进度'),'',f'更新：{now} · 每 10 秒刷新 · 完成 {completed}/{total} · finalized {finalized}',
        f'{concurrency} 路并行；每作品最多 30 轮，每轮最多 {max_new_tokens:,} 新 token。测试状态采样：{snapshot}。',
        '轮数按模型请求计；工具 ✓/✗ 表示实际执行结果，finalized 不等同于语义质量评分。',
        '运行中的回复尚未返回时，工具动作暂不可见；渲染后图片自动出现在对应轮次。','']
    if stopped:
        lines[2]=f'已按用户要求停止 · 最终更新：{now} · 完成 {completed}/{total} · finalized {finalized}'
        lines.insert(3,'本地测试进程和远程推理已停止，历史记录保留；未完成的回复不计为完成。')
    for title,items in details:
        lines += [f'## {title}','','| 作品 | 要求 | 当前轮数 | 状态 |','|---|---|---:|---|']
        for item in items:
            case=item['case'];lines.append(f"| {case['sample_id']} | {cell(case['prompt'])} | {item['turn']}/30 | {cell(item['current'])} |")
        lines.append('')
        for item in items:
            if not item['record']:continue
            case=item['case']
            lines += [f"<details><summary>{case['sample_id']} · {item['turn']}/30 · {cell(item['current'])}</summary>",
                '',f"要求：{cell(case['prompt'])}",'','| 轮次 | 动作 | 输出 token | 渲染图片 |','|---:|---|---:|---|']
            for row in item['rows']:
                tokens=row['tokens'] if row['tokens'] is not None else '生成中'
                lines.append(f"| {row['turn']} | {cell(row['actions'],350)} | {tokens} | {row['images']} |")
            receipt=item['receipt'] or {}
            if receipt.get('error'):lines+=['',f"异常：{cell(receipt['error'][-400:],400)}"]
            lines += ['',f"[完整记录]({link(item['record'])}/) · [进程日志]({link(item['job']/'process.log')})",'','</details>','']
    text='\n'.join(lines)+'\n';TARGET.parent.mkdir(parents=True,exist_ok=True)
    temp=TARGET.with_suffix('.md.tmp');temp.write_text(text,encoding='utf-8');temp.replace(TARGET)
    return status.get('stage')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--once',action='store_true');args=parser.parse_args()
    while True:
        try:stage=refresh()
        except Exception:traceback.print_exc();stage=None
        if args.once or stage in {'eight_way_tests_finished','eight_way_tests_failed','five_way_tests_finished','five_way_tests_failed','stopped_by_user'}:break
        time.sleep(10)
