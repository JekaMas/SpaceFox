"""Lexical source boundaries shared by portable Monkey C admission checks."""
import re


_NON_CODE = re.compile(
    r'(?P<literal>"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')'
    r'|(?P<line>//[^\r\n]*)'
    r'|(?P<block>/\*[\s\S]*?\*/)'
    r'|(?P<unterminated>/\*|["\'])'
)


def mask_non_code(source):
    """Mask comments and quoted literals while preserving character/line positions."""
    def replacement(match):
        if match.lastgroup == 'unterminated':
            raise ValueError('unterminated Monkey C comment or quoted literal')
        return ''.join(character if character in '\r\n' else ' ' for character in match.group())

    return _NON_CODE.sub(replacement, source)


def test_function_names(source):
    """Read test attributes across comments, newlines and nested attribute arguments."""
    tokens = re.findall(r'\w+|[^\s]', mask_non_code(source))
    names = []
    pending_test = False
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == '(' and index + 1 < len(tokens) and tokens[index + 1] == ':':
            depth = 1
            cursor = index + 1
            attribute_test = False
            while cursor < len(tokens) and depth:
                current = tokens[cursor]
                if current == '(':
                    depth += 1
                elif current == ')':
                    depth -= 1
                elif depth == 1 and current == ':' and cursor + 1 < len(tokens):
                    attribute_test = attribute_test or tokens[cursor + 1] == 'test'
                cursor += 1
            if depth:
                raise ValueError('unterminated Monkey C attribute')
            pending_test = pending_test or attribute_test
            index = cursor
            continue
        if pending_test and token in ('public', 'private', 'protected', 'static'):
            index += 1
            continue
        if pending_test and token == 'function':
            if index + 1 >= len(tokens) or not tokens[index + 1].isidentifier():
                raise ValueError('missing Monkey C test function name')
            names.append(tokens[index + 1])
        pending_test = False
        index += 1
    return names
