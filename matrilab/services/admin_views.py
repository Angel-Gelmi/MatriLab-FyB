"""Consultas de presentación; nunca modifican oferta ni matrículas."""
from collections import defaultdict
from math import ceil
from .offer_validation import publication_issues
from .timetable import timetable

VIEWS = {'resumen':'Resumen administrativo', 'oferta':'Horarios y oferta',
         'importacion':'Importar Excel', 'laboratorios':'Laboratorios y aforos',
         'periodos':'Períodos académicos', 'matriculas':'Matrículas y reportes',
         'usuarios':'Usuarios'}


def build_view(conn, period, args):
    rows = [dict(r) for r in conn.execute("""SELECT o.*,
        (SELECT count(*) FROM selections s WHERE s.option_id=o.id AND s.status='confirmed') AS confirmed,
        (SELECT count(*) FROM selections s WHERE s.option_id=o.id AND s.status='reserved') AS reserved
        FROM options o WHERE o.period=? ORDER BY o.course,o.group_name,o.day,o.start""", (period,))]
    extras=defaultdict(list)
    block_fields=('day','start','end','teacher','lab','room','mode','origin','raw')
    for block in conn.execute('SELECT b.* FROM option_blocks b JOIN options o ON o.id=b.option_id WHERE o.period=? ORDER BY b.day,b.start',(period,)):
        extras[block['option_id']].append(dict({k:block[k] for k in block_fields},block_id=block['id']))
    blockmap={o['id']:[dict({k:o[k] for k in block_fields},block_id=None)]+extras[o['id']] for o in rows}
    issues=publication_issues(conn,rows,blockmap)
    for o in rows:
        o['occupied']=o['confirmed']+o['reserved']
        o['available']=max(0,o['capacity']-o['occupied'])
        o['issues']=issues[o['id']]
        o['pending']=bool(o['issues'])
    published=[o for o in rows if o['published']]
    stats={'groups':len(published),'drafts':len(rows)-len(published),
           'pending':sum(o['pending'] for o in rows if not o['published']),
           'capacity':sum(o['capacity'] for o in published),
           'confirmed':sum(o['confirmed'] for o in published),
           'reserved':sum(o['reserved'] for o in published),
           'available':sum(o['available'] for o in published)}
    stats['students']=conn.execute("SELECT count(DISTINCT s.user_id) FROM selections s JOIN options o ON o.id=s.option_id WHERE o.period=? AND s.status='confirmed'",(period,)).fetchone()[0]
    stats['occupancy']=round(100*(stats['confirmed']+stats['reserved'])/stats['capacity'],1) if stats['capacity'] else 0
    stats['progress']=round(100*len(published)/len(rows)) if rows else 0
    labs={}
    for o in rows:
        seen=set()
        for b in blockmap[o['id']]:
            if b['mode']!='Presencial' or not b['lab']: continue
            key=(b['lab'],b['room'])
            lab=labs.setdefault(key,dict(name=key[0],room=key[1],groups=0,capacity=0,occupied=0,confirmed=0,limit=None))
            if key in seen: continue
            seen.add(key);lab['groups']+=1
            if o['published']:
                lab['capacity']+=o['capacity'];lab['occupied']+=o['occupied'];lab['confirmed']+=o['confirmed']
    for limit in conn.execute('SELECT * FROM lab_limits'):
        for key,lab in labs.items():
            if tuple(v.strip().casefold() for v in key)==(limit['lab'],limit['room']): lab['limit']=limit['capacity']
        if not any(tuple(v.strip().casefold() for v in key)==(limit['lab'],limit['room']) for key in labs):
            labs[(limit['lab'],limit['room'])]=dict(name=limit['lab'],room=limit['room'],groups=0,capacity=0,occupied=0,confirmed=0,limit=limit['capacity'])
    stats['labs']=sum(lab['capacity']>0 for lab in labs.values())
    search=args.get('q','').strip().casefold()
    filtered=[]
    for o in rows:
        bs=blockmap[o['id']]
        if search and search not in f"{o['code']} {o['course']} {o['teacher']} {' '.join(b['teacher'] for b in bs)}".casefold(): continue
        if args.get('lab') and not any(b['lab']==args['lab'] for b in bs): continue
        if args.get('day') and not any(str(b['day'])==args['day'] for b in bs): continue
        if args.get('mode') and not any(b['mode']==args['mode'] for b in bs): continue
        state=args.get('state')
        if state=='publicado' and not o['published']: continue
        if state=='borrador' and o['published']: continue
        if state=='pendiente' and (o['published'] or not o['pending']): continue
        filtered.append(o)
    sort=args.get('sort','pending')
    if sort not in ('pending','course','code','group_name','day','available'): sort='pending'
    if sort=='pending':
        filtered.sort(key=lambda o:(not (o['pending'] and not o['published']),o['course'].casefold(),o['id']))
    else:
        filtered.sort(key=lambda o:o[sort].casefold() if isinstance(o[sort],str) else o[sort],reverse=args.get('order')=='desc')
    try: page=max(1,int(args.get('page','1')))
    except ValueError: page=1
    pages=max(1,ceil(len(filtered)/20));page=min(page,pages)
    enrollments=[dict(r) for r in conn.execute("""SELECT u.code AS student_code,u.name,o.code,o.course,o.group_name,
        s.status FROM selections s JOIN users u ON u.id=s.user_id JOIN options o ON o.id=s.option_id
        WHERE o.period=? AND s.status IN ('reserved','confirmed') ORDER BY o.course,o.group_name,u.name""",(period,))]
    visual=[]
    for o in filtered:
        try:
            from datetime import datetime
            if all(b['day'] in range(1,8) and datetime.strptime(b['start'],'%H:%M') < datetime.strptime(b['end'],'%H:%M') for b in blockmap[o['id']]):
                visual.append(o)
        except (ValueError,TypeError):
            pass
    return dict(timetables=timetable(visual,blockmap),unplaced=len(filtered)-len(visual),all_options=rows,options=filtered[(page-1)*20:page*20],calendar_options=filtered,
                blockmap=blockmap,stats=stats,labs=list(labs.values()),
                lab_names=sorted({b['lab'] for bs in blockmap.values() for b in bs if b['lab']}),
                total=len(filtered),page=page,pages=pages,enrollments=enrollments)
