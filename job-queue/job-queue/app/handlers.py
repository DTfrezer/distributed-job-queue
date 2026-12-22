"""Job types. Add a function here and register it in HANDLERS."""
import time


def echo(payload: dict) -> dict:
    return {"echo": payload}


def word_count(payload: dict) -> dict:
    return {"words": len(str(payload.get("text", "")).split())}


def sleep(payload: dict) -> dict:
    seconds = min(float(payload.get("seconds", 1)), 60)
    time.sleep(seconds)
    return {"slept": seconds}


def fail(payload: dict) -> dict:
    """Always fails; used to demonstrate retries."""
    raise RuntimeError(payload.get("message", "Simulated failure"))


HANDLERS = {"echo": echo, "word_count": word_count, "sleep": sleep, "fail": fail}
