from app import log as L


def helper(x):
    return x * 5


def run(uid):
    helper(uid)
    L.log_event(name='step17', user_id=uid)
