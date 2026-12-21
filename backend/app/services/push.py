"""Web push to installed apps and browsers. Any Notification or direct Message that is saved also becomes a push,
sent after the database commit so a rolled-back change never notifies anyone."""
import json
import logging
import threading
from sqlalchemy import delete, event, select
from sqlalchemy.orm import Session, object_session
from app.core.config import settings
from app.models import Message, Notification, Profile, PushSubscription

log = logging.getLogger("crosslore.push")
ASYNC = True  # tests switch this off so deliveries happen inline

KIND_URLS = {"message": "/messages", "connection": "/network", "connection_request": "/network", "referral": "/invite", "ask": "/ask", "mentor": "/engage",
             "alert": "/engage", "room": "/engage", "safety": "/guidelines", "review": "/notifications"}


def enabled() -> bool:
    return bool(settings.vapid_public_key and settings.vapid_private_key)


def _send(sub: dict, payload: str) -> int:
    """Sends one push. Returns the HTTP status (201 on success). Split out so tests can replace it."""
    from pywebpush import WebPushException, webpush
    try:
        r = webpush(subscription_info=sub, data=payload, vapid_private_key=settings.vapid_private_key, vapid_claims={"sub": settings.vapid_subject}, ttl=3600)
        return getattr(r, "status_code", 201)
    except WebPushException as e:
        return getattr(e.response, "status_code", 0) or 0


def deliver(items: list[tuple[int, str, str, str]]) -> None:
    from app.db import SessionLocal
    db = SessionLocal()
    try:
        for user_id, title, body, url in items:
            subs = db.scalars(select(PushSubscription).where(PushSubscription.user_id == user_id)).all()
            payload = json.dumps({"title": title, "body": body, "url": url})
            for s in subs:
                try:
                    status = _send({"endpoint": s.endpoint, "keys": {"p256dh": s.p256dh, "auth": s.auth}}, payload)
                except Exception:
                    log.exception("push failed")
                    continue
                if status in (404, 410):  # the device unsubscribed: forget it
                    db.execute(delete(PushSubscription).where(PushSubscription.id == s.id))
        db.commit()
    finally:
        db.close()


def send_to_user(user_id: int, title: str, body: str, url: str = "/notifications") -> None:
    if enabled():
        deliver([(user_id, title, body, url)])


def _queue(target, user_id: int, title: str, body: str, url: str) -> None:
    sess = object_session(target)
    if sess is not None and enabled():
        sess.info.setdefault("pending_push", []).append((user_id, title, body, url))


def _on_notification(mapper, connection, n: Notification) -> None:
    if n.kind == "message":  # direct messages are pushed from the Message hook, with the sender's name and a preview
        return
    _queue(n, n.user_id, "Crosslore", n.message, KIND_URLS.get(n.kind, "/notifications"))


def _on_message(mapper, connection, m: Message) -> None:
    sess = object_session(m)
    if sess is None or not enabled():
        return
    name = connection.execute(select(Profile.display_name).where(Profile.user_id == m.sender_id)).scalar() or "Someone"
    _queue(m, m.receiver_id, f"{name} sent you a message", (m.body or "")[:100], "/messages")


def _after_commit(session: Session) -> None:
    items = session.info.pop("pending_push", None)
    if not items:
        return
    if ASYNC:
        threading.Thread(target=deliver, args=(items,), daemon=True).start()
    else:
        deliver(items)


def _after_rollback(session: Session) -> None:
    session.info.pop("pending_push", None)


def register_hooks() -> None:
    event.listen(Notification, "after_insert", _on_notification)
    event.listen(Message, "after_insert", _on_message)
    event.listen(Session, "after_commit", _after_commit)
    event.listen(Session, "after_soft_rollback", lambda s, _t: _after_rollback(s))
