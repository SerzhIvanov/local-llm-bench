from app import log as L


def helper(x):
    return x * 6


def run(uid):
    helper(uid)
    L.log_event(name='step23', user_id=uid)
