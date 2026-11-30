"""Posiciones de bloques académicos en una cuadrícula horaria."""
from collections import defaultdict


def minutes(value):
    hour, minute = map(int, value.split(':'))
    return hour * 60 + minute


def timetable(options, blockmap):
    rooms = defaultdict(list)
    for option in options:
        for block in blockmap[option['id']]:
            key = (block['lab'] or 'Aula virtual', block['room'], block['mode'])
            rooms[key].append(dict(option=option, block=block,
                                   start=minutes(block['start']), end=minutes(block['end'])))
    result = []
    for (lab, room, mode), items in sorted(rooms.items()):
        lower = min(item['start'] for item in items) // 60 * 60
        upper = ((max(item['end'] for item in items) + 59) // 60) * 60
        points = sorted({lower, upper, *range(lower, upper, 60),
                         *(item['start'] for item in items), *(item['end'] for item in items)})
        for item in items:
            item['row'] = points.index(item['start']) + 2
            item['span'] = points.index(item['end']) - points.index(item['start'])
        lanes = 1
        for day in range(1, 8):
            endings = []
            for item in sorted((i for i in items if i['block']['day']==day), key=lambda i:(i['start'],i['end'])):
                lane = next((i for i,end in enumerate(endings) if end<=item['start']),len(endings))
                if lane==len(endings): endings.append(item['end'])
                else: endings[lane]=item['end']
                item['lane']=lane
            lanes=max(lanes,len(endings))
        for item in items:
            item['column']=2+(item['block']['day']-1)*lanes+item['lane']
        result.append(dict(lab=lab, room=room, mode=mode, items=items,
                           lanes=lanes,
                           compact_heights=' '.join(f'{(b-a)*1.3:g}px' for a,b in zip(points,points[1:])),
                           ticks=[f'{p//60:02}:{p%60:02}' for p in points[:-1]],
                           heights=' '.join(f'{(b-a)*1.6:g}px' for a,b in zip(points,points[1:]))))
    return result
