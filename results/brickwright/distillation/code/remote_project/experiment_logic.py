"""Pure experiment rules shared by evaluation and tests."""
import json,random
from collections import defaultdict

class RepeatedAction(Exception):pass


def canonical_action(calls,content):
    actions=[]
    for call in calls:
        f=call['function'];args=f.get('arguments',{})
        if isinstance(args,str):args=json.loads(args)
        actions.append({'name':f['name'],'arguments':args})
    value={'calls':actions} if actions else {'content':content.strip()} if content and content.strip() else None
    return json.dumps(value,sort_keys=True,ensure_ascii=False) if value else None

class RepeatGuard:
    def __init__(self,limit=3):self.limit=limit;self.previous=None;self.count=0;self.repeated_rounds=0
    def observe(self,calls,content):
        current=canonical_action(calls,content)
        self.count=self.count+1 if current is not None and current==self.previous else 1 if current else 0
        if self.count>1:self.repeated_rounds+=1
        self.previous=current
        return bool(self.limit and self.count>=self.limit)

def choose_works(rows,count,seed=42,split='train'):
    buckets=defaultdict(list);objects=set()
    for row in sorted(rows,key=lambda x:x['sample_id']):
        if row['split']!=split or row['turns']>30 or row['object_id'] in objects:continue
        buckets[row['category_id']].append(row);objects.add(row['object_id'])
    rng=random.Random(seed)
    for rows in buckets.values():rng.shuffle(rows)
    chosen=[]
    while len(chosen)<count:
        before=len(chosen)
        for category in sorted(buckets):
            if buckets[category] and len(chosen)<count:chosen.append(buckets[category].pop())
        if len(chosen)==before:raise ValueError('Insufficient eligible distinct works')
    return chosen

def normalize_target(message,tool_names):
    target={'role':'assistant','content':message.get('content') or ''}
    calls=[]
    for call in message.get('tool_calls') or []:
        f=call['function'];arguments=f.get('arguments',{})
        if isinstance(arguments,str):arguments=json.loads(arguments)
        if f['name'] not in tool_names or not isinstance(arguments,dict):raise ValueError('Invalid teacher tool call')
        calls.append({'id':call['id'],'type':'function','function':{'name':f['name'],'arguments':arguments}})
    if calls:target['tool_calls']=calls
    if not calls and not target['content']:raise ValueError('Empty teacher label')
    return target

def rank_metrics(metrics):
    return (metrics.get('finalized',0),-metrics.get('loops',0),-metrics.get('errors',0))
