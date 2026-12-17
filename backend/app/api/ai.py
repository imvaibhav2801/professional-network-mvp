import json
import re
import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.config import settings
from app.db import get_db
from app.models import Profile, User

router = APIRouter(prefix="/ai", tags=["Crosslore AI"])

class DiscoverRequest(BaseModel):
    goal: str = Field(min_length=5, max_length=500)
    limit: int = Field(default=8, ge=1, le=20)

class IntroRequest(BaseModel):
    recipient_profile_id: int
    purpose: str = Field(min_length=5, max_length=500)
    tone: str = Field(default="warm and professional", max_length=80)

def unpack(profile: Profile) -> dict:
    return {
        "id": profile.id, "user_id": profile.user_id, "display_name": profile.display_name,
        "headline": profile.headline, "industry": profile.industry, "role": profile.role,
        "location": profile.location, "skills": json.loads(profile.skills or "[]"),
        "interests": json.loads(profile.interests or "[]"),
        "goals": json.loads(profile.collaboration_goals or "[]"), "about": profile.about,
    }

async def gemini_json(prompt: str):
    if not settings.gemini_api_key:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={settings.gemini_api_key}"
    payload = {"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"temperature":0.3,"responseMimeType":"application/json"}}
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            raw = response.json()["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(raw)
    except Exception:
        return None

@router.post("/discover")
async def ai_discover(payload: DiscoverRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    mine = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not mine:
        raise HTTPException(400, "Complete your profile first.")
    blocked = set()
    from app.models import Block
    blocked.update(db.scalars(select(Block.blocked_id).where(Block.blocker_id == user.id)).all())
    blocked.update(db.scalars(select(Block.blocker_id).where(Block.blocked_id == user.id)).all())
    candidates = [unpack(p) for p in db.scalars(select(Profile).where(Profile.user_id != user.id)).all() if p.user_id not in blocked]
    if not candidates:
        return {"mode":"profile-matching","results":[],"message":"Invite more professionals to build your Crosslore network."}

    prompt = (
        "You are Crosslore's professional networking matchmaker. Match people for genuine knowledge exchange, "
        "mentorship or collaboration, not job recruitment. Use only evidence in the supplied profiles. "
        "Return JSON exactly as {\"matches\":[{\"profile_id\": integer, \"score\": integer 0-100, \"reason\": string}]}. "
        "Only include relevant people, maximum " + str(payload.limit) + ". User profile: " +
        json.dumps(unpack(mine), ensure_ascii=False) + ". User goal: " + payload.goal +
        ". Candidate profiles: " + json.dumps(candidates, ensure_ascii=False)
    )
    ai_result = await gemini_json(prompt)
    by_id = {p["id"]: p for p in candidates}
    if isinstance(ai_result, dict) and isinstance(ai_result.get("matches"), list):
        results = []
        for match in ai_result["matches"]:
            person = by_id.get(match.get("profile_id"))
            if person:
                results.append({**person, "match_score":max(0,min(100,int(match.get("score",50)))),"match_reason":str(match.get("reason","Relevant to your stated goal."))[:400]})
        results.sort(key=lambda x:x["match_score"], reverse=True)
        return {"mode":"gemini-ai" if settings.gemini_api_key else "profile-matching","results":results[:payload.limit]}

    # Useful no-key fallback: transparent lexical relevance, not represented as an LLM.
    terms = set(re.findall(r"[a-z0-9+#.-]{2,}", payload.goal.lower()))
    results = []
    for person in candidates:
        fields = [person["industry"],person["role"],person["headline"],person["about"],*person["skills"],*person["interests"],*person["goals"]]
        haystack = " ".join(fields).lower()
        hits = sorted(t for t in terms if t in haystack)
        score = min(95, round(100*len(hits)/max(5,len(terms))))
        if score:
            results.append({**person,"match_score":score,"match_reason":"Relevant profile terms: "+", ".join(hits[:5])})
    results.sort(key=lambda x:x["match_score"], reverse=True)
    return {"mode":"keyword-fallback","results":results[:payload.limit],"message":"Add GEMINI_API_KEY to Render to enable generative AI matching."}

@router.post("/introduction")
async def draft_introduction(payload: IntroRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    mine = db.scalar(select(Profile).where(Profile.user_id == user.id))
    other = db.get(Profile, payload.recipient_profile_id)
    if not mine or not other:
        raise HTTPException(404, "Your profile or the selected professional was not found.")
    prompt = ("Write a concise, genuine first connection message (60-90 words) for Crosslore. "
              "Do not claim a relationship or experience not present in these profiles. "
              "Mention a specific credible overlap or complementary perspective and end with a low-pressure question. "
              "Tone: "+payload.tone+". Purpose: "+payload.purpose+". Sender: "+json.dumps(unpack(mine))+
              ". Recipient: "+json.dumps(unpack(other))+". Return JSON {\"message\": string}.")
    result = await gemini_json(prompt)
    if isinstance(result, dict) and isinstance(result.get("message"), str):
        return {"mode":"gemini-ai","message":result["message"]}
    overlap = sorted(set(x.lower() for x in json.loads(mine.interests or "[]")) & set(x.lower() for x in json.loads(other.interests or "[]")))
    shared = ", ".join(overlap[:2]) if overlap else "our different professional perspectives"
    return {"mode":"template-fallback","message":f"Hi {other.display_name}, I came across your profile and was interested in your work in {other.industry or other.role}. I'm exploring {payload.purpose}. I thought {shared} could make for an interesting exchange of ideas. Would you be open to connecting?"}


class ProfileReviewRequest(BaseModel):
    pass

@router.post("/profile-review")
async def review_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile:
        raise HTTPException(400, "Complete your profile first.")
    person = unpack(profile)
    prompt = (
        "You are a thoughtful professional profile coach for Crosslore, a platform for cross-industry "
        "knowledge exchange and collaboration. Review this profile. Never invent credentials, employers, "
        "achievements, years of experience, or skills. Return valid JSON with keys: "
        "summary (string), strengths (array of 2-4 strings), improvements (array of 2-4 strings), "
        "suggested_headline (string <=160 chars), suggested_about (string <=2000 chars), "
        "suggested_skills (array of strings, only skills supported or clearly implied by profile; "
        "do not add speculative skills). Make suggestions specific, credible and authentic. "
        "If information is missing, use placeholders or explain what the person should add rather "
        "than fabricate it. Profile: " + json.dumps(person, ensure_ascii=False)
    )
    result = await gemini_json(prompt)
    if isinstance(result, dict):
        result["mode"] = "gemini-ai"
        result["profile_id"] = profile.id
        return result

    strengths = []
    improvements = []
    if profile.headline.strip(): strengths.append("You have a professional headline that gives visitors a quick introduction.")
    else: improvements.append("Add a concise headline describing your current focus and the perspective you bring.")
    if profile.about.strip(): strengths.append("Your About section gives people context beyond your job title.")
    else: improvements.append("Write a short About section covering your background, interests and what you hope to exchange with others.")
    skills = json.loads(profile.skills or "[]")
    interests = json.loads(profile.interests or "[]")
    goals = json.loads(profile.collaboration_goals or "[]")
    if skills: strengths.append("Your listed skills help others understand what you can contribute.")
    else: improvements.append("Add a few concrete skills or areas of expertise.")
    if interests and goals: strengths.append("Your interests and collaboration goals help make relevant introductions.")
    elif not interests: improvements.append("Add interests or topics you would like to explore.")
    elif not goals: improvements.append("Select the kinds of connections or collaborations you are looking for.")
    suggested_headline = profile.headline.strip() or f"{profile.role or 'Professional'} exploring {profile.industry or 'new ideas'}"
    suggested_about = profile.about.strip() or (
        f"I'm currently working as a {profile.role or 'professional'} in {profile.industry or 'my field'}. "
        f"I'm interested in {', '.join(interests[:4]) if interests else 'learning from different perspectives'}"
        f" and hope to {', '.join(goals[:3]).lower() if goals else 'connect, learn and collaborate'}."
    )
    return {
        "mode": "profile-coach-fallback",
        "profile_id": profile.id,
        "summary": "Your profile is a starting point. A few specific details can make it easier for the right people to understand how to connect with you.",
        "strengths": strengths or ["Your profile has a foundation to build on."],
        "improvements": improvements or ["Add one or two specific examples of your work, learning or interests to make your profile more distinctive."],
        "suggested_headline": suggested_headline[:160],
        "suggested_about": suggested_about[:2000],
        "suggested_skills": skills
    }
