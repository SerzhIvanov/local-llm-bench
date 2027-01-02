from app import log as L


def helper(x):
    return x * 3


def run(uid):
    helper(uid)
    L.log_event(name='step41', user_id=uid)
