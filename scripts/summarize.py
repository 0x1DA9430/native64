"""Rebuild article-independent tables and a complete, offline Markdown index."""
from collections import defaultdict
import csv

from verify import ROOT, verified_rows, require


def counts(group):
    def passed(field):
        return sum(bool((row['validation'] or {}).get(field)) for row in group)
    return [len(group), sum(row['received'] for row in group), passed('decode_success'),
            passed('decoder_success'), passed('full_format'),
            sum(row['semantic_success'] for row in group)]


def cells(values):
    return '| ' + ' | '.join(map(str, values)) + ' |'


def main():
    groups = defaultdict(list)
    studies = defaultdict(list)
    rows = []
    for study, a in verified_rows():
        groups[study, a['format'], a['size'], a['task']].append(a)
        studies[study].append(a)
        rows.append(a)
    require(counts(rows) == [129, 123, 84, 68, 64, 59], 'totals')
    out = ROOT / 'results'
    out.mkdir(exist_ok=True)
    columns = ['Attempts', 'Text', 'Decoded', 'Opened', 'Valid', 'Aligned']
    lines = ['# Results by series', '',
             'Each column counts attempts that reached that step. Aligned requires a valid file.',
             'The denominators include six requests without a reply. Every tool audit is UNVERIFIED.', '',
             cells(['Series'] + columns), '|---|' + '---:|' * len(columns)]
    for name, group in studies.items():
        lines.append(cells([f'[{name}](../experiments/{name}/manifest.json)'] + counts(group)))
    lines.append(cells(['**All**'] + counts(rows)))
    lines += ['', '## Every attempt', '',
              'Each row shows the three trials in order. Select a picture or a failure label for the saved text.',
              'The four readable files that failed validation retain their original previews.',
              '“No reply” links to the manifest. See the [grouped counts](groups.csv) for a machine-readable table.',
              'The free-choice prompt in the second 192-pixel trial has a [documented variant](../docs/protocol.md).', '']
    with (out/'groups.csv').open('w', newline='') as fp:
        writer = csv.writer(fp, lineterminator='\n')
        writer.writerow(['study','format','side_px','task'] + [x.lower() for x in columns]
                        + ['format_pass_at_3', 'semantic_pass_at_3'])
        previous = None
        for (study, fmt, side, task), group in groups.items():
            group.sort(key=lambda a: a['attempt'])
            require([r['attempt'] for r in group] == [1,2,3], study)
            totals = counts(group)
            writer.writerow([study, fmt, side, task] + totals + [int(n > 0) for n in totals[-2:]])
            if previous != study:
                lines += ['', f'### {study}', '', '| Prompt | Trial 1 | Trial 2 | Trial 3 |', '|---|---|---|---|']
                previous = study
            root = '../experiments/' + study
            entry = [f'[{fmt} {side} × {side} · {task}]({root}/{group[0]["prompt_file"]})']
            for a in group:
                v = a['validation']
                if not v:
                    entry.append(f'[No reply]({root}/manifest.json)')
                    continue
                key = a['id']
                raw = f'{root}/raw/{key}.txt'
                if not v['decoder_success']:
                    reason = 'Image unreadable' if v['decode_success'] else 'Base64 failed'
                    entry.append(f'[{reason}]({raw})')
                    continue
                label = 'Aligned' if a['semantic_success'] else (
                    'Valid, incomplete scene' if v['full_format'] else 'Invalid file')
                entry.append(f'<a href="{raw}"><img width="144" src="{root}/previews/{key}.png" '
                             f'alt="{study} {key}"></a><br>{label}')
            lines.append(cells(entry))
    (out/'README.md').write_text('\n'.join(lines)+'\n')


if __name__ == '__main__':
    main()
