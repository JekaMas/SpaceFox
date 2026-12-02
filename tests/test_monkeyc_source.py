"""Independent lexical controls for source admission and complete test inventories."""
import unittest

from tools.monkeyc_source import mask_non_code, test_function_names


class MonkeyCSourceTest(unittest.TestCase):
    maxDiff = None

    def test_mask_preserves_code_after_urls_and_escaped_literals(self):
        source = r'''var url = "https://example.invalid"; var rejected = HTTP_RESPONSE_CONTENT_TYPE_OCTET_STREAM;
var quote = "say \"hi\" // literal"; var slash = '\\'; /* HTTP_RESPONSE_CONTENT_TYPE_OCTET_STREAM
ignored block */ var live = ACTIVE; // HTTP_RESPONSE_CONTENT_TYPE_OCTET_STREAM
var text = "HTTP_RESPONSE_CONTENT_TYPE_OCTET_STREAM";
'''
        masked = mask_non_code(source)
        self.assertEqual(len(masked), len(source))
        self.assertEqual([index for index, value in enumerate(masked) if value == '\n'],
                         [index for index, value in enumerate(source) if value == '\n'])
        self.assertIn('var rejected = HTTP_RESPONSE_CONTENT_TYPE_OCTET_STREAM;', masked)
        self.assertEqual(masked.count('HTTP_RESPONSE_CONTENT_TYPE_OCTET_STREAM'), 1)
        self.assertIn('var live = ACTIVE;', masked)
        self.assertNotIn('https', masked)
        self.assertNotIn('ignored block', masked)
        self.assertNotIn('literal', masked)

    def test_test_attributes_survive_comments_newlines_and_separate_qualifiers(self):
        source = '''
(:test) class Fixture { function helper() {} }
(:test)
// qualifier separation
(:typecheck(false))
function first() { return true; }
(:typecheck(false),
 :test)
public function second() { return true; }
var text = "(:test) function fake() {}";
/* (:test) function ignored() {} */
(:test, :typecheck(disableBackgroundCheck)) function third() { return true; }
'''
        self.assertEqual(test_function_names(source), ['first', 'second', 'third'])

    def test_unterminated_lexical_inputs_refuse(self):
        for source in ('var text = "open', "var character = 'open", '/* open'):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, 'unterminated'):
                mask_non_code(source)
        with self.assertRaisesRegex(ValueError, 'unterminated'):
            test_function_names('(:test')
