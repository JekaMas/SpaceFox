"""Read unique generated model branches with native first-return semantics."""
import re

from tools.monkeyc_source import mask_non_code


def native_model_bindings(source):
    code = mask_non_code(source)
    rows = (match.groups() for match in re.finditer(
        r'id\.equals\("([^"]+)"\)\)\{return Rez\.Drawables\.(BundledModel\d+);\}', source)
        if code.startswith('id.equals', match.start()))
    mapping = {}
    for identity, resource in rows:
        if identity in mapping:
            raise AssertionError('duplicate native model identity: ' + identity)
        mapping[identity] = resource
    return mapping
