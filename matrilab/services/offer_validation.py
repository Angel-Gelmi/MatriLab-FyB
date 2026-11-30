"""Diagnóstico compartido por revisión y publicación, sin modificar datos."""
from datetime import datetime
from .offers import duplicate_pairs


def publication_issues(conn, rows, grouped):
    issues = {o['id']: [] for o in rows}

    def add(oid, message):
        if message not in issues[oid]:
            issues[oid].append(message)

    def text(value):
        return str(value or '').strip()

    valid_times = {}
    limits = {(r['lab'], r['room']): r['capacity'] for r in conn.execute('SELECT * FROM lab_limits')}
    for o in rows:
        oid = o['id']
        for key, label in [('code', 'código del curso'), ('course', 'nombre del curso')]:
            if not text(o[key]):
                add(oid, f'Falta {label}. Complétalo en «Revisar».')
        for pos, b in enumerate(grouped[oid]):
            prefix = f'Bloque {pos + 1}: '
            if b['day'] not in range(1, 8):
                add(oid, prefix + 'selecciona un día válido de lunes a domingo.')
            if b['mode'] not in ('Presencial', 'Virtual'):
                add(oid, prefix + 'selecciona modalidad Presencial o Virtual.')
            if b['mode'] == 'Presencial':
                for key, label in [('lab', 'laboratorio'), ('room', 'aula')]:
                    if not text(b[key]):
                        add(oid, prefix + f'falta {label} para la clase presencial.')
                limit = limits.get((text(b['lab']).casefold(), text(b['room']).casefold()))
                if limit is None:
                    add(oid, prefix + 'falta confirmar el aforo del ambiente en Laboratorios.')
                elif 15 > limit:
                    add(oid, prefix + f'el cupo de 15 supera el aforo de {limit}. Revisa la ubicación o el aforo en Laboratorios.')
            valid = True
            for key, label in [('start', 'inicio'), ('end', 'fin')]:
                try:
                    value = text(b[key])
                    if not value:
                        add(oid, prefix + f'falta hora de {label}. Completa el horario en «Corregir».')
                        valid = False
                    elif datetime.strptime(value, '%H:%M').strftime('%H:%M') != value:
                        raise ValueError()
                except ValueError:
                    add(oid, prefix + f'hora de {label} inválida; usa HH:MM en «Corregir».')
                    valid = False
            if valid and b['start'] >= b['end']:
                add(oid, prefix + 'la hora de inicio debe ser anterior al fin. Edita el borrador en «Corregir».')
                valid = False
            valid_times[(oid, pos)] = valid and b['day'] in range(1, 8)

    for i, o in enumerate(rows):
        for other in rows[:i]:
            if text(o['code']) and text(o['code']).casefold() == text(other['code']).casefold() and text(o['course']).casefold() != text(other['course']).casefold():
                for current, peer in [(o, other), (other, o)]:
                    add(current['id'], f"El curso {o['code']} tiene nombres diferentes en el horario #{peer['id']}. Unifica el nombre en «Revisar».")
        for pos, b in enumerate(grouped[o['id']]):
            if not valid_times[(o['id'], pos)]:
                continue
            for other in rows[:i + 1]:
                for p, prior in enumerate(grouped[other['id']]):
                    if other['id'] == o['id'] and p >= pos:
                        continue
                    if not valid_times[(other['id'], p)] or b['day'] != prior['day'] or not (b['start'] < prior['end'] and prior['start'] < b['end']):
                        continue
                    if other['id'] == o['id']:
                        add(o['id'], f'Los bloques {p + 1} y {pos + 1} se cruzan. Revisa el Excel o la agrupación.')
                        continue
                    room = b['mode'] == prior['mode'] == 'Presencial' and text(b['room']) and text(b['room']).casefold() == text(prior['room']).casefold()
                    teacher = text(b['teacher']).casefold()
                    teacher_conflict = teacher not in ('', 'por asignar') and teacher == text(prior['teacher']).casefold()
                    if room or teacher_conflict:
                        reason = ' y '.join(label for flag, label in [(room, 'aula'), (teacher_conflict, 'docente')] if flag)
                        add(o['id'], f"Bloque {pos + 1}: Conflicto de {reason} con horario #{other['id']}, bloque {p + 1}. Revisa ambos horarios.")
                        add(other['id'], f"Bloque {p + 1}: Conflicto de {reason} con horario #{o['id']}, bloque {pos + 1}. Revisa ambos horarios.")
    for pair in duplicate_pairs(rows, grouped):
        if not conn.execute('SELECT 1 FROM duplicate_reviews WHERE first_id=? AND second_id=? AND fingerprint=?', (pair['first'], pair['second'], pair['fingerprint'])).fetchone():
            for oid, peer in [(pair['first'], pair['second']), (pair['second'], pair['first'])]:
                add(oid, f'Posible duplicado con horario #{peer}. Resuélvelo en «Revisar posibles duplicados».')
    return issues
