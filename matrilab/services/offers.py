"""Revisión explícita y trazable de posibles duplicados de la oferta."""
import hashlib
import json


def duplicate_pairs(options, blockmap):
    pairs=[]
    for index, option in enumerate(options):
        for other in options[:index]:
            if any(str(option[key]).strip().casefold()!=str(other[key]).strip().casefold()
                   for key in ('period','code','group_name')):
                continue
            if not option['code'].strip() or not option['group_name'].strip():
                continue
            same=any((a['day'],a['start'],a['end'])==(b['day'],b['start'],b['end'])
                     for a in blockmap[option['id']] for b in blockmap[other['id']])
            if not same: continue
            first,second=sorted((option['id'],other['id']))
            fields=('id','period','code','course','series','group_name','teacher','lab','room','day','start','end','mode','capacity','published','origin','raw')
            content=sorted([{key:row[key] for key in fields} for row in (option,other)], key=lambda row:row['id'])
            payload=[content,blockmap[first],blockmap[second]]
            fingerprint=hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
            pairs.append({'first':first,'second':second,'fingerprint':fingerprint,
                          'course':option['course'],'group':option['group_name']})
    return pairs
