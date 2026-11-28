"""BM25 over source blocks, with neighbouring evidence and original page IDs."""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter

STOP = {'a', 'an', 'the', 'is', 'are', 'was', 'were', 'be', 'to', 'of', 'in', 'on', 'and',
        'or', 'for', 'with', 'this', 'that', 'what', 'how', 'does', 'do', 'explain', 'please'}


def tokens(text):
    text = unicodedata.normalize('NFKC', text).casefold()
    terms = [term for term in re.findall(r'[a-z0-9_]+|[\u0370-\u03ff]+|[\u3400-\u9fff]', text) if term not in STOP]
    for phrase in re.findall(r'[\u3400-\u9fff]+', text):
        terms.extend(phrase[i:i + 2] for i in range(len(phrase) - 1))
    return terms


def retrieve_blocks(materials, question, source_view, limit=5):
    query = set(tokens(question))
    candidates = []
    for material in materials:
        for page in material['pages']:
            blocks = page.get('blocks')
            if blocks:
                heading = page['title']
                for index, block in enumerate(blocks):
                    if block['kind'] in {'title', 'section_header'}:
                        heading = block['text']
                    if block.get('needs_review') or block.get('inline') or not block['text'].strip() or block['kind'] in {'picture', 'page_header', 'page_footer'}:
                        continue
                    # Heading informs ranking; an actual body/heading term must match.
                    terms = tokens(heading + ' ' + block['text'])
                    candidates.append(dict(material=material, page=page, index=index, terms=Counter(terms)))
            elif not page.get('quality', {}).get('unresolved_symbols'):
                candidates.append(dict(material=material, page=page, index=None,
                                       terms=Counter(tokens(page['title'] + ' ' + page['text']))))
    if not candidates or not query:
        return []
    count = len(candidates)
    frequencies = Counter(term for item in candidates for term in item['terms'])
    lengths = [sum(item['terms'].values()) for item in candidates]
    average = max(1, sum(lengths) / count)
    ranked = []
    for item, length in zip(candidates, lengths):
        score = 0.
        for term in query:
            frequency = item['terms'][term]
            if frequency:
                idf = math.log(1 + (count - frequencies[term] + .5) / (frequencies[term] + .5))
                score += idf * frequency * 2.5 / (frequency + 1.5 * (.25 + .75 * length / average))
        if score:
            ranked.append((score, item))
    ranked.sort(key=lambda row: row[0], reverse=True)
    results, used = [], set()
    for score, item in ranked:
        page = item['page']
        if page['id'] in used:
            continue
        used.add(page['id'])
        source = source_view(page, item['material'])
        if item['index'] is not None:
            index, blocks = item['index'], page['blocks']
            indices = set(range(max(0, index - 1), min(len(blocks), index + 3)))
            # Include the governing heading rather than only a matching formula.
            for before in range(index, -1, -1):
                if blocks[before]['kind'] in {'title', 'section_header'}:
                    indices.add(before)
                    break
            # Include nearby semantic blocks; inline formula evidence belongs to its
            # parent paragraph rather than consuming the whole neighbourhood window.
            semantic = [i for i in range(len(blocks)) if not blocks[i].get('inline') and blocks[i]['kind'] not in {'page_header', 'page_footer'}]
            position = semantic.index(index)
            indices.update(semantic[max(0, position - 1):position + 3])
            selected = [blocks[i] for i in sorted(indices) if not blocks[i].get('needs_review')]
            source.update(blocks=selected, text='\n\n'.join(
                '\\[' + b['text'] + '\\]' if b['kind'] == 'formula' else b['text'] for b in selected if not b.get('inline')),
                retrieval=dict(method='bm25', matched_block_id=blocks[index]['id']))
            source['quality'] = dict(source['quality'], unresolved_symbols=0)
        results.append(source)
        if len(results) >= limit:
            break
    return results
