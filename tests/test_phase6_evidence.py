from unittest import TestCase
from unittest.mock import patch
from urllib.error import URLError

from tester import suite
from tester.evidence import summarize


class EvidenceTests(TestCase):
    def test_completed_ai_and_fallback_can_coexist(self):
        evidence = summarize({
            'findings': [
                {'finding_id': 'F-1', 'check_id': 'CHK-NONTEXT', 'location': {'page': 1},
                 'suggestion_source': 'llm', 'suggested_text': 'private document text'},
                {'finding_id': 'F-2', 'check_id': 'CHK-COLOR', 'location': {'page': 2}, 'suggestion_source': 'rule'},
            ],
            'limitations': [
                'CHK-NONTEXT used model inspection on pages 1 and 3; verify suggestions.',
                'Page 2: CHK-COLOR model review failed (HTTP 429); rule-based fallback used.',
                'Document content was sent to an external model provider.',
            ],
            'report_pdf': {'media_type': 'application/pdf', 'content_base64': 'private PDF bytes'},
        })
        review = evidence['review']
        self.assertTrue(review['ai_use_reported'] and review['fallback_reported'] and review['rule_output_reported'])
        self.assertEqual(review['ai_pages'], [1, 3])
        self.assertEqual(review['fallback_pages'], [2])
        self.assertEqual(review['fallback_checks'], ['CHK-COLOR'])
        self.assertEqual(review['fallback_reasons'], ['quota or rate limit'])
        self.assertNotIn('private', repr(evidence))

    def test_provenance_distinguishes_disclosure_rule_output_and_local_only(self):
        review = summarize({'findings': [], 'limitations': ['Sent content to an external model provider.']})['review']
        self.assertTrue(review['external_call_disclosed'])
        self.assertFalse(review['ai_use_reported'] or review['fallback_reported'] or review['local_only_reported'])
        review = summarize({'findings': [], 'limitations': ['Model review is not configured; local screening ran instead.']})['review']
        self.assertTrue(review['local_only_reported'])
        self.assertFalse(review['fallback_reported'])
        review = summarize({'findings': [], 'limitations': ['Rule-based fallback is available when models fail.']})['review']
        self.assertFalse(review['fallback_reported'])

    def test_timeout_keeps_expectation_but_has_no_actual(self):
        with patch.object(suite, 'request', side_effect=URLError('timeout')):
            case = suite.run_case('T-01', 'oversized.pdf', 'https://example.test', 'session')
        self.assertEqual(case['expected']['http_status'], 413)
        self.assertIsNone(case['actual'])
        self.assertEqual(case['source'], 'communication')

    def test_partial_coverage_retains_missing_case_ids(self):
        results = [{'test_id': case, 'outcome': 'fail'} for case in ('T-02', 'T-03', 'T-04', 'T-05', 'T-10')]
        results.append({'test_id': 'T-56', 'outcome': 'error', 'source': 'communication'})
        coverage = suite.coverage(results)['system']
        self.assertIn('AC-01', coverage['exercised'])
        self.assertEqual(coverage['not_exercised']['AC-02'], ['T-56'])
        self.assertEqual(coverage['total'], 10)
