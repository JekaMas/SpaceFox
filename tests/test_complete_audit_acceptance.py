"""Independent controls for current audit evidence mapping, without SDK replay."""
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/'openspec/changes/audit-all-code-state-memory/evidence/final-native-peer/reconcile-native-edges.py'
spec=importlib.util.spec_from_file_location('current_native_edge_mapping',PATH)
edge_mapping=importlib.util.module_from_spec(spec)
spec.loader.exec_module(edge_mapping)


class NativeEdgeBinding(unittest.TestCase):
    def bind(self,old,current,symbol):
        old_scopes=edge_mapping.scopes(old)
        owned=[entry for entry in old_scopes if entry['symbol']==symbol]
        line=old.splitlines().index(' return false;')+1
        row={'source':'return false;','line':line}
        return edge_mapping.bind_edge(row,owned,current.splitlines(),edge_mapping.scopes(current))

    def test_identical_statement_in_other_function_cannot_bind_changed_owner(self):
        old='function A(){\n return false;\n}\nfunction B(){\n return false;\n}\n'
        current='function A(){\n return true;\n}\nfunction B(){\n return false;\n}\n'
        line,owners,status=self.bind(old,current,'A')
        self.assertIsNone(line)
        self.assertEqual([owner['symbol'] for owner in owners],['A'])
        self.assertEqual(status,'CURRENT_SYMBOL_REPLACEMENT_REVIEWED')

    def test_identical_statement_cannot_restore_removed_owner(self):
        old='function A(){\n return false;\n}\n'
        current='function B(){\n return false;\n}\n'
        line,owners,status=self.bind(old,current,'A')
        self.assertIsNone(line)
        self.assertEqual(owners,[])
        self.assertEqual(status,'HISTORICAL_REMOVAL_REVIEWED')

    def test_identical_statement_in_corresponding_owner_is_bound(self):
        old='function A(){\n return false;\n}\n'
        current='\nfunction A(){\n return false;\n}\n'
        line,owners,status=self.bind(old,current,'A')
        self.assertEqual(line,3)
        self.assertEqual([owner['symbol'] for owner in owners],['A'])
        self.assertEqual(status,'EXACT_CURRENT_SOURCE_REVIEWED')

    def test_file_scope_import_and_comment_keep_source_only_disposition(self):
        source='import Toybox.Time.Gregorian;\n// new pointer source note\n'
        for number,line in enumerate(source.splitlines(),1):
            with self.subTest(line=number):
                current,owners,status=edge_mapping.bind_edge(
                    {'line':number,'source':line},[],source.splitlines(),[])
                self.assertEqual(current,number)
                self.assertEqual(owners,[])
                self.assertEqual(status,'FILE_SCOPE_SOURCE_ONLY_REVIEWED')

    def test_comment_allocation_word_is_removed_before_token_classification(self):
        source='// Commit the new pointer after saving the candidate.\n'
        code=edge_mapping.mask_non_code(source)
        self.assertIn('new ',source)
        self.assertEqual(code.strip(),'')


class FinalLedgerAcceptance(unittest.TestCase):
    def row(self,name):
        return {'path':name,'status':'REVIEW_COMPLETE_CURRENT_SOURCE_DOMAIN_MAPPED',
                'acceptance_disposition':'CURRENT_SOURCE_REVIEWED_WITH_EXPLICIT_EXECUTION_DOMAIN',
                'closure_evidence':'["retained-receipt.json"]'}

    def test_missing_current_path_refuses(self):
        from tools.complete_audit_acceptance import validate_inventory
        with self.assertRaisesRegex(ValueError,'missing from ledger'):
            validate_inventory([self.row('first.py')],{'first.py','second.py'})

    def test_body_read_cannot_close_an_unresolved_composite_status(self):
        from tools.complete_audit_acceptance import validate_inventory
        row=self.row('first.py')
        row['status']='BODY_REVIEWED_PROOF_RECONCILIATION_OPEN'
        with self.assertRaisesRegex(ValueError,'unresolved composite'):
            validate_inventory([row],{'first.py'})

    def test_duplicate_path_and_missing_evidence_refuse(self):
        from tools.complete_audit_acceptance import validate_inventory
        with self.assertRaisesRegex(ValueError,'duplicate ledger'):
            validate_inventory([self.row('first.py'),self.row('first.py')],{'first.py'})
        row=self.row('first.py')
        row['closure_evidence']=''
        with self.assertRaisesRegex(ValueError,'missing per-path evidence'):
            validate_inventory([row],{'first.py'})
        validate_inventory([self.row('first.py')],{'first.py'})

    def test_nonexistent_mapped_method_refuses_without_execution(self):
        import tempfile
        from tools.complete_audit_acceptance import validate_case_source
        with tempfile.TemporaryDirectory(prefix='spacefox-audit-case-') as temporary:
            root=Path(temporary)
            (root/'fixture.py').write_text('class Fixture:\n    def present(self):\n        return True\n')
            case={'id':'fixture','state':'implemented','source_path':'fixture.py',
                  'test_id':'unittest::fixture.Fixture.missing'}
            with self.assertRaisesRegex(ValueError,'case function missing'):
                validate_case_source(root,case)
            case['test_id']='unittest::fixture.Fixture.present'
            validate_case_source(root,case)
