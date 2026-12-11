"""Bounded evidence from a target response for the saved Tester report."""
import re


def identifier(value):
    if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:/+-]{0,119}', value):
        return value
    return None


def response_headers(headers):
    headers = {key.lower(): value for key, value in headers.items()}
    return {key: value for key in ('content-type', 'x-request-id', 'x-build-revision', 'x-service-revision')
            if (value := identifier(headers.get(key, '').split(';', 1)[0].strip()))}


def _items(value):
    return (item for item in value if isinstance(item, dict)) if isinstance(value, list) else ()


def _select(item, fields):
    return {key: safe for key in fields if (safe := identifier(item.get(key))) is not None}


def _findings(value):
    items = []
    for finding in _items(value):
        item = _select(finding, ('finding_id', 'check_id', 'wcag_criterion', 'classification',
                                 'evaluation_result', 'status', 'suggestion_source'))
        location = finding.get('location')
        if isinstance(location, dict) and 'page' in location:
            page = location['page']
            if page is None or type(page) is int and page > 0:
                item['page'] = page
        items.append(item)
    return items


def _review_evidence(findings, repairs, limitations):
    checks = {finding['check_id'] for finding in findings
              if finding.get('suggestion_source') == 'llm' and 'check_id' in finding}
    by_id = {f['finding_id']: f['check_id'] for f in findings if 'finding_id' in f and 'check_id' in f}
    checks.update(by_id[r['finding_id']] for r in repairs
                  if r.get('method') == 'llm' and r.get('finding_id') in by_id)
    ai = any(f.get('suggestion_source') == 'llm' for f in findings) or any(r.get('method') == 'llm' for r in repairs)
    rules = any(f.get('suggestion_source') == 'rule' for f in findings) or any(
        r.get('method', 'rule') == 'rule' for r in repairs)
    fallback, local, disclosed = False, False, False
    model_pages, fallback_pages, fallback_checks, reasons = set(), set(), set(), set()
    for note in limitations if isinstance(limitations, list) else ():
        if not isinstance(note, str):
            continue
        note = note.lower()
        note_checks = set(re.findall(r'\bCHK-[A-Z]+\b', note.upper()))
        pages = re.search(r'\bpages?\s+(\d+(?:\s*(?:,\s*(?:and\s+)?|\band\s+)\d+)*)', note)
        numbers = {int(n) for n in re.findall(r'\d{1,9}', pages[1])} if pages else set()
        model = re.search(r'\b(?:llm|model|provider|ai|gemini|litellm|claude)\b', note)
        disclosed |= bool(model and 'external' in note and 'sent' in note)
        fallback_note = bool(model and re.search(r'\b(?:fallback|fell back|falling back)\b', note))
        fallback_note |= bool(model and 'ran instead' in note and
                              re.search(r'unavailable|failed|invalid|exceeded|timed out', note))
        if model and 'outside that budget' in note and 'rule-based screening applies' in note:
            rules = True
            fallback_note = True
            reasons.add('page budget')
        if fallback_note and not re.search(r'no fallback|fallback (?:is |was )?(?:available|not used)', note):
            fallback = True
            fallback_checks.update(note_checks)
            fallback_pages.update(numbers)
            for reason, pattern in (('quota or rate limit', r'\bquota\b|rate.limit|\b429\b'),
                                    ('timeout or time budget', r'time.?out|timed out|time budget|deadline'),
                                    ('provider unavailable', r'unavailable|connection'),
                                    ('invalid model response', r'\binvalid\b')):
                if re.search(pattern, note):
                    reasons.add(reason)
        elif (model and re.search(r'not configured|disabled|no llm', note)) or re.search(r'rule.only|local.only', note):
            local = True
        if re.search(r'\bused model inspection\b|\bmodel (?:inspection|review) (?:completed|succeeded)\b', note):
            ai = True
            checks.update(note_checks)
            model_pages.update(numbers)
    return {
        'ai_use_reported': ai,
        'rule_output_reported': rules,
        'local_only_reported': local and not (ai or fallback),
        'fallback_reported': fallback,
        'external_call_disclosed': disclosed,
        'ai_checks': sorted(checks),
        'ai_pages': sorted(model_pages),
        'fallback_checks': sorted(fallback_checks),
        'fallback_pages': sorted(fallback_pages),
        'fallback_reasons': sorted(reasons),
    }


def summarize(result):
    if not isinstance(result, dict):
        return {'response_shape': 'non-object JSON'}
    evidence = _select(result, ('status', 'error_code', 'source', 'spec_version', 'evaluation_id', 'outcome'))
    if isinstance(result.get('checks'), list):
        evidence['catalog'] = [_select(check, ('check_id', 'wcag_criterion', 'wcag_level', 'classification'))
                               for check in _items(result['checks'])]
    if 'findings' in result or 'checks_performed' in result:
        evidence['checks_performed'] = [check for item in result['checks_performed'] if (check := identifier(item))] \
            if isinstance(result.get('checks_performed'), list) else []
        evidence['findings'] = _findings(result.get('findings'))
        evidence['new_issues_after_repair'] = _findings(result.get('new_issues_after_repair'))
        evidence['repairs'] = [_select(repair, ('finding_id', 'validation_result', 'method'))
                               for repair in _items(result.get('repairs'))]
        evidence['review'] = _review_evidence(evidence['findings'] + evidence['new_issues_after_repair'],
                                              evidence['repairs'], result.get('limitations'))
        summary = result.get('summary')
        if isinstance(summary, dict):
            evidence['summary'] = {key: summary[key] for key in ('total_issues', 'fixed_count', 'human_review_count')
                                   if type(summary.get(key)) is int}
        for key in ('output_pdf', 'report_pdf'):
            output = result.get(key)
            if isinstance(output, dict):
                evidence[key] = {'present': True, **_select(output, ('media_type', 'sha256'))}
                if type(output.get('modified')) is bool:
                    evidence[key]['modified'] = output['modified']
    return evidence
