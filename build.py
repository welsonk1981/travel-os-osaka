import json,pathlib,html,datetime
root=pathlib.Path(__file__).resolve().parent
read=lambda p:json.loads((root/p).read_text())
trip=read('database/trips/osaka_20261231.json'); records=read('database/places/osaka.json')['places']; obs=read('database/observations/osaka.json'); cfg=read('database/site.json'); lookup={p['id']:p for p in records}; assert len(lookup)==len(records)
esc=lambda x:html.escape(str(x or ''),quote=True)
places={}; itineraries={}; meta={}; groups={}; previews=[]
for i,d in enumerate(trip['days']):
 key=f'day{i+1}'; date=datetime.date.fromisoformat(d['date']); label=f'{date.month}/{date.day}（{"一二三四五六日"[date.weekday()]}）'; route=cfg['routes'][i]; previews.append(dict(dayKey=key,date=label,dayLabel=f'Day {i+1}',route=route)); meta[key]=dict(label=f'Day {i+1}｜{label}',hotel='大阪住宿' if i<3 else '返程'); timeline=[]; areas=[]; area_by_activity={}
 for a in d['activities']:
  area_start=len(areas)
  ids=a.get('place_ids',[]); candidates=a.get('candidate_place_ids',[]); area_groups=a.get('place_groups',[a]); time=a['start']+('–'+a['end'] if a.get('end') else ''); entry=dict(type='action',text=esc(a['title']),time={'display':time});
  if not a.get('place_groups') and len(ids)==1 and not candidates:entry['link']=esc(lookup[ids[0]]['map_url'])
  if a.get('timeline_link'):
   ref=a['timeline_link'];entry['link']=esc(lookup[ref['place_id']]['map_url']);entry['linkLabel']=esc(ref['label'])
  if a.get('trip_note'):entry['note']=esc(a['trip_note'])
  if a.get('collapsible'):entry['collapsible']=True
  if a.get('steps'):entry['items']=[dict(type='action',text=esc(step)) for step in a['steps']]
  timeline.append(entry)
  for g in area_groups:
   candidates=g.get('candidate_place_ids',[]); allids=list(dict.fromkeys(g.get('place_ids',[])+candidates)); items=[]
   for pid in allids:
    p=lookup[pid]; places[pid]=dict(id=pid,name=esc(p['name']),mapUrl=esc(p['map_url']),description=esc(p.get('visitor_feature',p.get('note'))),hours=esc(p.get('visitor_hours',p.get('regular_hours')) if isinstance(p.get('visitor_hours',p.get('regular_hours')),str) else ''),address=esc(p.get('address')))
    o=next((o for o in obs if o['place_id']==pid and o['target_date']==d['date']),None); desc=p.get('visitor_feature'); desc='｜'.join(filter(None,[p.get('note'),o.get('reason') if o else None])) if desc is None else desc; refs=''.join(f' <a href="{esc(p[k])}" target="_blank" rel="noopener">{label} ↗</a>' for k,label in [('official_url','官網'),('guide_url','中文手冊')] if p.get(k) and 'cruise' in p.get('theme_ids',[])); items.append(dict(kind='place',placeId=pid,display=dict(label=esc(g.get('candidate_label','候選')) if pid in candidates else '',description=esc(desc)+refs,**({'hoursOverride':esc(o['visitor_hours'])} if o and 'visitor_hours' in o else {}),**({'locationLabel':esc(p['visitor_location'])} if p.get('visitor_location') else {}))))
   if items:areas.append(dict(title=esc(g['title'])+('｜擇一' if g.get('selection_mode')=='choose_one' else '｜自由選訪' if g.get('selection_mode')=='choose_many' else ''),items=items))
  area_by_activity[a['activity_id']]=areas[area_start:]
 for g in d.get('timeline_groups',[]):
  activity_ids=[a['activity_id'] for a in d['activities']]; ids=g['activity_ids']; start=activity_ids.index(ids[0]); assert activity_ids[start:start+len(ids)]==ids
  children=timeline[start:start+len(ids)]; assert len(children)==len(ids) and all(x['type']=='action' for x in children)
  if g.get('details_position')=='area':
   for aid,child in zip(ids,children):
    dest=area_by_activity[aid]
    detail={}
    if 'note' in child:detail['note']=child.pop('note')
    if 'items' in child:detail['steps']=[item['text'] for item in child.pop('items')]
    if 'linkLabel' in child:detail['linkLabel']=child.pop('linkLabel');detail['link']=child['link']
    child.pop('collapsible',None)
    if detail:
     assert len(dest)==1;dest[0]['tripDetail']=detail
  time=d['activities'][start]['start']+'–'+d['activities'][start+len(ids)-1]['end'];timeline[start:start+len(ids)]=[dict(type='group',title=esc(g['title']),time={'display':time},collapsible=True,items=children)]
 if not timeline:timeline=[dict(type='action',text='行程待補',time={'display':''})]
 itineraries[key]=dict(route=route,timeline=timeline);groups[key]=areas
p=lookup['OSK-050']; cfg.update(homePreviews=previews,flights=cfg.get("flights",[]),rental=None,lodging=[dict(date='12/31–1/3',name='大阪住宿｜'+esc(p['address'] or p['name']),mapUrl=esc(p['map_url']),platform='',parking='')],mustDoByDate=cfg.get("mustDoByDate",{})); db=dict(databaseVersion='2.0',updatedAt=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec='seconds'),projects={'2026-osaka':dict(places=places,itineraries=itineraries,dayMeta=meta,displayGroups=groups,siteConfig=cfg)})
raw=json.dumps(db,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c'); (root/'data/master-database.json').write_text(raw); template=(root/'template.html').read_text();assert template.count('__TRAVEL_DATA__')==1; (root/'index.html').write_text(template.replace('__TRAVEL_DATA__',raw));print(len(records),len(places),sum(len(d['activities']) for d in trip['days']))
