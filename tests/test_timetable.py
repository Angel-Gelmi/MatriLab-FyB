from matrilab.services.timetable import timetable


def test_intervalos_y_opciones_independientes_sin_superposicion_visual():
    options=[{'id':1},{'id':2},{'id':3}]
    def block(day,start,end):
        return dict(day=day,start=start,end=end,lab='Lab 01',room='H-212',mode='Virtual')
    blocks={1:[block(1,'08:00','11:00')],2:[block(1,'09:00','10:00')],3:[block(3,'08:00','09:00')]}
    tables=timetable(options,blocks)
    assert len(tables)==1
    table=tables[0]; items={i['option']['id']:i for i in table['items']}
    assert items[1]['span']==3 and items[1]['row']==2
    assert items[1]['column']!=items[2]['column']
    assert items[3]['column']>items[2]['column']
    assert len(table['items'])==3


def test_escala_compacta_proporcional_incluso_en_fracciones_de_hora():
    blocks = {1: [dict(day=1, start='08:00', end='09:00', lab='L', room='A', mode='Presencial')],
              2: [dict(day=2, start='08:15', end='08:30', lab='L', room='A', mode='Presencial')]}
    table = timetable([{'id': 1}, {'id': 2}], blocks)[0]
    assert table['heights'] == '24px 24px 48px'
    assert table['compact_heights'] == '19.5px 19.5px 39px'
    assert sum(float(v[:-2]) for v in table['heights'].split()) == 96
