from app import log as L


def helper(x):
    return x * 2


def run(uid):
    helper(uid)
    L.log_event(name='step11', user_id=uid)
