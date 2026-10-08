"""Compare committed text after Git's permitted LF/CRLF checkout conversion."""
def canonical(data):
    return data.replace(b'\r\n', b'\n')

def matches(committed, working):
    return canonical(committed) == canonical(working)
