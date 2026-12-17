"""Test-case registry. Every test case carries the columns of the test-case table
(ID, module, use case, requirement, title, preconditions, steps, test data, expected result)."""
REGISTRY = []


def tc(id, module, uc, fr, title, pre, steps, data, expected, csrf=False):
    def deco(fn):
        REGISTRY.append(dict(id=id, module=module, uc=uc, fr=fr, title=title, pre=pre, steps=steps,
                             data=data, expected=expected, csrf=csrf, fn=fn))
        return fn
    return deco
