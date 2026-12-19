#!/usr/bin/env python3
"""Baut aus Termine/Samstagsplan_1b-2b_2026-27.json die Kalenderdatei DAA-Samstagsplan-1b-2b.ics.

Ein Eintrag pro Samstag (erster Block bis letzter Block), Stunden, Dozent und Raum stehen
in der Beschreibung. Erinnerungen: Vorabend 18:00 und eine Stunde vorher.
Die UIDs haengen nur am Datum: eine neu erzeugte Datei aktualisiert beim erneuten
Import die vorhandenen Eintraege, statt sie doppelt anzulegen.
"""
import json, pathlib, datetime

BASIS = pathlib.Path(__file__).resolve().parent.parent
QUELLE = BASIS / 'Termine' / 'Samstagsplan_1b-2b_2026-27.json'
ZIEL = BASIS / 'DAA-Samstagsplan-1b-2b.ics'
FARBE_NAME, FARBE_HEX = 'navy', '#1B3A6B'


def falten(zeile):
    """RFC 5545: Zeilen ueber 75 Oktett umbrechen, ohne UTF-8-Zeichen zu zerschneiden."""
    roh = zeile.encode('utf-8'); teile = []; i = 0; grenze = 73
    while len(roh) - i > grenze:
        schnitt = grenze
        while schnitt > 0 and (roh[i + schnitt] & 0xC0) == 0x80:
            schnitt -= 1
        teile.append(roh[i:i + schnitt].decode('utf-8')); i += schnitt; grenze = 72
    teile.append(roh[i:].decode('utf-8'))
    return '\r\n '.join(teile)


def esc(s):
    return s.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')


def titel(bloecke):
    """z. B. 'DAA · Mathe LA 6 + 8 · Beratung'"""
    reihen = []  # [fach, [la, ...]]
    for _, _, fach, la, *_ in bloecke:
        if reihen and reihen[-1][0] == fach:
            if la: reihen[-1][1].append(la.replace('LA ', ''))
        else:
            reihen.append([fach, [la.replace('LA ', '')] if la else []])
    teile = [f + (' LA ' + ' + '.join(l) if l else '') for f, l in reihen]
    return 'DAA · ' + ' · '.join(teile)


def main():
    plan = json.loads(QUELLE.read_text(encoding='utf-8'))
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    L = ['BEGIN:VCALENDAR', 'VERSION:2.0',
         'PRODID:-//Lerntool//DAA-Technikum Samstagsplan//DE', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH',
         'X-WR-CALNAME:DAA Samstagsplan 1b → 2b', 'NAME:DAA Samstagsplan 1b → 2b',
         'X-WR-TIMEZONE:Europe/Berlin', 'COLOR:' + FARBE_NAME,
         'X-APPLE-CALENDAR-COLOR:' + FARBE_HEX, 'X-OUTLOOK-COLOR:' + FARBE_HEX,
         falten('X-WR-CALDESC:' + esc('Samstagsplan DAA-Technikum Kassel · ' + plan['stand'])),
         'BEGIN:VTIMEZONE', 'TZID:Europe/Berlin',
         'BEGIN:DAYLIGHT', 'TZOFFSETFROM:+0100', 'TZOFFSETTO:+0200', 'TZNAME:CEST',
         'DTSTART:19700329T020000', 'RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU', 'END:DAYLIGHT',
         'BEGIN:STANDARD', 'TZOFFSETFROM:+0200', 'TZOFFSETTO:+0100', 'TZNAME:CET',
         'DTSTART:19701025T030000', 'RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU', 'END:STANDARD',
         'END:VTIMEZONE']

    for t in plan['tage']:
        b = t['bloecke']
        d = datetime.datetime.strptime(t['datum'], '%d.%m.%Y').strftime('%Y%m%d')
        raeume = sorted({x[6] for x in b})
        klasse = b[0][5]
        name = titel(b)
        zeilen = ['%s–%s  %s%s · %s · Raum %s' % (von, bis, fach, ' ' + la if la else '', doz, raum)
                  for von, bis, fach, la, doz, _, raum in b]
        besch = ('\n'.join(zeilen) + '\n\nKlasse %s · DAA-Technikum Kassel\n'
                 'Anwesenheit per WilmA-App ein- und auschecken.\n'
                 'Stand: %s' % (klasse, plan['stand']))
        L += ['BEGIN:VEVENT', 'UID:daa-samstag-%s@lerntool' % d, 'DTSTAMP:' + stamp,
              'DTSTART;TZID=Europe/Berlin:%sT%s00' % (d, b[0][0].replace(':', '')),
              'DTEND;TZID=Europe/Berlin:%sT%s00' % (d, b[-1][1].replace(':', '')),
              falten('SUMMARY:' + esc(name)),
              falten('DESCRIPTION:' + esc(besch)),
              falten('LOCATION:' + esc('DAA-Technikum Kassel · Raum ' + ' / '.join(raeume))),
              'COLOR:' + FARBE_NAME, 'X-APPLE-CALENDAR-COLOR:' + FARBE_HEX,
              'CATEGORIES:Schule', 'STATUS:CONFIRMED', 'TRANSP:OPAQUE', 'SEQUENCE:1',
              'BEGIN:VALARM', 'ACTION:DISPLAY',
              falten('DESCRIPTION:' + esc('Morgen DAA: ' + name)),
              'TRIGGER:-PT14H', 'END:VALARM',
              'BEGIN:VALARM', 'ACTION:DISPLAY',
              falten('DESCRIPTION:' + esc('In einer Stunde: ' + name + ' · Raum ' + ' / '.join(raeume))),
              'TRIGGER:-PT1H', 'END:VALARM',
              'END:VEVENT']
    L.append('END:VCALENDAR')
    ZIEL.write_text('\r\n'.join(L) + '\r\n', encoding='utf-8')
    print('%d Samstage -> %s' % (len(plan['tage']), ZIEL.name))
    for t in plan['tage']:
        b = t['bloecke']
        print('  %s  %s–%s  %-34s Raum %s' % (t['datum'], b[0][0], b[-1][1], titel(b)[6:],
                                            '/'.join(sorted({x[6] for x in b}))))


main()
