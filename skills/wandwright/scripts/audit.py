#!/usr/bin/env python3
"""Review anonymized creative hypotheses. No history access and no personality scores."""
import argparse
import collections
import json
import re
import sys


def token(s):
    if not isinstance(s, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,31}', s):
        raise ValueError('Use anonymous IDs of 1–32 ASCII letters, digits, - or _.')
    return s


def audit(data):
    coverage, claims = data['coverage'], data['claims']
    a, b, r = (coverage[k] for k in ('active', 'archived', 'reviewed'))
    if (any(type(v) is not int or v < 0 for v in (a, b, r)) or r > a + b or
            type(coverage['complete']) is not bool or not isinstance(claims, dict)):
        raise ValueError('Check coverage counts, complete flag and claims object.')
    limited = not coverage['complete'] or r != a + b or r < 3
    out = dict(limited_history=limited, main=[], local=[], hold=[], audit={})
    provenance, domains = {}, {}
    for name, rows in claims.items():
        token(name)
        support, against, leads = {}, set(), collections.Counter()
        seen = {}
        for row in rows:
            decision, family, domain, period, source, sign = row
            for key in (decision, family, domain, period):
                token(key)
            if source not in ('self', 'summary', 'quote', 'title') or sign not in ('+', '-'):
                raise ValueError('Expected self/summary/quote/title and +/-.')
            origin = (family, domain, period, source)
            if provenance.setdefault(decision, origin) != origin or seen.get(decision, sign) != sign:
                raise ValueError(f'Inconsistent decision {decision}. Check its provenance or sign.')
            if decision in seen:
                continue
            seen[decision] = sign
            if source != 'self' or family == 'unknown':
                leads[source + sign] += 1
                continue
            if domains.setdefault(family, domain) != domain:
                raise ValueError(f'Use one primary domain per family ({family}).')
            if sign == '-':
                against.add(family)
            else:
                support.setdefault(family, set()).add(period)
        mixed = set(support) & against
        good = set(support) - against
        families = good | against

        def breadth(ids):
            fields = {domains[p] for p in ids} - {'unknown'}
            times = {t for p in ids for t in support[p]} - {'unknown'}
            return len(ids), len(fields), len(times)

        # Each family is removed in turn, including mixed and negative families.
        def survives(removed):
            rest = good - {removed}
            return min(breadth(rest)) >= 2 and len(rest) > len(against - {removed})

        unstable = sorted(p for p in families if not survives(p))
        count, fields, times = breadth(good)
        flags = [k for k, yes in (
            ('limited_history', limited), ('few_families', count < 3),
            ('single_or_unknown_domain', fields < 2), ('single_or_unknown_period', times < 2),
            ('counterevidence', bool(against)), ('mixed_family', bool(mixed)),
            ('check_negative_summary', bool(leads['summary-'])),
            ('untraced_counterevidence', bool(leads['self-'])),
            ('unstable_after_removal', bool(unstable))) if yes]
        level = 'main' if not flags else 'local' if count > len(against) else 'hold'
        out[level].append(name)
        out['audit'][name] = dict(level=level, support=sorted(good), against=sorted(against),
                                  mixed=sorted(mixed), fields=fields, periods=times,
                                  uncounted=leads, tested=len(families), unstable_after=unstable,
                                  flags=flags)
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=argparse.FileType('r', encoding='utf-8'), help='JSON file or -')
    try:
        print(json.dumps(audit(json.load(parser.parse_args().input)), ensure_ascii=False, indent=2))
    except (KeyError, TypeError, ValueError) as e:
        parser.error(str(e))
